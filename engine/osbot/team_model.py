import torch
from torch import nn
from .sim import N_ABILITY, N_AIM, N_MOVE
from .arenas import NAMES
from .strikers import FROSTFIRE, IDS
from .team import FOE_READ, N_FAR, N_KIND, N_ROLE, OBJECTS, THING_SORTS, THING_SORTS_OLD, kind_at, terrain_sizes, WHOLE_STATS, MECH_STATS, HZ
LUNA = IDS['Luna']
SPLIT = (N_MOVE, N_AIM, N_ABILITY, N_FAR)
RULE_RANGE = (30.0, 20.0)
MATES, FOES = (2, 3)
OLD_KINDS = 3
OTHER_FIXED = 23
EGO = 172 + N_KIND
BUILD = 77
ROLE_TAIL = N_ROLE + 1 + 1 + len(NAMES) + 3 + 1 + BUILD

def layer(a, b):
    return nn.Sequential(nn.Linear(a, b), nn.LayerNorm(b), nn.SiLU())

class Body(nn.Module):
    few = None

    def __init__(self, sizes, out, extra=0, width=512, small=128, kinds=None, roles=None):
        super().__init__()
        kinds = kinds or sizes.get('kinds', OLD_KINDS)
        roles = roles or sizes.get('roles', 1)
        self.sizes, self.kinds, self.roles, self.profiles = (sizes, kinds, roles, kinds * roles)
        self.rule_by = None
        self.habit = None
        self.me = layer(sizes['ego'] + extra, 256)
        self.b0 = sizes['ego'] - BUILD
        self.role_at = sizes['ego'] - ROLE_TAIL
        self.build = nn.Parameter(torch.zeros(self.profiles, BUILD, 256))
        self.other = nn.Sequential(layer(sizes['other'], small), layer(small, small))
        if sizes.get('foe'):
            with torch.no_grad():
                self.other[0][0].weight[:, -FOE_READ:] = 0
        self.thing = nn.Sequential(layer(sizes['thing'], 64), layer(64, 64))
        self.maps = 'terrain' in sizes
        if self.maps:
            self.terrain = nn.Sequential(layer(sizes['terrain'], 64), layer(64, 64))
        self.trunk = nn.Sequential(layer(256 + 4 * small + 64 + 64 * self.maps, width), layer(width, width))
        self.last = nn.Linear(width, out * self.profiles)
        nn.init.orthogonal_(self.last.weight, 0.01)
        nn.init.zeros_(self.last.bias)
        self.hz = tuple(sizes['hz']) if sizes.get('hz') else None
        if self.hz:
            e, o, k, f = self.hz
            with torch.random.fork_rng(devices=[]):
                self.hz_me = nn.Parameter(torch.zeros(256, e))
                self.hz_other = nn.Parameter(torch.zeros(small, o))
                self.hz_thing = nn.Sequential(layer(f, 64), layer(64, 64))
                self.hz_trunk = nn.Parameter(torch.zeros(width, 64))

    def add_rule_by(self, ranges=RULE_RANGE):
        with torch.random.fork_rng(devices=[]):
            self.rule_by = nn.Linear(self.last.in_features, 1 + N_AIM)
        nn.init.zeros_(self.rule_by.weight)
        nn.init.zeros_(self.rule_by.bias)
        self.rule_by.to(self.last.weight.device)
        self.rule_range = tuple((float(x) for x in ranges))

    def add_habit(self):
        from .rule_habit import Habit
        self.habit = Habit(self.sizes).to(self.last.weight.device)

    def profile(self, obs, kind):
        if self.roles == 1:
            return kind
        role = obs[..., self.role_at:self.role_at + N_ROLE].argmax(-1)
        return kind * self.roles + role

    def base_width(self):
        s = self.sizes
        return s['ego'] + (MATES + FOES) * s['other'] + OBJECTS * s['thing'] + (s['tiles'] * s['terrain'] if self.maps else 0)

    def forward(self, obs, kind, extra=None, by=False, frozen=False):
        s, n = (self.sizes, MATES + FOES)
        role = None if self.roles == 1 else obs[..., self.role_at:self.role_at + N_ROLE].argmax(-1)
        hz_e = hz_o = hz_t = None
        base = self.base_width()
        if obs.shape[-1] != base:
            tail, obs = (obs[..., base:], obs[..., :base])
            if self.hz:
                hz_e, hz_o, hz_t = tail.split((self.hz[0], n * self.hz[1], self.hz[2] * self.hz[3]), -1)
        if self.maps:
            ego, other, thing, ground = obs.split((s['ego'], n * s['other'], OBJECTS * s['thing'], s['tiles'] * s['terrain']), -1)
        else:
            ego, other, thing = obs.split((s['ego'], n * s['other'], OBJECTS * s['thing']), -1)
        other = other.unflatten(-1, (n, s['other']))
        if hz_o is None:
            other = self.other(other)
        else:
            o0 = self.other[0][0](other) + torch.nn.functional.linear(hz_o.unflatten(-1, (n, self.hz[1])), self.hz_other)
            other = self.other[1](self.other[0][2](self.other[0][1](o0)))
        there = thing.unflatten(-1, (OBJECTS, s['thing']))
        seen = self.thing(there).masked_fill(there[..., :1] < 0.5, 0.0).amax(-2)
        mates, foes = (other[..., :MATES, :], other[..., MATES:, :])
        if hz_e is None:
            me = self.read_me(ego, kind, extra) if role is None else self.read_me(ego, kind, extra, role)
        else:
            me = self.read_me(ego, kind, extra, role, hz_e)
        parts = [me, mates.amax(-2), mates.mean(-2), foes.amax(-2), foes.mean(-2), seen]
        if self.maps:
            tiles = ground.unflatten(-1, (s['tiles'], s['terrain']))
            parts.append(self.terrain(tiles).masked_fill(tiles[..., :1] < 0.5, 0.0).amax(-2))
        if hz_t is None:
            x = self.trunk(torch.cat(parts, -1))
        else:
            boxes = hz_t.unflatten(-1, (self.hz[2], self.hz[3]))
            danger = self.hz_thing(boxes).masked_fill(boxes[..., :1] < 0.5, 0.0).amax(-2)
            t0 = self.trunk[0][0](torch.cat(parts, -1)) + torch.nn.functional.linear(danger, self.hz_trunk)
            x = self.trunk[1](self.trunk[0][2](self.trunk[0][1](t0)))
        out = self._pick(lambda w, b: torch.nn.functional.linear(x, w, b), self.last.weight, self.last.bias, kind, role)
        if not by:
            assert self.rule_by is None, 'this brain has outputs for the rule lesson: ask for them (by=True), or it would play without them'
            return out
        res = torch.tanh(self.rule_by(x.detach()))
        res = torch.cat([self.rule_range[0] * res[..., :1], self.rule_range[1] * res[..., 1:]], -1)
        if role is not None:
            res = res * ((kind == IDS['Dubu']) & (role == 0))[..., None]
        return (out.detach() if frozen else out, res)

    def _pick(self, f, w, b, kind, role):

        def own(x, i):
            x = x.unflatten(-1, (self.kinds, -1))
            return x.gather(-2, i[..., None, None].expand(*i.shape, 1, x.shape[-1])).squeeze(-2)
        if self.roles == 1:
            return own(f(w, b), kind)
        if self.few is not None:
            have, slot = self.few
            i = slot[kind] * self.roles + role
            y = f(w.unflatten(0, (self.kinds, self.roles, -1))[have].flatten(0, 2), None if b is None else b.unflatten(0, (self.kinds, self.roles, -1))[have].flatten())
            y = y.unflatten(-1, (len(have) * self.roles, -1))
            return y.gather(-2, i[..., None, None].expand(*i.shape, 1, y.shape[-1])).squeeze(-2)
        W = w.unflatten(0, (self.kinds, self.roles, -1))
        B = None if b is None else b.unflatten(0, (self.kinds, self.roles, -1))
        out = None
        for r in range(self.roles):
            y = own(f(W[:, r].flatten(0, 1), None if B is None else B[:, r].flatten()), kind)
            out = y if out is None else torch.where((role == r)[..., None], y, out)
        return out

    def read_me(self, ego, kind, extra=None, role=None, hz_e=None):
        lin, b0 = (self.me[0], self.b0)
        x = ego[..., :b0] if extra is None else torch.cat([ego[..., :b0], extra], -1)
        w = lin.weight
        shared = torch.nn.functional.linear(x, torch.cat([w[:, :b0], w[:, b0 + BUILD:]], 1), lin.bias)
        if hz_e is not None and self.hz:
            shared = shared + torch.nn.functional.linear(hz_e, self.hz_me)
        e = ego[..., b0:]
        own = self._pick(lambda w, _: e @ w.unflatten(0, (-1, BUILD)).permute(1, 0, 2).flatten(1), self.build.flatten(0, 1), None, kind, role)
        return self.me[2](self.me[1](shared + own))

