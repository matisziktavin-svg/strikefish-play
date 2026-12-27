import math
import statistics
STEPS = 200
OFF = 0.05
WALK = (300.0, 700.0)
LOW, HIGH = (0.25, 1.25)

def walked(a, b, dt):
    was = {c.get('key'): c for c in a.get('chars', [])}
    out = []
    for c in b.get('chars', []):
        o = was.get(c.get('key'))
        if o is None or any((q.get('dead') or q.get('stun') or (q.get('kbt') or 0) > 0 for q in (o, c))):
            continue
        v, w = (o.get('v'), c.get('v'))
        if not (v and w and o.get('p') and c.get('p')):
            continue
        s, s2 = (math.hypot(v[0], v[1]), math.hypot(w[0], w[1]))
        if WALK[0] < s < WALK[1] and abs(s - s2) < 3.0 and (v[0] * w[0] + v[1] * w[1] > 0.9999 * s * s2):
            out.append(math.hypot(c['p'][0] - o['p'][0], c['p'][1] - o['p'][1]) / (s * dt))
    return out

class SpeedCheck:

    def __init__(self, clock, put, log):
        self.clock, self.put, self.log = (clock, put, log)
        self.on = clock.WANT != 1.0
        self.refused = False
        self.kickoff_clean()

    def kickoff_clean(self):
        self.last, self.steps, self.world, self.tried, self.said = (None, [], [], False, False)

    def kickoff(self):
        if not self.on:
            return
        self.kickoff_clean()
        if not self.refused:
            got = self.put(self.clock.WANT)
            try:
                kept = abs(float(got) - self.clock.WANT) < 0.01
            except (TypeError, ValueError):
                kept = False
            if not kept:
                self.log(f'  game speed at the kickoff: asked {self.clock.WANT:g}, the game says {got}')

    def look(self, st):
        if not self.on:
            return
        now, last = (self.clock.time(), self.last)
        self.last = (now, st)
        if last is None or not 0.02 < now - last[0] < 0.3:
            return
        self.steps += walked(last[1], st, now - last[0])
        if st.get('t') is not None and last[1].get('t') is not None:
            self.world.append((st['t'] - last[1]['t']) / (now - last[0]))
        if len(self.steps) < STEPS:
            return
        clock = self.clock.SPEED
        real = statistics.median(self.steps) * clock
        text = f'  game speed measured {real:.2f}, clock {clock:.2f}'
        if self.world:
            text += f" (by the game's own time {statistics.median(self.world) * clock:.2f})"
        self.steps, self.world = ([], [])
        if abs(real / clock - 1) <= OFF:
            self.tried = False
            if not self.said:
                self.said = True
                self.log(text)
            return
        self.last = None
        if not self.refused and (not self.tried):
            self.tried = True
            self.log(f'{text}: OFF, set to {self.clock.WANT:g} again (the game says {self.put(self.clock.WANT)})')
        elif LOW <= real <= HIGH:
            self.refused = True
            self.clock.follow(real)
            self.log(f"{text}: STILL OFF, the viewer's clock now follows the game at {self.clock.SPEED:.2f}")
        else:
            self.log(f'{text}: not believed, clock left as it is')
