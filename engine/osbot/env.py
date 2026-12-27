import torch
from . import camera
from .config import MATCH, GameConfig
from .sim import N_ABILITY, OBS_DIM, Sim
PREV = 2 * (4 + N_ABILITY)
ENV_OBS = OBS_DIM + PREV
PIXEL_ERROR = 2.0
MISS = 0.03
LOOK_TIME = 0.1

class Env:
    default_react = None

    def __init__(self, n, device='cuda', seed=0, team=1, strikers=None):
        self.sim = Sim(n, device, MATCH if team > 1 else GameConfig(), seed, team, strikers)
        self.n, self.device, self.team = (n, device, team)
        P, parts = (2 * team, 4 if strikers else 3)
        self.hist = torch.zeros(n, P, 2, parts, dtype=torch.long, device=device)
        self.delay = torch.randint(0, 2, (n, P if team > 1 else 1), device=device)
        self.react_ms = tuple(self.sim.c.react_ms if Env.default_react is None else Env.default_react)
        if self.react_ms:
            self._draw_react(torch.ones(n, dtype=torch.bool, device=device))
        self.seen = self._read()
        self.speed = torch.zeros_like(self.seen)

    def _read(self):
        px = camera.project(self.sim.positions())
        return self._own(camera.unproject(px + torch.randn_like(px) * PIXEL_ERROR))

    def _own(self, seen):
        return seen

    def _world(self, action):
        return action

    def _look(self):
        new = self._read()
        hidden = (torch.rand_like(new[..., 0]) < MISS)[..., None] | self.teleporting()[..., None]
        new = torch.where(hidden, self.seen + self.speed * LOOK_TIME, new)
        self.speed = (new - self.seen) / LOOK_TIME
        self.speed = torch.where(self.speed.norm(dim=-1, keepdim=True) > 4000, 0.0, self.speed)
        self.seen = new

    def teleporting(self):
        s = self.sim.s
        if 'hide_t' not in s:
            return torch.zeros(self.seen.shape[:-1], dtype=torch.bool, device=self.device)
        gone = (s['hide_t'] > 0)[:, self.sim.view]
        return torch.cat([gone, torch.zeros_like(gone[..., :1])], -1)

    def nearest_foe(self):
        T = self.team
        return (self.seen[:, :, T:2 * T] - self.seen[:, :, :1]).norm(dim=-1).argmin(-1)

    def obs(self, foe=None):
        o = self.sim.obs((self.seen, self.speed), foe)
        h = self.hist
        ab = torch.nn.functional.one_hot(h[..., 2], N_ABILITY).float()
        prev = torch.cat([self.sim.move_dirs[h[..., 0]], self.sim.aim_dirs[h[..., 1]], ab], -1)
        return torch.cat([o, prev.flatten(2)], -1)

    def masks(self):
        m = self.sim.masks()
        if self.sim.c.pending_mask and self.react_ms:
            m = m & ~self._pending_blocks()
        return m

    def _pending_blocks(self):
        sim, c = (self.sim, self.sim.c)
        k_, past = (c.ticks_per_action, self.hist[..., 2])
        out = None
        for k in range(1, past.shape[2] + 1):
            a = torch.where(self.ticks >= k_ * k, past[..., k - 1], 0)
            b = sim.press_blocks(a, torch.full_like(sim.s['stagger'], k_ * k * c.dt + c.press_buffer))
            out = b if out is None else out | b
        if c.press_buffer > 0 and 'q_ab' in sim.s:
            out = out | sim.press_blocks(sim.s['q_ab'], self.ticks.float() * c.dt + c.press_buffer)
        return out

    def react(self, *ms):
        self.react_ms = tuple((m for m in ms if m > 0))
        if self.react_ms:
            self._draw_react(torch.ones(self.n, dtype=torch.bool, device=self.device))
        else:
            self.delay = torch.randint(0, 2, (self.n, 2 * self.team if self.team > 1 else 1), device=self.device)

    def _draw_react(self, rows):
        c, P = (self.sim.c, 2 * self.team)
        most = c.ticks_per_action * self.hist.shape[2]
        choices = torch.tensor(self.react_ms, dtype=torch.float32, device=self.device)
        if round(choices.max().item() / 1000 / c.dt) > most:
            raise ValueError(f'react_ms {self.react_ms} reaches past the {most} ticks the input history covers')
        ms = choices[torch.randint(0, len(choices), (self.n, P), device=self.device)]
        ticks = (ms / 1000 / c.dt).round().long().clamp(min=0)
        if not hasattr(self, 'ticks'):
            self.react_now, self.ticks = (ms, ticks)
        self.react_now = torch.where(rows[:, None], ms, self.react_now)
        self.ticks = torch.where(rows[:, None], ticks, self.ticks)
        k = c.ticks_per_action
        self.delay = (self.ticks - k).float() / k

    def reset(self, done):
        self.sim.reset(done)
        d = done[:, None, None, None]
        self.hist = torch.where(d, 0, self.hist)
        if self.react_ms:
            self._draw_react(done)
        else:
            self.delay = torch.where(done[:, None], torch.randint_like(self.delay, 0, 2), self.delay)
        self.seen = torch.where(d, self._read(), self.seen)
        self.speed = torch.where(d, 0.0, self.speed)