def split_builds(state, kinds, ego, prefixes=('actor.', 'critic.')):
    for net in prefixes:
        out = sum(SPLIT) if net in ('actor.', '') else 1
        known = state[f'{net}last.weight'].shape[0] // out
        if f'{net}build' in state:
            own = state[f'{net}build']
        else:
            w = state[f'{net}me.0.weight'].clone()
            own = w[:, ego - BUILD:ego].T[None].expand(known, -1, -1).clone()
            w[:, ego - BUILD:ego] = 0
            state[f'{net}me.0.weight'] = w
        if len(own) < kinds:
            own = torch.cat([own, own.new_zeros(kinds - len(own), *own.shape[1:])])
        state[f'{net}build'] = own
    return state

def to_profiles(state, kinds, prefixes=('actor.', 'critic.')):
    home = {s: r for r, s in enumerate(FROSTFIRE)}
    for net in prefixes:
        w, b, own = (state[net + 'last.weight'], state[net + 'last.bias'], state[net + 'build'])
        out = len(w) // kinds
        W, B = (w.view(kinds, out, -1), b.view(kinds, out))
        idx = torch.arange(kinds).repeat_interleave(N_ROLE)
        keep = torch.tensor([home.get(s) == r for s in range(kinds) for r in range(N_ROLE)], dtype=own.dtype, device=own.device)
        head = torch.tensor([s not in home or home[s] == r for s in range(kinds) for r in range(N_ROLE)], dtype=w.dtype, device=w.device)
        state[net + 'last.weight'] = (W[idx] * head[:, None, None]).reshape(kinds * N_ROLE * out, -1).clone()
        state[net + 'last.bias'] = (B[idx] * head[:, None]).reshape(-1).clone()
        state[net + 'build'] = own[idx] * keep[:, None, None]
    return state

