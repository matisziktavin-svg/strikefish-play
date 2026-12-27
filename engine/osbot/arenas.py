import json
import math
from pathlib import Path
import numpy as np
import torch
DATA = json.loads(Path(__file__).with_name('maps.json').read_text())
NAMES = [m['name'] for m in DATA]
AHTEN = NAMES.index('Ahten City')
FAR = 10000.0
CORE_REFLECT = {}
PLAYER_REFLECT = {'Terrain_MapTerrain13_Box_C': 0.9, 'Terrain_MapTerrain15_Sphere_DigitalWorld_C': 0.9}
KO_SOLIDS = {'Terrain_MapTerrain15_Sphere_DigitalWorld_C'}

def shape(p):
    if 'circle' in p:
        x, y, r = p['circle']
        return [x, y, 1.0, 0.0, 0.0, 0.0, r]
    if 'capsule' in p:
        ax, ay, bx, by, r = p['capsule']
        dx, dy = (bx - ax, by - ay)
        n = max((dx * dx + dy * dy) ** 0.5, 1e-06)
        return [(ax + bx) / 2, (ay + by) / 2, dx / n, dy / n, n / 2, 0.0, r]
    x, y, ux, uy, hx, hy = p['box']
    return [x, y, ux, uy, hx, hy, 0.0]

def pad_order(pads):
    pads = sorted(pads, key=lambda p: (p[0], -p[1]))
    half = len(pads) // 2
    blank = [FAR, FAR, -1]
    return pads[:half] + [blank] * (3 - half) + [blank] * (3 - (len(pads) - half)) + pads[half:]

class Arenas:

    def __init__(self, device):
        t = lambda x: torch.tensor(x, device=device, dtype=torch.float32)
        M = len(DATA)
        nb = max((len(m['barriers']) for m in DATA))
        nbp = max((sum((len(b['prims']) for b in m['barriers'])) for m in DATA))
        nsp = max(1, max((sum((len(b['prims']) for b in m['solids'])) for m in DATA)))
        self.M, self.pieces = (M, nb)
        bar, owner, team = ([], [], [])
        sol, core_k, player_k, ko = ([], [], [], [])
        pads, spawns, n_spawn, starts, respawns, n_respawn, arc, per_wave = ([], [], [], [], [], [], [], [])
        dummy = [FAR, FAR, 1.0, 0.0, 0.0, 0.0, 0.0]
        for m in DATA:
            prims, own = ([], [])
            for i, b in enumerate(m['barriers']):
                prims += [shape(p) for p in b['prims']]
                own += [i] * len(b['prims'])
            bar.append(prims + [dummy] * (nbp - len(prims)))
            owner.append(own + [0] * (nbp - len(own)))
            team.append([b['team'] for b in m['barriers']] + [-1] * (nb - len(m['barriers'])))
            prims, ck, pk, k = ([], [], [], [])
            for b in m['solids']:
                for p in b['prims']:
                    prims.append(shape(p))
                    ck.append(CORE_REFLECT.get(b['cls'], 1.0))
                    pk.append(PLAYER_REFLECT.get(b['cls'], 1.0))
                    k.append(b['cls'] in KO_SOLIDS)
            pad = nsp - len(prims)
            sol.append(prims + [dummy] * pad)
            core_k.append(ck + [1.0] * pad)
            player_k.append(pk + [1.0] * pad)
            ko.append(k + [False] * pad)
            pads.append(pad_order(m['pads']))
            sp = m['core_spawns']
            spawns.append(sp + [sp[0]] * (3 - len(sp)))
            n_spawn.append(len(sp))
            starts.append(m['starts'])
            r = m['respawns']
            respawns.append([x + [x[0]] * (3 - len(x)) for x in r])
            n_respawn.append([len(x) for x in r])
            arc.append(m['arc'])
            per_wave.append(4 if m['name'] == 'Ahten City' else 1)
        self.bar, self.owner, self.team = (t(bar), torch.tensor(owner, device=device), torch.tensor(team, device=device))
        self.has = self.team >= 0
        self.sol, self.core_k, self.player_k = (t(sol), t(core_k), t(player_k))
        self.ko = torch.tensor(ko, device=device)
        pads = t(pads)
        self.pads, self.pad_kind = (pads[..., :2], pads[..., 2].long())
        self.spawns, self.n_spawn = (t(spawns), torch.tensor(n_spawn, device=device))
        st = t(starts)
        fw = st[:, 1, 1:].clone()
        st[:, 1, 1:] = fw.gather(1, fw[..., 1].argsort(-1)[..., None].expand(-1, -1, 2))
        self.starts = st
        self.respawns, self.n_respawn = (t(respawns), torch.tensor(n_respawn, device=device))
        self.arc = t(arc)
        self.per_wave = torch.tensor(per_wave, device=device)
        nso = max(1, max((len(m['solids']) for m in DATA)))
        pb, sb, sko = ([], [], [])
        for m in DATA:
            pb.append([bound([shape(p) for p in b['prims']]) for b in m['barriers']] + [dummy] * (nb - len(m['barriers'])))
            sb.append([bound([shape(p) for p in b['prims']]) for b in m['solids']] + [dummy] * (nso - len(m['solids'])))
            sko.append([b['cls'] in KO_SOLIDS for b in m['solids']] + [False] * (nso - len(m['solids'])))
        self.piece_box, self.solid_box, self.solid_ko = (t(pb), t(sb), torch.tensor(sko, device=device))

def bound(prims):
    import cv2
    if len(prims) == 1:
        return list(prims[0])
    pts = []
    for x, y, ux, uy, hx, hy, r in prims:
        for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                ox, oy = (sx * hx + r * math.cos(a), sy * hy + r * math.sin(a))
                pts.append((x + ox * ux - oy * uy, y + ox * uy + oy * ux))
    (cx, cy), (w, h), deg = cv2.minAreaRect(np.array(pts, np.float32))
    a = math.radians(deg)
    return [cx, cy, math.cos(a), math.sin(a), w / 2, h / 2, 0.0]

def distance(p, prims):
    c, u, h, r = (prims[..., :2], prims[..., 2:4], prims[..., 4:6], prims[..., 6])
    v = torch.stack([-u[..., 1], u[..., 0]], -1)
    q = p - c
    local = torch.stack([(q * u).sum(-1), (q * v).sum(-1)], -1)
    near = torch.maximum(torch.minimum(local, h), -h)
    off = local - near
    out = off.norm(dim=-1)
    depth = h - local.abs()
    along_x = depth[..., 0] < depth[..., 1]
    sign = torch.where(local >= 0, 1.0, -1.0)
    inside_n = torch.where(along_x[..., None], torch.stack([sign[..., 0], torch.zeros_like(out)], -1), torch.stack([torch.zeros_like(out), sign[..., 1]], -1))
    inside = out < 1e-06
    n_local = torch.where(inside[..., None], inside_n, off / out.clamp(min=1e-06)[..., None])
    d = torch.where(inside, -depth.min(-1).values, out) - r
    normal = n_local[..., :1] * u + n_local[..., 1:] * v
    return (d, normal)
