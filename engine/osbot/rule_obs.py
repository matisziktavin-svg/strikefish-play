import torch
from . import onebounce as OB
from .arenas import Arenas
from .config import MATCH
from .strikers import IDS, STRIKERS
from .team_model import N_ROLE, ROLE_TAIL
POS, CORE, CORE_V, STRIKE_CD = (slice(0, 2), slice(4, 6), slice(6, 8), 27)
T_THERE, T_AT, T_AXIS, T_HALF, T_RAD, T_BARRIER, T_MINE, T_STATE, T_TIMER = (0, slice(3, 5), slice(5, 7), slice(7, 9), 9, 11, 14, 15, 16)

def dirs(n=32, device='cpu'):
    a = torch.arange(n, device=device) * (2 * torch.pi / n)
    return torch.stack([torch.cos(a), torch.sin(a)], -1)

def terrain_of(obs, sizes):
    start = sizes['ego'] + 5 * sizes['other'] + _objects() * sizes['thing']
    return obs[..., start:start + sizes['tiles'] * sizes['terrain']].unflatten(-1, (sizes['tiles'], sizes['terrain']))

def _objects():
    from .team import OBJECTS
    return OBJECTS
TURNS = ((1.0, 1.0), (-1.0, 1.0), (1.0, -1.0), (-1.0, -1.0))
_tables = {}

def _outlines(device):
    key = torch.device(device).type
    if key not in _tables:
        A = Arenas(device)
        maps, pieces = A.has.nonzero(as_tuple=True)
        mine = [(A.owner[m] == i) & (A.bar[m, :, 0] < 5000) for m, i in zip(maps.tolist(), pieces.tolist())]
        K = max((int(x.sum()) for x in mine))
        prims = torch.zeros(len(mine), K, 7, device=device)
        real = torch.zeros(len(mine), K, dtype=torch.bool, device=device)
        for e, (m, x) in enumerate(zip(maps.tolist(), mine)):
            c = int(x.sum())
            prims[e, :c], real[e, :c] = (A.bar[m][x], True)
        flip = torch.tensor([[x, y, x, y, 1.0, 1.0, 1.0] for x, y in TURNS], device=device)
        _tables[key] = (torch.cat([A.piece_box[maps, pieces] * f for f in flip]), torch.cat([prims * f for f in flip]), real.repeat(len(TURNS), 1), A.pieces)
    return _tables[key]

def path(obs, sizes, c=MATCH):
    core, v = (obs[:, CORE].float() * 1000, obs[:, CORE_V].float() * 1000)
    rows = terrain_of(obs, sizes).float()
    box = (rows[..., T_THERE] > 0.5) & (rows[..., T_BARRIER] > 0.5)
    up = box & (rows[..., T_STATE] > 0.5)
    firm = up & (rows[..., T_TIMER] <= 0)
    mine = rows[..., T_MINE] > 0.5
    there = up & torch.where(mine, (firm & mine).any(-1, keepdim=True), (firm & ~mine).any(-1, keepdim=True))
    boxes, outlines, real, pieces = _outlines(obs.device)
    r = rows[:, :pieces]
    seen = torch.cat([r[..., T_AT] * 1000, r[..., T_HALF] * 1000], -1)
    known = boxes[:, [0, 1, 4, 5]]
    best = (seen[:, :, None] - known[None, None]).abs().sum(-1).argmin(-1)
    prims = outlines[best].flatten(1, 2)
    there = (there[:, :pieces, None] & real[best]).flatten(1)
    return OB.Path(c, core, v, torch.zeros(len(obs), device=obs.device), prims, there)

def rule(obs, kind, sizes, c=MATCH):
    p = path(obs, sizes, c)
    n, dev = (len(obs), obs.device)
    me = obs[:, POS].float() * 1000
    line = p.line(-1.0)
    base = torch.tensor([s.cooldown[0] for s in STRIKERS], dtype=torch.float32, device=dev)
    cd = obs[:, STRIKE_CD].float().clamp(min=0) * base[kind]
    delay = obs[:, sizes['ego'] - ROLE_TAIL + N_ROLE + 1].float()
    lands = ((delay + 1) * c.dt * c.ticks_per_action).clamp(min=0)
    only = torch.zeros(n, dtype=torch.bool, device=dev)
    for name, yes in OB.ONLY_COOLING.items():
        if yes:
            only = only | (kind == IDS[name])
    fire, aim, foot = OB.secondary(p.at, line, me, cd, lands, kind == IDS['Luna'], torch.ones(n, 2, device=dev), dirs(device=dev), only, parts=True)
    cross = p.at(line.clamp(max=2.5)) - me
    later = OB.toward_later(p.at, line.clamp(max=2.5), me, torch.ones(n, 2, device=dev), dirs(device=dev))
    return dict(fire=fire, aim=aim, later=later, line=line, cross=cross, foot=foot, cd=cd, lands=lands)

def inputs(r):
    known = (r['line'] < 8.5).float()
    return torch.cat([torch.stack([r['fire'].float(), known, torch.where(known > 0, r['line'] / 2.5, known), r['foot'].float(), (r['cd'] / 5).clamp(max=2)], -1), r['cross'] / 1000 * known[:, None], torch.nn.functional.one_hot(r['aim'], 32).float()], -1)