def seed_new(state, kinds, prefixes=('actor.', 'critic.')):
    for net in prefixes:
        w, b = (state[net + 'last.weight'], state[net + 'last.bias'])
        out = len(w) // (kinds * N_ROLE)
        W, B = (w.view(kinds * N_ROLE, out, -1).clone(), b.view(kinds * N_ROLE, out).clone())
        for k in range(kinds):
            for r in range(N_ROLE):
                p, donor = (k * N_ROLE + r, FROSTFIRE[r] * N_ROLE + r)
                if donor < len(W) and (not W[p].any()) and (not B[p].any()) and W[donor].any():
                    W[p], B[p] = (W[donor], B[donor])
        state[net + 'last.weight'], state[net + 'last.bias'] = (W.reshape_as(w), B.reshape_as(b))
    return state

def add_sorts(state, sizes, prefixes=('actor.', 'critic.')):
    have = sizes['thing'] - (THING_WIDTH_OLD - THING_SORTS_OLD)
    add = THING_SORTS - have
    if have < THING_SORTS_OLD or add <= 0:
        return sizes
    for net in prefixes:
        w = state[net + 'thing.0.0.weight']
        state[net + 'thing.0.0.weight'] = torch.cat([w, w.new_zeros(len(w), add)], 1)
    return dict(sizes, thing=sizes['thing'] + add)
THING_WIDTH_OLD = 16

