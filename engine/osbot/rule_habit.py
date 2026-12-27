import math
import torch
from torch import nn
from . import rule_obs as RO
from .config import MATCH
from .strikers import IDS, STRIKERS
from .team_model import N_ROLE, ROLE_TAIL
SECONDARY, AIMS = (3, 32)
START_G, START_H = (0.85, 0.97)
BUMP_DUBU, BUMP_LUNA = ((0.1, 0.8, 0.1), (0.25, 0.5, 0.25))
IN = 9
LOOK = IN + 3
PAST = 11

def on_its_way(obs, sizes):
    at = sizes['ego'] - ROLE_TAIL - len(STRIKERS) - 2 * PAST
    delay = obs[:, sizes['ego'] - ROLE_TAIL + N_ROLE + 1]
    pending = torch.zeros(len(obs), dtype=torch.bool, device=obs.device)
    for j, late in enumerate((delay > 0, delay >= 1)):
        chosen = obs[:, at + j * PAST + 4:at + j * PAST + 10].argmax(-1)
        pending = pending | late & (chosen > 0) & (chosen != 4)
    return pending

def eligible(obs, kind, legal, sizes, luna=False, luna_ready=False, dubu=True):
    goalie = obs[:, sizes['ego'] - ROLE_TAIL:sizes['ego'] - ROLE_TAIL + N_ROLE].argmax(-1) == 0
    strike = obs[:, RO.STRIKE_CD]
    who = (kind == IDS['Dubu']) & (strike > 0) & dubu
    hers = kind == IDS['Luna']
    who = who | hers & cooling(obs, kind, sizes) & luna | hers & (strike <= 0) & luna_ready
    return who & goalie & legal & ~on_its_way(obs, sizes)

def cooling(obs, kind, sizes, c=MATCH):
    base = torch.tensor([s.cooldown[0] for s in STRIKERS], dtype=torch.float32, device=obs.device)
    delay = obs[:, sizes['ego'] - ROLE_TAIL + N_ROLE + 1].float()
    return obs[:, RO.STRIKE_CD].float() * base[kind] > ((delay + 1) * c.dt * c.ticks_per_action).clamp(min=0)

def _most(n):
    return n if n <= 1024 else max(1024, n // 3)

def look(obs, kind, legal, sizes):
    lead = obs.shape[:-1]
    o, k, ok = (obs.reshape(-1, obs.shape[-1]), kind.reshape(-1), legal.reshape(-1))
    n = len(o)
    yes = eligible(o, k, ok, sizes, luna=True, luna_ready=True, dubu=True)
    at = yes.float().topk(_most(n)).indices
    with torch.no_grad():
        r = RO.rule(o[at].float(), k[at], sizes)
        hers = k[at] == IDS['Luna']
        want = torch.where(hers & cooling(o[at], k[at], sizes), r['later'], r['aim'])
        known = (r['line'] < 8.5).float()
        angle = want.float() * (2 * math.pi / AIMS)
        x = torch.stack([torch.where(known > 0, r['line'] / 2.5, known), r['foot'].float(), (r['cd'] / 5).clamp(max=2), r['cross'][:, 0] / 1000 * known, r['cross'][:, 1] / 1000 * known, r['lands'] * 5, known, angle.cos(), angle.sin()], -1)
        case = torch.where(hers & (o[at, RO.STRIKE_CD] <= 0), 2.0, 1.0) * yes[at]
        seen = torch.cat([x, (r['fire'] & yes[at]).float()[:, None], want.float()[:, None], case[:, None]], -1) * yes[at][:, None]
        out = torch.zeros(n, LOOK, device=o.device).index_copy(0, at, seen.float())
    return out.reshape(*lead, LOOK)

class Habit(nn.Module):

    def __init__(self, sizes):
        super().__init__()
        self.sizes = sizes
        with torch.random.fork_rng(devices=[]):
            self.hid = nn.Linear(IN, 16)
            self.out = nn.Linear(16, 2)
            self.luna_hid = nn.Linear(IN, 16)
            self.luna_out = nn.Linear(16, 2)
        with torch.no_grad():
            for layer in (self.out, self.luna_out):
                layer.weight.zero_()
                layer.bias.copy_(torch.tensor([math.log(START_G / (1 - START_G)), math.log(START_H / (1 - START_H))]))
        self.register_buffer('live', torch.ones(()))
        self.register_buffer('dubu', torch.ones(()))
        self.register_buffer('luna', torch.zeros(()))
        self.register_buffer('luna_ready', torch.zeros(()))

    def _load_from_state_dict(self, state_dict, prefix, *args):
        state_dict.setdefault(prefix + 'dubu', torch.ones_like(self.dubu))
        for k in ('luna', 'luna_ready'):
            state_dict.setdefault(prefix + k, torch.zeros_like(getattr(self, k)))
        for k, v in self.named_parameters():
            if k.startswith('luna_'):
                state_dict.setdefault(prefix + k, v.detach().clone())
        super()._load_from_state_dict(state_dict, prefix, *args)

    def forward(self, obs, kind, legal, seen=None):
        lead = obs.shape[:-1]
        o, k, ok = (obs.reshape(-1, obs.shape[-1]), kind.reshape(-1), legal.reshape(-1))
        n = len(o)
        with torch.no_grad():
            seen = (look(o, k, ok, self.sizes) if seen is None else seen).reshape(-1, LOOK)
        case = seen[:, IN + 2]
        yes = (k == IDS['Dubu']) & (case == 1) & (self.dubu > 0)
        yes = (yes | (k == IDS['Luna']) & ((case == 1) & (self.luna > 0) | (case == 2) & (self.luna_ready > 0))) & (self.live > 0)
        most = _most(n)
        at = yes.float().topk(most).indices
        with torch.no_grad():
            row = seen[at]
            x, want = (row[:, :IN], row[:, IN + 1].long())
            hers = k[at] == IDS['Luna']
            fire = (row[:, IN] > 0) & yes[at]
            step = (want[:, None] + torch.arange(-1, 2, device=o.device)) % AIMS
            bump = torch.zeros(most, AIMS, device=o.device).scatter(1, step, torch.where(hers[:, None], torch.tensor(BUMP_LUNA, device=o.device), torch.tensor(BUMP_DUBU, device=o.device)))
        gh = torch.sigmoid(torch.where(hers[:, None], self.luna_out(torch.tanh(self.luna_hid(x))), self.out(torch.tanh(self.hid(x)))))
        on = torch.zeros(n, dtype=torch.bool, device=o.device).scatter(0, at, fire)
        g = torch.zeros(n, device=o.device).scatter(0, at, gh[:, 0] * fire)
        h = torch.zeros(n, device=o.device).scatter(0, at, gh[:, 1] * fire)
        all_bump = torch.zeros(n, AIMS, device=o.device).index_copy(0, at, bump)
        return (on.reshape(lead), g.reshape(lead), h.reshape(lead), all_bump.reshape(*lead, AIMS))

def ability(lp, mask, on, g):
    g = g[..., None]
    p = lp.exp() * (1 - g) + g * (torch.arange(lp.shape[-1], device=lp.device) == SECONDARY)
    mixed = torch.where(mask, p.clamp(min=1e-30).log(), lp)
    return torch.where(on[..., None], mixed, lp)

def aim(lp, on, h, bump, ab):
    h = h[..., None]
    mixed = ((1 - h) * lp.exp() + h * bump).clamp(min=1e-30).log()
    return torch.where((on & (ab == SECONDARY))[..., None], mixed, lp)
