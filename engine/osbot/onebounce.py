import math
import torch
WALL, BARRIER, GOAL, NONE = (0, 1, 2, 3)
FAR = 1000000000.0

def _walls(p, d, c, r):
    y_side, y_post = (c.half_y - r, c.goal_half - r)
    diag = c.diag - r * math.sqrt(2)
    h = math.sqrt(0.5)
    ls, ns, kinds = ([], [], [])

    def add(nx, ny, off, ok, what):
        along = nx * d[:, 0] + ny * d[:, 1]
        t = (off - nx * p[:, 0] - ny * p[:, 1]) / torch.where(along > 1e-06, along, torch.ones_like(along))
        x, y = (p[:, 0] + t * d[:, 0], p[:, 1] + t * d[:, 1])
        good = (along > 1e-06) & (t >= -0.001) & ok(x, y)
        ls.append(torch.where(good, t.clamp(min=0), torch.full_like(t, FAR)))
        ns.append((nx, ny))
        kinds.append(what)
    for s in (1.0, -1.0):
        add(0.0, s, y_side, lambda x, y: x.abs() <= diag - y_side, WALL)
        add(0.0, s, y_post, lambda x, y: x.abs() > c.mouth_x, WALL)
        add(s, 0.0, c.half_x, lambda x, y: y.abs() < c.goal_half, GOAL)
        add(s, 0.0, c.mouth_x, lambda x, y: (y.abs() > y_post) & (y.abs() <= diag - c.mouth_x), WALL)
        for u in (1.0, -1.0):
            add(s * h, u * h, diag * h, lambda x, y, s=s, u=u: (x * s >= diag - y_side) & (x * s <= c.mouth_x) & (y * u >= 0), WALL)
    length = torch.stack(ls, -1)
    best, i = length.min(-1)
    normal = -torch.tensor(ns, dtype=p.dtype, device=p.device)[i]
    what = torch.tensor(kinds, device=p.device)[i]
    return (best, normal, torch.where(best < FAR, what, NONE))

def _pieces(p, d, prims, there, r):
    c, u, h, rad = (prims[..., :2], prims[..., 2:4], prims[..., 4:6], prims[..., 6] + r)
    v = torch.stack([-u[..., 1], u[..., 0]], -1)
    q = p[:, None] - c
    o = torch.stack([(q * u).sum(-1), (q * v).sum(-1)], -1)
    e = torch.stack([(d[:, None] * u).sum(-1), (d[:, None] * v).sum(-1)], -1)
    ls, ns = ([], [])
    for axis in (0, 1):
        other = 1 - axis
        side = -torch.where(e[..., axis] >= 0, 1.0, -1.0)
        t = (side * (h[..., axis] + rad) - o[..., axis]) / torch.where(e[..., axis].abs() > 1e-06, e[..., axis], torch.ones_like(rad))
        ok = (e[..., axis].abs() > 1e-06) & (t >= 0) & ((o[..., other] + t * e[..., other]).abs() <= h[..., other])
        n = torch.zeros_like(o)
        n[..., axis] = side
        ls.append(torch.where(ok, t, torch.full_like(t, FAR)))
        ns.append(n)
    for sx in (1.0, -1.0):
        for sy in (1.0, -1.0):
            centre = torch.stack([sx * h[..., 0], sy * h[..., 1]], -1)
            w = o - centre
            b = (w * e).sum(-1)
            disc = b * b - (w * w).sum(-1) + rad * rad
            t = -b - disc.clamp(min=0).sqrt()
            ok = (disc > 0) & (t >= 0)
            n = (w + t[..., None] * e) / rad[..., None].clamp(min=0.001)
            ls.append(torch.where(ok, t, torch.full_like(t, FAR)))
            ns.append(n)
    length, k = torch.stack(ls, -1).min(-1)
    normal = torch.stack(ns, -2).gather(-2, k[..., None, None].expand(-1, -1, 1, 2)).squeeze(-2)
    length = torch.where(there, length, torch.full_like(length, FAR))
    best, i = length.min(-1)
    local = normal.gather(1, i[:, None, None].expand(-1, 1, 2)).squeeze(1)
    pick = lambda z: z.gather(1, i[:, None, None].expand(-1, 1, 2)).squeeze(1)
    return (best, local[:, :1] * pick(u) + local[:, 1:] * pick(v))

def _meet(p, d, c, prims, there, r):
    wl, wn, what = _walls(p, d, c, r)
    bl, bn = _pieces(p, d, prims, there, r)
    first = bl < wl
    return (torch.where(first, bl, wl), torch.where(first[:, None], bn, wn), torch.where(first, torch.full_like(what, BARRIER), what))

def _length(speed, t, red, drag):
    free = torch.minimum(t, red)
    return speed * free + speed / drag * (1 - torch.exp(-drag * (t - free)))

def _time(speed, length, red, drag):
    fast = speed * red
    left = 1 - (length - fast).clamp(min=0) * drag / speed
    slow = red - torch.log(left.clamp(min=1e-06)) / drag
    return torch.where(length <= fast, length / speed, torch.where(left > 1e-06, slow, torch.full_like(left, FAR)))