def add_kinds(state, sizes, prefixes=('actor.', 'critic.')):
    known = sizes.get('kinds', OLD_KINDS)
    tail = FOE_READ if sizes.get('foe') else 0
    if known >= N_KIND or sizes['other'] - tail != OTHER_FIXED + known:
        return sizes
    add, at = (N_KIND - known, kind_at() + known)
    for net in prefixes:
        w = state[net + 'me.0.weight']
        state[net + 'me.0.weight'] = torch.cat([w[:, :at], w.new_zeros(len(w), add), w[:, at:]], 1)
        w, o = (state[net + 'other.0.0.weight'], sizes['other'] - N_ROLE - tail)
        state[net + 'other.0.0.weight'] = torch.cat([w[:, :o], w.new_zeros(len(w), add), w[:, o:]], 1)
    return dict(sizes, ego=sizes['ego'] + add, other=sizes['other'] + add)

def add_foe(state, sizes, prefixes=('actor.', 'critic.')):
    if sizes.get('foe'):
        return sizes
    for net in prefixes:
        w = state[net + 'other.0.0.weight']
        state[net + 'other.0.0.weight'] = torch.cat([w, w.new_zeros(len(w), FOE_READ)], 1)
    return dict(sizes, other=sizes['other'] + FOE_READ, foe=True)

def with_press(z, res):
    return torch.cat([z[..., :3], z[..., 3:4] + res[..., :1], z[..., 4:]], -1)

def aim_with(z, res, ab):
    return z + res[..., 1:] * (ab == 3)[..., None]

def noise(lp, greedy):
    return None if greedy else torch.log(-torch.log(torch.rand_like(lp).clamp(1e-09, 1 - 1e-07)))

def pick(lp, drawn):
    return lp.argmax(-1) if drawn is None else (lp - drawn).argmax(-1)

class Lied:

    def __init__(self, net):
        self.net, self.style = (net, net.style)

    def reads_hazards(self):
        return self.net.reads_hazards()

    def act(self, obs, mask, kind, greedy=False):
        s = self.net.sizes
        at = s['ego'] + MATES * s['other'] + OTHER_FIXED - N_ROLE
        B = obs.shape[0]
        o = obs.clone()
        ar = torch.arange(N_KIND, device=obs.device)
        for f in range(FOES):
            c = at + f * s['other']
            shift = 1 + (torch.arange(B, device=obs.device) * 7 + f * 3) % (N_KIND - 1)
            idx = (ar - shift[:, None]) % N_KIND
            block = o[..., c:c + N_KIND]
            o[..., c:c + N_KIND] = block.gather(-1, idx[:, None].expand_as(block))
        return self.net.act(o, mask, kind, greedy)

