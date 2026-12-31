import os
import random
REACT = os.environ.get('OSBOT_REACT', '0') == '1'
MS = tuple((float(x) for x in os.environ.get('OSBOT_REACT_MS', '').split(',') if x and float(x) > 0))
OFF = os.environ.get('OSBOT_REACT_MS', '').strip() == '0'
QUEUE = os.environ.get('OSBOT_QUEUE', '0') == '1'
BUFFER = 0.25
SLACK = 0.012
TRIP = 0.025
LEAD = 0.02

class Reflex:

    def __init__(self, keys, react_ms, rng=random):
        self.keys, self.choices, self.rng = (list(keys), tuple(react_ms), rng)
        self.ages = []
        self.by_ms = {}
        self.n = 0
        self.new_round()

    def new_round(self):
        self.ms = {k: self.rng.choice(self.choices) for k in self.keys}
        self.held = {k: [] for k in self.keys}
        self.wait = {}
        self.move = {k: [0.0, 0.0] for k in self.keys}
        self.done = {}
        self.born = {}
        self.sent = {}

    def delays(self, dt, ticks_per_action):
        return [(round(self.ms[k] / 1000 / dt, 1) - ticks_per_action) / ticks_per_action for k in self.keys]

    def hold(self, orders, read_at, out=()):
        for k in self.keys:
            if k in out:
                self.held[k], self.move[k] = ([], [0.0, 0.0])
                self.wait.pop(k, None)
            self.held[k].append((read_at + self.ms[k] / 1000 - LEAD, list(orders[k]), read_at))

    def next_due(self):
        return min((q[0][0] for q in self.held.values() if q), default=float('inf'))

    def own_send(self, now, look):
        t = max(now, self.next_due())
        return t if t + TRIP <= look else None

    def take(self, now):
        send = {}
        for k in self.keys:
            press = None
            while self.held[k] and self.held[k][0][0] <= now + SLACK:
                _, o, read_at = self.held[k].pop(0)
                self.move[k] = o[:2]
                send[k] = [*self.move[k], 0, *o[3:]]
                if o[2] > 0:
                    press, self.born[k] = (o[2:], read_at)
                    self.wait.pop(k, None)
            if k in self.wait:
                if now - self.wait[k][0] >= BUFFER:
                    del self.wait[k]
                else:
                    press = self.wait[k][1]
            if press is not None:
                send[k] = [*self.move[k], *press]
        return send

    def result(self, send, cast, now):
        for k, o in send.items():
            if o[2] <= 0:
                continue
            took = str(cast.get(k)) == 'True'
            if k in self.born:
                self.ages.append(now - self.born.pop(k))
            if took:
                self.wait.pop(k, None)
            elif k not in self.wait:
                self.wait[k] = (now, list(o[2:]))
            if took or str(self.done.get(k, (0, None))[1]) != 'True':
                self.done[k] = (list(o[2:]), cast.get(k))

    def queue(self, orders, clock, out=()):
        lines = {}
        for k in self.keys:
            if k in out:
                self.held[k], self.move[k] = ([], [0.0, 0.0])
                self.wait.pop(k, None)
            self.n += 1
            due, o = (clock + self.ms[k] / 1000, list(orders[k]))
            self.held[k].append((due, o, self.n))
            if o[2] > 0:
                self.sent[self.n] = o[2:]
            lines[k] = [*o[:6], clock, due, self.n, int(k in out)]
        return lines

    def looked(self, clock, pressed, waiting):
        for k in self.keys:
            while self.held[k] and self.held[k][0][0] <= clock:
                self.move[k] = self.held[k].pop(0)[1][:2]
        for p in pressed:
            k, o = (p['key'], self.sent.get(p['n']))
            if o is None:
                continue
            if p.get('age') is not None:
                self.ages.append(p['age'])
                self.by_ms.setdefault(self.ms[k], []).append(p['age'])
            if p['took'] is True or str(self.done.get(k, (0, None))[1]) != 'True':
                self.done[k] = (list(o), p['took'])
        self.wait = {w['key']: (clock, list(self.sent[w['n']])) for w in waiting if w['n'] in self.sent}

    def report(self):
        orders = {k: [*self.move[k], *(self.done[k][0] if k in self.done else (0, 0.0, 1.0, 0.0))] for k in self.keys}
        cast = {k: v[1] for k, v in self.done.items()}
        self.done = {}
        return (orders, cast)
