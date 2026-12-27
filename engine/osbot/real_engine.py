import os
from dataclasses import replace
import torch
from .config import GameConfig, MATCH
KB_CURVE = (0.0, 0.1598, 0.2419, 0.3056, 0.3591, 0.4057, 0.4472, 0.4848, 0.5192, 0.5508, 0.5802, 0.6075, 0.6331, 0.6572, 0.6798, 0.7012, 0.7214, 0.7406, 0.7587, 0.776, 0.7924, 0.808, 0.8229, 0.8371, 0.8506, 0.8635, 0.8758, 0.8876, 0.8989, 0.9096, 0.9198, 0.9296, 0.939, 0.9479, 0.9565, 0.9646, 0.9724, 0.9798, 0.9869, 0.9936, 1.0)
_tables = {}

def kb_map(x):
    t = _tables.get(x.device)
    if t is None:
        t = _tables[x.device] = torch.tensor(KB_CURVE, device=x.device)
    n = len(KB_CURVE) - 1
    f = x.clamp(0, 1) * n
    i = f.floor().long().clamp(max=n - 1)
    w = f - i
    return t[i] * (1 - w) + t[i + 1] * w
REAL_VALUES = dict(kb_curve=True, strike_refund=0.0, sp_gap=0.125, speed_cap=True, well_force=True, gate_x=1326.5, tele_hold=True, well_input=True)
SIM_V3 = dict(REAL_VALUES, clash_one_wins=True, time_obs_game=True, oia_files=True, evade_root=True)
SIM_PRESETS = {'v2': dict(REAL_VALUES), 'v3': SIM_V3}

def soft_speed(raw):
    over1 = (raw - 750.0).clamp(min=0, max=150.0)
    over2 = (raw - 900.0).clamp(min=0)
    return raw - over1 * 0.5 - over2 * 0.75

def real(cfg=GameConfig()):
    return replace(cfg, **REAL_VALUES)

def real_wanted():
    return os.environ.get('OSBOT_REAL', '') == '1'

def use_real(sim):
    import torch
    sim.c = real(sim.c)
    sim.jab_at = torch.arange(sim.c.sp_jabs, device=sim.jab_at.device) * sim.c.sp_gap
REAL_CONFIG = real(GameConfig())
REAL_MATCH = real(MATCH)