class TeamPolicy(nn.Module):

    def __init__(self, sizes):
        super().__init__()
        self.sizes = dict(sizes)
        self.style = (0.5, 0.5, 0.5)
        self.actor = Body(sizes, sum(SPLIT))
        self.critic = Body(sizes, 1, extra=sizes['whole'])
        if sizes.get('rule_by'):
            self.actor.add_rule_by(sizes['rule_by'])
        if sizes.get('rule_habit'):
            self.actor.add_habit()

    def add_rule_habit(self, live=True, luna=False, luna_ready=False, dubu=True):
        if self.actor.habit is None:
            self.actor.add_habit()
            self.actor.habit.live.fill_(float(live))
            self.sizes['rule_habit'] = True
        for on, name in ((luna, 'luna'), (luna_ready, 'luna_ready')):
            if on:
                getattr(self.actor.habit, name).fill_(1.0)
        if not dubu:
            self.actor.habit.dubu.fill_(0.0)

    def add_rule_by(self, ranges=RULE_RANGE):
        if self.actor.rule_by is None:
            self.actor.add_rule_by(ranges)
            self.sizes['rule_by'] = list(self.actor.rule_range)

    def only(self, strikers):
        few = None
        if strikers is not None:
            key, kept = (tuple(sorted(strikers)), self.__dict__.setdefault('_few', {}))
            if key not in kept:
                have = torch.tensor(key, device=self.actor.last.weight.device)
                slot = torch.full((self.actor.kinds,), 10 ** 6, dtype=torch.long, device=have.device)
                slot[have] = torch.arange(len(have), device=have.device)
                kept[key] = (have, slot)
            few = kept[key]
        self.actor.few = self.critic.few = few

    def pin_foe(self):

        def hook(g):
            g = g.clone()
            g[:, -FOE_READ:] = 0
            return g
        for body in (self.actor, self.critic):
            body.other[0][0].weight.register_hook(hook)

    def pin_hazard(self):
        for body in (self.actor, self.critic):
            for name, p in body.named_parameters():
                if name.startswith('hz_'):
                    p.requires_grad_(False)

    def reads_hazards(self):
        a = self.actor
        return bool(a.hz) and bool(a.hz_me.any() or a.hz_other.any() or a.hz_trunk.any())

    def reads_foes(self):
        return bool(self.actor.other[0][0].weight[:, -FOE_READ:].any())

    def logps(self, obs, mask, kind, raw=False, ab=None, frozen=False, seen=None):
        by, habit = (self.actor.rule_by is not None, None if isinstance(ab, str) else self.actor.habit)
        assert ab is not None or not (by or habit is not None), 'this brain has rule outputs or the habit: pass ab=, the ability taken (or "off")'
        if not by or isinstance(ab, str):
            x = (self.actor(obs, kind, by=True)[0] if by else self.actor(obs, kind)).split(SPLIT, -1)
        else:
            y, res = self.actor(obs, kind, by=True, frozen=frozen)
            x = list(y.split(SPLIT, -1))
            x[2] = with_press(x[2], res)
            x[1] = aim_with(x[1], res, ab)
        out = [(y.masked_fill(~mask, -1000000000.0) if i == 2 else y).float().log_softmax(-1) for i, y in enumerate(x)]
        logits = x[2].float()
        if habit is not None:
            from . import rule_habit as RH
            on, g, h, bump = habit(obs, kind, mask[..., 3], seen)
            out[2] = RH.ability(out[2], mask, on, g)
            out[1] = RH.aim(out[1], on, h, bump, ab)
            logits = torch.where(on[..., None], out[2], logits)
        return (out, logits) if raw else out

    @staticmethod
    def parts(a, kind):
        return ((a[..., 2] > 0) & (a[..., 2] != 4), (a[..., 2] == 3) & (kind == 2) | (a[..., 2] == 5) & (kind == LUNA))

    @classmethod
    def joint(cls, lps, a, kind):
        move, aim, ab, far = (lp.gather(-1, a[..., i:i + 1]).squeeze(-1) for i, lp in enumerate(lps))
        aimed, warps = cls.parts(a, kind)
        return move + aim * aimed + ab + far * warps

    @staticmethod
    def entropy(lps, kind):
        move, aim, ab, far = (-(lp.exp() * lp.clamp(min=-50)).sum(-1) for lp in lps)
        p = lps[2].exp().detach()
        return move + aim * (p[..., 1:4].sum(-1) + p[..., 5]) + ab + far * (p[..., 3] * (kind == 2) + p[..., 5] * (kind == LUNA))

    def act(self, obs, mask, kind, greedy=False, seen=None):
        habit = self.actor.habit
        if self.actor.rule_by is None and habit is None:
            lps = self.logps(obs, mask, kind)
            a = torch.stack([pick(lp, noise(lp, greedy)) for lp in lps], -1)
        else:
            by = self.actor.rule_by is not None
            y = self.actor(obs, kind, by=by)
            y, res = y if by else (y, None)
            x = list(y.split(SPLIT, -1))
            if by:
                x[2] = with_press(x[2], res)
            x[2] = x[2].masked_fill(~mask, -1000000000.0)
            lps = [y.float().log_softmax(-1) for y in x]
            if habit is not None:
                from . import rule_habit as RH
                on, g, h, bump = habit(obs, kind, mask[..., 3], seen)
                lps[2] = RH.ability(lps[2], mask, on, g)
            drawn = [noise(lp, greedy) for lp in lps]
            ab = pick(lps[2], drawn[2])
            if by:
                lps[1] = aim_with(x[1], res, ab).float().log_softmax(-1)
            if habit is not None:
                lps[1] = RH.aim(lps[1], on, h, bump, ab)
            a = torch.stack([pick(lps[0], drawn[0]), pick(lps[1], drawn[1]), ab, pick(lps[3], drawn[3])], -1)
        aimed, warps = self.parts(a, kind)
        a = torch.stack([a[..., 0], a[..., 1] * aimed, a[..., 2], torch.where(warps, a[..., 3], 3)], -1)
        return (a, self.joint(lps, a, kind))

    def value(self, obs, whole, kind):
        return self.critic(obs, kind, whole).squeeze(-1)

