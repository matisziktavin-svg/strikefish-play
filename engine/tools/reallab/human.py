SEATS = {'G': 0, 'M': 1, 'B': 2}
PICK_TIME = 20
RISE = 0.15

def seat(env, name, role, gen=None, anywhere=False):
    import torch
    from osbot.strikers import FROSTFIRE, IDS, PLAYABLE
    at, me = (SEATS[role], IDS[name])
    if role not in PLAYABLE[name] and (not anywhere):
        raise ValueError(f'{name} is not played as {role} (strikers.PLAYABLE)')
    lines = getattr(env, 'lineups', None)
    lines = lines.cpu() if lines is not None else torch.tensor([FROSTFIRE])
    ours = lines[lines[:, at] == me]
    if len(ours) == 0:
        ours = lines[(lines != me).all(1)].clone()
        if len(ours) == 0:
            raise ValueError(f'no line-up leaves the {role} seat to {name}')
        ours[:, at] = me
    draw = lambda x: x[int(torch.randint(len(x), (1,), generator=gen))]
    who = torch.cat([draw(ours), draw(lines)])[None]
    env.set_lineups(torch.ones(1, dtype=torch.bool), who.to(env.sim.who.device))

def cast_slot(before, after):
    if not before or not after:
        return 0
    up = [b - a for a, b in zip(before, after)]
    best = max(range(len(up)), key=up.__getitem__)
    return best + 1 if up[best] > RISE else 0

def settle(picks, me, got, turns=True):
    out = dict(picks)
    if turns:
        for k, a in picks.items():
            if k != me and a == got:
                if me in picks:
                    out[k] = picks[me]
                else:
                    del out[k]
    out[me] = got
    return out

def turn_times(order, me, gap, turns=True):
    total = (gap * len(order) if turns else PICK_TIME) + 2
    return (total + 3, [total - (gap * i if turns else 0) for i in range(len(order))])

def turn_clock(t, passed, gap=2, turns=True):
    import math
    if turns:
        return t - min(gap - 1, int(passed / PICK_TIME * gap))
    return max(1, math.ceil(t - passed))
