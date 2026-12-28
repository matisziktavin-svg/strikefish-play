import json
import math
HARD = 1745.0
JUMP, GAIN = (250.0, 50.0)
SAME_WAY = 0.999
STRIKE_S, CAST_S = (0.2, 0.75)
STOPPED = 60.0

def hitter(t, v, casts):
    speed, who = (math.hypot(*v), set())
    for ct, key, (slot, ax, ay, *_) in casts:
        far = math.hypot(ax, ay)
        if far > 0.5 and -0.12 < t - ct < (STRIKE_S if slot == 1 else CAST_S) and ((v[0] * ax + v[1] * ay) / (speed * far) > SAME_WAY):
            who.add(key)
    return who.pop() if len(who) == 1 else None

def names(rows, casts, unsure=''):
    out, ours, before = ([], None, None)
    for r in rows:
        core = r.get('core')
        if not core:
            out.append(None)
            ours = before = None
            continue
        last, v = (core.get('last'), core['v'][:2])
        if before:
            was, u = before
            speed, gain = (math.hypot(*v), math.hypot(*v) - math.hypot(*u))
            if last != was or speed < STOPPED:
                ours = None
            elif math.dist(u, v) > JUMP:
                by = hitter(r['t'], v, casts)
                if gain > GAIN:
                    ours = by or unsure if speed >= HARD else None
                elif by == last:
                    ours = None
        before = (last, v)
        out.append(ours or last)
    return out

def own(rows, who):
    side = lambda k: {'blue': 1, 'pink': 2}.get((k or '')[:4])
    goals = bars = 0
    seen = None
    for r, k in zip(rows, who):
        b = r.get('bar')
        if b:
            for team in (1, 2):
                bars += bool(seen and b.get(f't{team}', 0) > 0 and (not seen[0].get(f't{team}', 0)) and (side(seen[1]) == team))
            seen = (b, k)
    for r, k in zip(reversed(rows), reversed(who)):
        core = r.get('core')
        if core and math.hypot(*core['v'][:2]) > 1:
            y, vy = (core['p'][1], core['v'][1])
            if abs(y) > 900 or abs(y + 0.25 * vy) > 1420:
                goals = int(side(k) == (2 if y > 0 else 1))
            break
    return (goals, bars)

def correct(rounds, looks):
    casts = [(x['t'], k, c) for x in looks for k, c in (x.get('casts') or {}).items()]
    goals = bars = 0
    for n, rows in rounds.items():
        who = names(rows, casts)
        g, b = own(rows, names(rows, casts, '?'))
        goals, bars = (goals + g, bars + b)
        at = 0
        for x in (x for x in looks if x.get('r') == n):
            while at + 1 < len(rows) and rows[at + 1]['t'] <= x['t']:
                at += 1
            core = rows[at].get('core') if rows else None
            if core and who[at] != core.get('last') and (x.get('last') == core.get('last')):
                x['last'], x['last_game'] = (who[at], x['last'])
        for r, k in zip(rows, who):
            if r.get('core') and k != r['core'].get('last'):
                r['core']['last_game'], r['core']['last'] = (r['core'].get('last'), k)
    return (goals, bars)

def load(text):
    return [json.loads(x) for x in text.splitlines() if x.strip()]