def save_team(net, path):
    torch.save(dict(team=True, sizes=net.sizes, state=net.state_dict(), style=list(net.style)), path)

def load_team(path, device='cuda', maps=None, hazard=False):
    d = torch.load(path, map_location=device, weights_only=True)
    sizes, state = (d['sizes'], d['state'])
    known = sizes.get('kinds', OLD_KINDS)
    sizes = add_kinds(state, sizes)
    sizes = add_sorts(state, sizes)
    sizes = add_foe(state, sizes)
    if (had := sizes['ego']) < EGO:
        before = min(had, EGO - 1)
        flag = EGO - 1 - BUILD
        for k in ('actor.me.0.weight', 'critic.me.0.weight'):
            w = state[k]
            w = torch.cat([w[:, :had], w.new_zeros(len(w), EGO - 1 - before), w[:, had:]], 1)
            state[k] = torch.cat([w[:, :flag], w.new_zeros(len(w), 1), w[:, flag:]], 1)
        sizes = dict(sizes, ego=EGO)
    fresh = []
    if 'terrain' not in sizes:
        sizes = dict(sizes, **maps or terrain_sizes())
        for k in ('actor.trunk.0.0.weight', 'critic.trunk.0.0.weight'):
            w = state[k]
            state[k] = torch.cat([w, w.new_zeros(len(w), 64)], 1)
        fresh = ['actor.terrain', 'critic.terrain']
    if not sizes.get('stats'):
        players = (sizes['whole'] - 8) // 15
        w = state['critic.me.0.weight']
        state['critic.me.0.weight'] = torch.cat([w, w.new_zeros(len(w), players * WHOLE_STATS)], 1)
        sizes = dict(sizes, whole=sizes['whole'] + players * WHOLE_STATS)
    sizes = dict(sizes, stats=True)
    if not sizes.get('mech'):
        players = (sizes['whole'] - 8) // (15 + WHOLE_STATS)
        w = state['critic.me.0.weight']
        state['critic.me.0.weight'] = torch.cat([w, w.new_zeros(len(w), players * MECH_STATS)], 1)
        sizes = dict(sizes, whole=sizes['whole'] + players * MECH_STATS)
    sizes = dict(sizes, mech=True)
    if hazard and (not sizes.get('hz')):
        sizes = dict(sizes, hz=HZ)
    roles = sizes.get('roles', 1)
    net = TeamPolicy(dict(sizes, kinds=max(N_KIND, known), roles=N_ROLE)).to(device)
    K = net.actor.kinds
    split_builds(state, K * roles, sizes['ego'])
    for net_, out in (('actor.', sum(SPLIT)), ('critic.', 1)):
        w, b = (state[net_ + 'last.weight'], state[net_ + 'last.bias'])
        miss = K * roles * out - len(w)
        if miss > 0:
            state[net_ + 'last.weight'] = torch.cat([w, w.new_zeros(miss, w.shape[1])])
            state[net_ + 'last.bias'] = torch.cat([b, b.new_zeros(miss)])
    if roles == 1:
        to_profiles(state, K)
    seed_new(state, K)
    sizes = dict(sizes, roles=N_ROLE)
    own = net.state_dict()
    if fresh:
        state.update({k: v for k, v in own.items() if k.startswith(tuple(fresh))})
    state.update({k: v for k, v in own.items() if k not in state and '.hz_' in k})
    net.load_state_dict(state)
    net.style = tuple(d.get('style', (0.5, 0.5, 0.5)))
    return net.eval()
