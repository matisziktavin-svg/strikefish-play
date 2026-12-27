import torch
from .build import AWAKENINGS, POOL
from .strikers import STRIKERS
N = len(POOL)
STAT = {'Bulk Up': dict(reads='stagger', feeds='power', rate=1.75, per=100.0), 'Peak Performance': dict(reads='stagger', feeds='haste', rate=0.006, per=100.0), 'Reverberation': dict(reads='stagger', feeds='cdr', rate=1.25, per=100.0), 'Might of the Colossus': dict(reads='size', feeds='power', rate=0.65, per=0.01)}
NEGATIVE = {'stagger': {'Omega Infused Accelerator': -0.5}}
EXTRA = {'size': {'Rampage': 0.075}}
TRIGGER = {'Egoist': {'Catalyst': 1.0, 'Quick Strike': 1.0, 'Orb Enjoyer': 1.0, 'Fire Up!': 1.0}, 'Fire Up!': {'Catalyst': 1.0, 'Quick Strike': 1.0, 'Orb Enjoyer': 1.0, 'Egoist': 1.0}, 'Stacks On Stacks': {'Rapid Fire': 1.0, 'Quick Strike': 1.0, 'Extra Special': 1.0, 'Twin Drive': 1.0, 'Primetime': 1.0, 'Adrenaline Rush': 1.0, 'Spark of Focus': 1.0, 'Tactician': 1.0, 'Inner Focus': 1.0, 'Perfect Form': 0.5, 'Hotshot': 0.5, 'Heavy Impact': 0.5}, 'Inner Focus': {'Rapid Fire': 1.0, 'Quick Strike': 1.0, 'Extra Special': 1.0, 'Twin Drive': 1.0, 'Primetime': 1.0, 'Adrenaline Rush': 1.0, 'Spark of Focus': 1.0, 'Tactician': 1.0, 'Stacks On Stacks': 1.0, 'Perfect Form': 0.5, 'Hotshot': 0.5, 'Heavy Impact': 0.5}, 'Deadeye': {'Missile Propulsion': 0.7, 'Aerials': 0.4, 'Siege Machine': 0.3}}
DIMINISHING = {'speed': ('Spark of Agility', 'Peak Performance', 'Among Titans', 'Quick Reflexes', 'Glass Cannon', 'Berserker', 'Omega Infused Accelerator', "Knife's Edge", 'Stacks On Stacks', 'Fight or Flight', 'Egoist', 'Fire Up!', 'Orb Dancer', 'Stagger Swagger', 'Steam Train'), 'cooldown rate': ('Spark of Focus', 'Berserker', 'Reverberation', 'Inner Focus', 'Tactician')}

def _quantity(name, key, striker=None, sparks=1):
    f = AWAKENINGS.get(name)
    got = f(striker or 'Juliette', sparks).get(key, 0.0) if f else 0.0
    return got + EXTRA.get(key, {}).get(name, 0.0)

def sources(conv, striker=None):
    if conv in STAT:
        key = STAT[conv]['reads']
        out = {a: _quantity(a, key, striker) for a in POOL if a != conv}
        out = {a: x for a, x in out.items() if x}
        if key == 'stagger':
            base = max((s.stagger for s in STRIKERS[:3]))
            out.update({a: x * base for a, x in NEGATIVE['stagger'].items() if a != conv})
        return out
    return {a: w for a, w in TRIGGER[conv].items() if a != conv}

def own(conv, striker=None):
    if conv in STAT:
        return _quantity(conv, STAT[conv]['reads'], striker) or 1.0
    return 1.0
CONVERTERS = tuple(STAT) + tuple(TRIGGER)
NC = len(CONVERTERS)
CONV_IDX = torch.tensor([POOL.index(c) for c in CONVERTERS])

def matrix(device='cpu'):
    m = torch.zeros(NC, N, device=device)
    for i, c in enumerate(CONVERTERS):
        scale = own(c)
        for a, x in sources(c).items():
            m[i, POOL.index(a)] = x / scale
    return m
SRC = matrix()

def features(held):
    h = held.float()
    return h[..., CONV_IDX.to(h.device)] * (h @ SRC.to(h.device).T)

def gain(held, w):
    h = held.float()
    S = SRC.to(h.device)
    conv_held = h[:, CONV_IDX.to(h.device)]
    g = w * conv_held @ S
    already = h @ S.T
    g[:, CONV_IDX.to(h.device)] += w * already * (1 - conv_held)
    return g