class Path:

    def __init__(self, c, p, v, red, prims, there, r=None):
        r = c.core_r if r is None else r
        self.drag, self.p, self.red = (c.drag, p, red)
        self.speed = v.norm(dim=-1).clamp(min=0.001)
        self.d = v / self.speed[:, None]
        length, n, self.what = _meet(p, self.d, c, prims, there, r)
        self.t1 = _time(self.speed, length, red, self.drag)
        self.what = torch.where(self.t1 < FAR, self.what, torch.full_like(self.what, NONE))
        self.hit = p + self.d * torch.where(length < FAR, length, torch.zeros_like(length))[:, None]
        out = self.d - 2 * (self.d * n).sum(-1, keepdim=True) * n
        self.d2 = out / out.norm(dim=-1, keepdim=True).clamp(min=0.001)
        at = self.speed * torch.exp(-self.drag * (self.t1.clamp(max=60.0) - red).clamp(min=0))
        self.speed2 = at.clamp(c.bounce_min, c.core_cap)
        self.red2 = (red - self.t1).clamp(min=0)
        length, _, what = _meet(self.hit, self.d2, c, prims, there, r)
        on = (self.what != NONE) & (self.what != GOAL)
        t = _time(self.speed2, length, self.red2, self.drag)
        ok = on & (t < FAR)
        self.what2 = torch.where(ok, what, torch.full_like(what, NONE))
        self.t2 = torch.where(ok, self.t1 + t, torch.full_like(t, FAR))
        self.hit2 = self.hit + self.d2 * torch.where(ok, length, torch.zeros_like(length))[:, None]

    def at(self, t):
        t = torch.as_tensor(t, dtype=self.speed.dtype, device=self.speed.device)
        if t.dim() == 0:
            t = t.expand_as(self.speed)
        v = lambda z: z.view(len(self.speed), *[1] * (t.dim() - 1), *z.shape[1:])
        t1, red = (v(self.t1), v(self.red))
        before = v(self.p) + v(self.d) * _length(v(self.speed), torch.minimum(t, t1), red, self.drag)[..., None]
        gone = (torch.minimum(t, v(self.t2)) - t1).clamp(min=0)
        after = v(self.hit) + v(self.d2) * (_length(v(self.speed2), gone, v(self.red2), self.drag) * (v(self.what) != GOAL))[..., None]
        return torch.where((t <= t1)[..., None], before, after)

    def line(self, side_x, limit=2.5, step=0.1):
        ours = lambda what, at: ((what == GOAL) | (what == BARRIER)) & (torch.sign(at[:, 0]) == side_x)
        t = torch.where(ours(self.what, self.hit), self.t1, torch.where(ours(self.what2, self.hit2), self.t2, torch.full_like(self.t1, FAR)))
        up = torch.ceil(t / step - 0.0001).clamp(min=1) * step
        return torch.where(up <= limit + 0.0001, up, torch.full_like(up, 9.0))
REACH, WALK, LEAP, SPARE = (187.0, 450.0, 420.0, 0.35)
ONLY_COOLING = dict(Dubu=True, Luna=False)

def secondary(core_at, line, me, cd, lands, luna, sign, dirs, cooling_only=None, parts=False):
    n, dev = (len(line), line.device)
    held = (line - 0.1).clamp(min=0)
    t = torch.arange(0, 2.501, 0.05, device=dev).expand(n, -1)
    far_off = (core_at(torch.minimum(t, held[:, None])) - me[:, None]).norm(dim=-1)
    foot = ((far_off <= REACH + WALK * (t - lands[:, None]).clamp(min=0)) & (t >= torch.maximum(cd, lands)[:, None] + 0.1) & (t < line[:, None])).any(1)
    fire = (line < 8.5) & ~foot & (line >= SPARE)
    if cooling_only is not None:
        fire = fire & (~cooling_only | (cd > 0))
    u = dirs[None] * sign[:, None]
    reach = torch.linspace(0, LEAP, 43, device=dev)
    when = lands[:, None] + 0.125 + reach / torch.where(luna, 2300.0, 950.0)[:, None]
    gap = (me[:, None, None] + u[:, :, None] * reach[None, None, :, None] - core_at(torch.minimum(when, held[:, None]))[:, None]).norm(dim=-1)
    touch = gap < (torch.where(luna, 60.0, 110.0) + 27.5)[:, None, None]
    touch[..., -1] |= ~luna[:, None] & (gap[..., -1] < 247.5)
    first = torch.where(touch.any(-1), touch.float().argmax(-1), 42)
    at = torch.where(touch.any(-1), when.gather(1, first), torch.full_like(gap[..., 0], 9.0))
    good = ~luna[:, None] | (u[..., 0] * sign[:, None, 0] > 0.2)
    meets = good & (at < line[:, None] - 0.001)
    near = gap.amin(-1)
    soonest = (torch.where(meets, -at, torch.full_like(at, -99.0)) - near / 100000.0).argmax(1)
    aim = torch.where(meets.any(1), soonest, (-near).argmax(1))
    return (fire, aim, foot) if parts else (fire, aim)

def toward_later(core_at, line, me, sign, dirs):
    t = torch.where(line < 0.6, 0.5, 0.25) * line
    u = dirs[None] * sign[:, None]
    return ((core_at(t) - me)[:, None] * u).sum(-1).argmax(1)
