import warnings
import torch
from .arenas import NAMES
from .team import STYLES
from . import synergy
from .build import ACTIVE, BUILT, GEAR, GEAR_FORWARD, POOL, SPARK, prefer_useful, second_offer, useless_mask
N, NG = (len(POOL), len(GEAR))
IU = torch.triu_indices(N, N, 1)
SP = [POOL.index(a) for a in SPARK]
LEAD = POOL.index('Spark of Leadership')
FAMILIES = {'spark': SPARK, 'orb': ('Orb Ponderer', 'Orb Dancer', 'Orb Replicator', 'Orb Enjoyer', 'Orb Smasher'), 'energy': ('Catalyst', 'Egoist', 'Fire Up!', 'Orb Enjoyer', 'Quick Strike'), 'stagger': ('Spark of Resilience', 'Reptile Remedy', 'Bulk Up', 'Peak Performance', 'Reverberation', 'Big Fish', 'Berserker', 'Stagger Swagger', 'Tempo Swing'), 'size': ('Built Different', 'Big Fish', 'Might of the Colossus', 'Among Titans', 'Recovery Drone', 'Demolitionist', 'Rampage'), 'cooldown': ('Rapid Fire', 'Extra Special', 'Quick Strike', 'Twin Drive', 'Spark of Focus', 'Tactician', 'Adrenaline Rush', 'Reverberation', 'Inner Focus', 'Perfect Form', 'Hotshot', 'Primetime', 'Berserker'), 'power': ('Spark of Strength', 'Bulk Up', 'Might of the Colossus', 'Glass Cannon', 'Berserker', "Knife's Edge", 'Prize Fighter', 'Heavy Impact', 'Specialized Training', 'Explosive Entrance', 'Super Surge', 'Built Different', 'Missile Propulsion', 'Monumentalist', 'Deadeye', 'One-Two Punch', 'Heavy Handed', 'Hotshot'), 'speed': ('Spark of Agility', 'Peak Performance', 'Among Titans', 'Quick Reflexes', 'Glass Cannon', 'Berserker', 'Omega Infused Accelerator', "Knife's Edge", 'Stacks On Stacks', 'Fight or Flight', 'Egoist', 'Fire Up!', 'Orb Dancer', 'Stagger Swagger', 'Steam Train'), 'on_hit': ('Stacks On Stacks', 'Inner Focus', 'Fight or Flight', 'One-Two Punch', 'Perfect Form', 'Stinger', 'Tempo Swing'), 'knockout': ('Prize Fighter', 'Adrenaline Rush', "Knife's Edge", 'Recovery Drone', 'Omega Infused Accelerator', 'Rampage'), 'creation': ('Siege Machine', 'Timeless Creator', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things'), 'reach': ('Missile Propulsion', 'Siege Machine', 'Aerials', 'Chronoboost', 'Explosive Entrance', 'Super Surge')}
EXPLORE_W = torch.tensor([3.0 if f in ('spark', 'orb') else 1.0 for f in FAMILIES])
FAM = torch.zeros(len(FAMILIES), N)
for _f, _names in enumerate(FAMILIES.values()):
    FAM[_f, [POOL.index(a) for a in _names]] = 1.0
NF = len(FAMILIES)
FU = torch.triu_indices(NF, NF, 1)
N_FAM = NF + FU.shape[1] + 1
RIDGE = dict(base=100.0, pair=1000000.0, gear=100.0, fam=1000.0, syn=1000000000000.0, plan=100.0, mate=100.0, foe=100.0)
PLAN_TEMP = 0.1
FAST_SKIP = ('pair', 'syn')

def fam_terms(held):
    c = held.float() @ FAM.T.to(held.device)
    cross = c[..., FU[0]] * c[..., FU[1]]
    return torch.cat([c ** 2, cross, (held[..., LEAD].float() * c[..., 0])[..., None]], -1)

def fam_gain(held, w):
    M = FAM.to(held.device)
    c = held.float() @ M.T
    sq, cr, ld = (w[:, :NF], w[:, NF:NF + FU.shape[1]], w[:, -1])
    g = 2 * c * sq @ M + sq @ M
    W = torch.zeros(len(w), NF, NF, device=w.device)
    W[:, FU[0], FU[1]] = cr
    g = g + torch.einsum('kf,kfg->kg', c, W) @ M + torch.einsum('kfg,kg->kf', W, c) @ M + torch.einsum('kfg,fa,ga->ka', W, M, M)
    lead = held[:, LEAD].float()
    g = g + ld[:, None] * lead[:, None] * M[0][None]
    g[:, LEAD] = g[:, LEAD] + ld * (1 - lead) * (c[:, 0] + 1)
    return g

class DraftModel:

    def __init__(self, n_strikers=None, n_roles=3, device='cpu', n_maps=len(NAMES), comp=True):
        if n_strikers is None:
            from .strikers import STRIKERS
            n_strikers = len(STRIKERS)
        self.base = torch.zeros(n_strikers, n_roles, N, device=device)
        self.pair = torch.zeros(n_strikers, N, N, device=device)
        self.gear = torch.zeros(n_strikers, n_roles, NG, device=device)
        self.fam = torch.zeros(n_strikers, n_roles, N_FAM, device=device)
        self.syn = torch.zeros(n_strikers, n_roles, synergy.NC, device=device)
        self.lean_kind = torch.zeros(n_strikers, n_roles, device=device)
        self.lean_map = torch.zeros(n_strikers, n_roles, n_maps, device=device)
        self.lean_held = torch.zeros(n_strikers, n_roles, N, device=device)
        self.lean_sq = torch.zeros(n_strikers, n_roles, device=device)
        self.comp = comp
        self.lean_mate = torch.zeros(n_strikers, n_strikers, device=device)
        self.lean_foe = torch.zeros(n_strikers, n_strikers, device=device)
        self.device = device

    def plan_features(self, style, mp, striker, role, held, foe=None):
        k, rows = (len(style), torch.arange(len(style), device=self.device))
        u = (style - 0.5)[:, None]
        kr = torch.zeros(k, *self.lean_kind.shape, device=self.device)
        km = torch.zeros(k, *self.lean_map.shape, device=self.device)
        kh = torch.zeros(k, *self.lean_held.shape, device=self.device)
        for i in range(striker.shape[1]):
            s, r = (striker[:, i], role[:, i])
            kr[rows, s, r] += 1.0
            km[rows, s, r, mp] += 1.0
            kh[rows, s, r] += held[:, i].float()
        out = [u * kr.flatten(1), u * km.flatten(1), u * kh.flatten(1), u ** 2 * kr.flatten(1)]
        if self.comp:
            S = self.lean_mate.shape[0]
            mu = torch.triu_indices(S, S, 0, device=self.device)
            km2 = torch.zeros(k, S, S, device=self.device)
            T = striker.shape[1]
            for i in range(T):
                for j in range(i + 1, T):
                    a, b = (torch.minimum(striker[:, i], striker[:, j]), torch.maximum(striker[:, i], striker[:, j]))
                    km2[rows, a, b] += 1.0
            kf = torch.zeros(k, S, S, device=self.device)
            if foe is not None:
                for i in range(T):
                    for j in range(foe.shape[1]):
                        kf[rows, striker[:, i], foe[:, j]] += 1.0
            out += [u * km2[:, mu[0], mu[1]], u * kf.flatten(1)]
        return torch.cat(out, 1)

    def plan_value(self, mp, striker, role, held, foe=None):
        lin = (self.lean_kind[striker, role] + self.lean_map[striker, role, mp[:, None]] + (held.float() * self.lean_held[striker, role]).sum(-1)).sum(-1)
        if self.comp:
            T = striker.shape[1]
            for i in range(T):
                for j in range(i + 1, T):
                    lin = lin + self.lean_mate[striker[:, i], striker[:, j]]
            if foe is not None:
                lin = lin + self.lean_foe[striker[:, :, None], foe[:, None, :]].sum((1, 2))
        u = torch.tensor(STYLES, device=self.device) - 0.5
        return lin[:, None] * u + self.lean_sq[striker, role].sum(-1)[:, None] * u ** 2

    def comp_size(self):
        S = self.lean_mate.shape[0]
        return (S * (S + 1) // 2, S * S) if self.comp else (0, 0)

    def plan_size(self):
        return self.lean_kind.numel() + self.lean_map.numel() + self.lean_held.numel() + self.lean_sq.numel() + sum(self.comp_size())

    def value(self, striker, role, held):
        S = self.pair.shape[0]
        bad = self._useless(striker, held.device)
        held = held & ~bad
        both = (held.float() @ self.pair.permute(2, 0, 1).reshape(N, S * N)).view(-1, S, N)
        v = self.base[striker, role] + both[torch.arange(len(striker), device=both.device), striker]
        w = self.fam[striker, role]
        if w.abs().sum() > 0:
            v = v + fam_gain(held, w)
        ws = self.syn[striker, role]
        if ws.abs().sum() > 0:
            v = v + synergy.gain(held, ws)
        return v.masked_fill(bad, 0.0)

    def _useless(self, striker, device):
        m = useless_mask(device)
        pad = torch.zeros(max(self.base.shape[0] - len(m), 0), N, dtype=torch.bool, device=device)
        return torch.cat([m, pad])[striker]

    def features(self, striker, role, held, gear=None):
        k = len(striker)
        held = held & ~self._useless(striker, held.device)
        b = torch.zeros(k, *self.base.shape, device=self.device)
        b[torch.arange(k), striker, role] = held.float()
        h = held.float()
        iu = IU.to(h.device)
        p = torch.zeros(k, self.pair.shape[0], iu.shape[1], device=self.device)
        p[torch.arange(k), striker] = h[:, iu[0]] * h[:, iu[1]]
        g = torch.zeros(k, *self.gear.shape, device=self.device)
        if gear is not None:
            has = gear >= 0
            g[torch.arange(k, device=has.device)[has], striker[has], role[has], gear[has]] = 1.0
        sp = torch.zeros(k, *self.fam.shape, device=self.device)
        sp[torch.arange(k), striker, role] = fam_terms(held)
        sy = torch.zeros(k, *self.syn.shape, device=self.device)
        sy[torch.arange(k), striker, role] = synergy.features(held)
        return torch.cat([b.flatten(1), p.flatten(1), g.flatten(1), sp.flatten(1), sy.flatten(1)], 1)

    def sizes(self):
        S = self.pair.shape[0]
        mate, foe = self.comp_size()
        return [('base', self.base.numel()), ('pair', S * IU.shape[1]), ('gear', self.gear.numel()), ('fam', self.fam.numel()), ('syn', self.syn.numel()), ('plan', self.plan_size() - mate - foe), ('mate', mate), ('foe', foe)]

    def penalty(self, ridge=None, device='cpu'):
        r = dict(RIDGE) if ridge is None else ridge if isinstance(ridge, dict) else {k: float(ridge) for k in RIDGE}
        return torch.cat([torch.full((n,), float(r.get(k, RIDGE[k])), device=device) for k, n in self.sizes()])

    def columns(self, blocks):
        out = []
        for k, n in self.sizes():
            out.append(torch.full((n,), k in blocks, dtype=torch.bool))
        return torch.cat(out)

    def flat(self):
        S, iu = (self.pair.shape[0], IU)
        parts = [self.base.flatten(), self.pair[:, iu[0], iu[1]].flatten(), self.gear.flatten(), self.fam.flatten(), self.syn.flatten(), self.lean_kind.flatten(), self.lean_map.flatten(), self.lean_held.flatten(), self.lean_sq.flatten()]
        if self.comp:
            mu = torch.triu_indices(S, S, 0)
            parts += [self.lean_mate.cpu()[mu[0], mu[1]], self.lean_foe.flatten()]
        return torch.cat([p.cpu() for p in parts])

    def unflat(self, w):
        f = len(w)
        S, iu = (self.pair.shape[0], IU.to(w.device))
        nb, npair, ng = (self.base.numel(), S * iu.shape[1], self.gear.numel())
        self.base = w[:nb].view_as(self.base)
        p = torch.zeros(S, N, N, device=w.device)
        p[:, iu[0], iu[1]] = w[nb:nb + npair].view(S, -1)
        self.pair = p + p.transpose(1, 2)
        self.gear = w[nb + npair:nb + npair + ng].view_as(self.gear)
        ns = self.fam.numel()
        self.fam = w[nb + npair + ng:nb + npair + ng + ns].view_as(self.fam)
        nsy = self.syn.numel()
        self.syn = w[nb + npair + ng + ns:nb + npair + ng + ns + nsy].view_as(self.syn)
        at = nb + npair + ng + ns + nsy
        nplan = self.lean_kind.numel() + self.lean_map.numel() + self.lean_held.numel() + self.lean_sq.numel()
        if f >= at + nplan:
            q = w[at:at + nplan]
            a, b, c, d = q.split([self.lean_kind.numel(), self.lean_map.numel(), self.lean_held.numel(), self.lean_sq.numel()])
            self.lean_kind, self.lean_map, self.lean_held, self.lean_sq = (a.view_as(self.lean_kind), b.view_as(self.lean_map), c.view_as(self.lean_held), d.view_as(self.lean_sq))
            at += nplan
        nm, nf = self.comp_size()
        if self.comp and f >= at + nm + nf:
            mu = torch.triu_indices(S, S, 0, device=w.device)
            m = torch.zeros(S, S, device=w.device)
            m[mu[0], mu[1]] = w[at:at + nm]
            self.lean_mate = m + m.T - torch.diag(m.diagonal())
            self.lean_foe = w[at + nm:at + nm + nf].view(S, S)
        for k, v in self.state_dict().items():
            setattr(self, k, v.to(self.device))

    def pick_gear(self, striker, role, goalie, explore=0.0, gen=None):
        allowed = torch.zeros(len(striker), NG, dtype=torch.bool, device=self.device)
        nf = len(GEAR_FORWARD)
        allowed[goalie, nf:] = True
        allowed[~goalie, :nf] = True
        v = self.gear[striker, role].masked_fill(~allowed, -1000000000.0)
        pick = v.argmax(-1)
        explore = torch.as_tensor(explore, device=self.device)
        if (explore > 0).any():
            rand = torch.rand(allowed.shape, device=self.device, generator=gen).masked_fill(~allowed, -1.0).argmax(-1)
            go = torch.rand(len(pick), device=self.device, generator=gen) < explore
            pick = torch.where(go, rand, pick)
        return pick

    def state_dict(self):
        return dict(base=self.base, pair=self.pair, gear=self.gear, fam=self.fam, syn=self.syn, lean_map=self.lean_map, lean_kind=self.lean_kind, lean_held=self.lean_held, lean_sq=self.lean_sq, lean_mate=self.lean_mate, lean_foe=self.lean_foe)

    def load_state_dict(self, d):
        base, pair = (d['base'].to(self.device), d['pair'].to(self.device))
        k, known = (base.shape[-1], base.shape[0])
        if pair.dim() == 2:
            pair = pair[None].expand(known, -1, -1)
        self.base, self.pair = (self.base.clone(), self.pair.clone())
        self.base[:known, :, :k], self.pair[:known, :k, :k] = (base, pair)
        if 'gear' in d:
            self.gear = self.gear.clone()
            self.gear[:len(d['gear'])] = d['gear'].to(self.device)
        for k, now in (('fam', N_FAM), ('syn', synergy.NC)):
            if k in d and d[k].shape[-1] != now:
                warnings.warn(f"this draft model's {k!r} block has {d[k].shape[-1]} columns, the code {now}: it is left at 0, refit the model")
        if 'fam' in d and d['fam'].shape[-1] == N_FAM:
            self.fam = self.fam.clone()
            self.fam[:len(d['fam'])] = d['fam'].to(self.device)
        if 'syn' in d and d['syn'].shape[-1] == synergy.NC:
            self.syn = self.syn.clone()
            self.syn[:len(d['syn'])] = d['syn'].to(self.device)
        if 'lean_map' in d:
            for k in ('lean_kind', 'lean_map', 'lean_held', 'lean_sq'):
                old, new = (d[k].to(self.device), getattr(self, k).clone())
                new[tuple((slice(0, n) for n in old.shape))] = old
                setattr(self, k, new)
        for k in ('lean_mate', 'lean_foe'):
            if k in d:
                old, new = (d[k].to(self.device), getattr(self, k).clone())
                new[:old.shape[0], :old.shape[1]] = old
                setattr(self, k, new)

def plan_pick(v, temp, gen=None):
    if temp <= 0:
        return v.argmax(-1)
    p = torch.softmax((v - v.amax(-1, keepdim=True)) / temp, -1)
    return torch.multinomial(p, 1, generator=gen).flatten()

def built_mask(device, active_only=False):
    m = torch.zeros(N, dtype=torch.bool, device=device)
    m[[i for i in BUILT if not active_only or POOL[i] in ACTIVE]] = True
    return m

def lookahead(models, striker, role, held, pool, order, at, team_of):
    p = order[at]
    opts = prefer_useful((pool & ~held[p])[None], useless_mask(pool.device)[striker[p:p + 1]])[0]
    idx = opts.nonzero().flatten()
    score = torch.full((N,), -float('inf'), device=pool.device)
    if len(idx) == 0:
        return score
    k = len(idx)
    h = held[None].expand(k, -1, -1).clone()
    left = pool[None].expand(k, -1).clone()
    sgn = lambda q: 1.0 if team_of[q] == team_of[p] else -1.0
    mine = models[team_of[p]].value(striker[p:p + 1].expand(k), role[p:p + 1].expand(k), h[:, p])
    total = mine.gather(1, idx[:, None])[:, 0]
    h[torch.arange(k), p, idx] = True
    left[torch.arange(k), idx] = False
    for q in order[at + 1:]:
        o = prefer_useful(left & ~h[:, q], useless_mask(pool.device)[striker[q:q + 1]].expand(k, -1))
        v = models[team_of[q]].value(striker[q:q + 1].expand(k), role[q:q + 1].expand(k), h[:, q]).masked_fill(~o, -1000000000.0)
        best = v.argmax(-1)
        got = o.any(-1)
        total = total + sgn(q) * torch.where(got, v.gather(1, best[:, None])[:, 0], torch.zeros_like(total))
        h[torch.arange(k)[got], q, best[got]] = True
        left[torch.arange(k)[got], best[got]] = False
    score[idx] = total
    return score

def set_weights(won, lost, sets=3):
    dist, w = ({(won, lost): 1.0}, [])
    while dist:
        w.append(sum(dist.values()))
        nxt = {}
        for (a, b), q in dist.items():
            for st in ((a + 1, b), (a, b + 1)):
                if max(st) < sets:
                    nxt[st] = nxt.get(st, 0.0) + q / 2
        dist = nxt
    return w

def build_value(model, striker, role, held):
    h = held.float()
    v = (h * model.base[striker, role]).sum(-1) + (fam_terms(held) * model.fam[striker, role]).sum(-1)
    if model.pair.abs().sum() > 0:
        v = v + 0.5 * torch.einsum('kn,knm,km->k', h, model.pair[striker], h)
    return v

def future_value(models, striker, role, held, pool, seen, built, order, at, team_of, w, rollouts=16, gen=None):
    dev = pool.device
    p, P = (order[at], len(striker))
    bad = useless_mask(dev)
    opts = prefer_useful((pool & ~held[p])[None], bad[striker[p:p + 1]])[0]
    idx = opts.nonzero().flatten()
    score = torch.full((N,), -float('inf'), device=dev)
    if len(idx) == 0:
        return score
    k, R = (len(idx), rollouts)
    B, rows = (k * R, torch.arange(k * R, device=dev))
    h = held[None].expand(B, -1, -1).clone()
    left = pool[None].expand(B, -1).clone()
    sn = (seen | pool)[None].expand(B, -1).clone()
    opt = idx.repeat_interleave(R)
    h[rows, p, opt], left[rows, opt] = (True, False)
    me = models[team_of[p]]
    sgn = torch.tensor([1.0 if team_of[q] == team_of[p] else -1.0 for q in range(P)], device=dev)

    def greedy(q):
        o = prefer_useful(left & ~h[:, q], bad[striker[q:q + 1]].expand(B, -1))
        v = models[team_of[q]].value(striker[q:q + 1].expand(B), role[q:q + 1].expand(B), h[:, q]).masked_fill(~o, -1000000000.0)
        best, got = (v.argmax(-1), o.any(-1))
        h[rows[got], q, best[got]] = True
        left[rows[got], best[got]] = False

    def worth():
        return sum((sgn[q] * build_value(me, striker[q:q + 1].expand(B), role[q:q + 1].expand(B), h[:, q]) for q in range(P)))
    for q in order[at + 1:]:
        greedy(q)
    total = w[0] * worth()
    for wj in w[1:]:
        luck = torch.rand(R, N, device=dev, generator=gen).repeat(k, 1).masked_fill(~built | sn, -1.0)
        top = luck.argsort(-1, descending=True)[:, :8]
        left = torch.zeros(B, N, dtype=torch.bool, device=dev).scatter(1, top, True) & (luck >= 0)
        sn = sn | left
        for q in torch.randperm(P, device=dev, generator=gen).tolist():
            greedy(q)
        total = total + wj * worth()
    score[idx] = total.view(k, R).mean(-1)
    return score
FUTURE_FAST = False

class FutureTables:

    def __init__(self, model):
        self.m, self.t = (model, {})

    def __call__(self, striker, role):
        key = (striker, role)
        if key not in self.t:
            m = self.m
            one = torch.eye(N, dtype=torch.bool)
            s, r = (torch.full((N + 1,), striker), torch.full((N + 1,), role))
            v = m.value(s, r, torch.cat([torch.zeros(1, N, dtype=torch.bool), one])).double()
            two = (one[:, None] | one[None]).view(-1, N)
            h = torch.cat([torch.zeros(1, N, dtype=torch.bool), one, two])
            w = _worth64(m, striker, role, h)
            w1 = w[1:N + 1] - w[0]
            self.t[key] = tuple((x.numpy() for x in (v[0], v[1:] - v[0], w1, (w[N + 1:] - w[0]).view(N, N) - w1[:, None] - w1[None])))
        return self.t[key]

def _worth64(m, striker, role, held):
    h = held.double()
    return h @ m.base[striker, role].double() + fam_terms(held).double() @ m.fam[striker, role].double() + 0.5 * (h @ m.pair[striker].double() * h).sum(-1)

def future_fast(tables, striker, role, held, pool, seen, built, order, at, team_of, w, rollouts=16, gen=None):
    import numpy as np
    p, P, R = (order[at], len(striker), rollouts)
    bad = _bad_np()
    score = np.full(N, -np.inf)
    opts = pool & ~held[p]
    good = opts & ~bad[striker[p]]
    idx = np.flatnonzero(good if good.any() else opts)
    if len(idx) == 0:
        return score
    k = len(idx)
    B = k * R
    rows, opt = (np.arange(B), np.repeat(idx, R))
    own = [tables[team_of[q]](striker[q], role[q]) for q in range(P)]
    mine = [tables[team_of[p]](striker[q], role[q]) for q in range(P)]
    h = np.broadcast_to(held, (B, P, N)).copy()
    val = [np.broadcast_to(own[q][0] + own[q][1][held[q]].sum(0), (B, N)).copy() for q in range(P)]
    grow = [np.broadcast_to(mine[q][2] + mine[q][3][held[q]].sum(0), (B, N)).copy() for q in range(P)]
    sgn = [1.0 if team_of[q] == team_of[p] else -1.0 for q in range(P)]
    worth = np.full(B, sum((sgn[q] * (x[2][e].sum() + 0.5 * (x[3][np.ix_(e, e)].sum() - x[3][e, e].sum())) for q, (x, e) in enumerate(zip(mine, map(np.flatnonzero, held))))))
    left = np.broadcast_to(pool, (B, N)).copy()
    sn = np.broadcast_to(seen | pool, (B, N)).copy()

    def take(q, r, a):
        nonlocal worth
        worth[r] += sgn[q] * grow[q][r, a]
        h[r, q, a], left[r, a] = (True, False)
        val[q][r] += own[q][1][a]
        grow[q][r] += mine[q][3][a]

    def greedy(q):
        o = left & ~h[:, q]
        g = o & ~bad[striker[q]]
        o = np.where(g.any(-1, keepdims=True), g, o)
        best = np.where(o, val[q], -1000000000.0).argmax(-1)
        got = o[rows, best]
        if got.all():
            take(q, rows, best)
        else:
            take(q, rows[got], best[got])
    take(p, rows, opt)
    for q in order[at + 1:]:
        greedy(q)
    total = w[0] * worth
    for wj in w[1:]:
        luck = torch.rand(R, N, generator=gen).numpy()
        luck = np.where(~built | sn, -1.0, np.tile(luck, (k, 1)))
        top = np.argpartition(-luck, 7, axis=-1)[:, :8]
        left = np.zeros((B, N), dtype=bool)
        left[rows[:, None], top] = True
        left &= luck >= 0
        sn |= left
        for q in torch.randperm(P, generator=gen).tolist():
            greedy(q)
        total = total + wj * worth
    score[idx] = total.reshape(k, R).mean(-1)
    return score

def _bad_np():
    global _BAD
    if _BAD is None:
        m = useless_mask('cpu').numpy()
        import numpy as np
        _BAD = np.concatenate([m, np.zeros((64, N), dtype=bool)])
    return _BAD
_BAD = None

def choose(model, striker, role, held, options, explore=0.0, gen=None):
    options = prefer_useful(options & ~held, useless_mask(options.device)[striker])
    v = model.value(striker, role, held).masked_fill(~options | held, -1000000000.0)
    pick = v.argmax(-1)
    explore = torch.as_tensor(explore, device=options.device)
    if (explore > 0).any():
        luck = torch.rand(options.shape, device=options.device, generator=gen).masked_fill(~options | held, -1.0)
        rand = luck.argmax(-1)
        go = torch.rand(len(pick), device=options.device, generator=gen) < explore
        pick = torch.where(go, rand, pick)
    return pick

def combo_pick(held, opts, gen=None):
    M = FAM.to(opts.device).bool()
    fams = (M & held[None]).any(1) & (M & opts[None]).any(1)
    if not fams.any():
        return None
    f = torch.multinomial(EXPLORE_W.to(opts.device) * fams, 1, generator=gen)
    mates = (M[f[0]] & opts).nonzero().flatten()
    return mates[torch.randint(len(mates), (1,), device=opts.device, generator=gen)][0]

class Draft:

    def __init__(self, env, model, explore=0.0, record=True, team_explore=None, team_models=None, look=False, combo=0.0, seed_syn=0.0, plan_temp=PLAN_TEMP):
        self.env, self.model, self.record, self.combo, self.seed_syn = (env, model, record, combo, seed_syn)
        self.models = tuple(team_models) if team_models is not None else (model, model)
        self.look = tuple(look) if isinstance(look, (tuple, list)) else (look, look)
        sim, n = (env.sim, env.n)
        self.dev = sim.device
        T = env.team
        per = team_explore or (explore, explore)
        self.explore = torch.tensor([per[0]] * T + [per[1]] * T, device=self.dev)
        self.seen = torch.zeros(n, N, dtype=torch.bool, device=self.dev)
        self.set_xp = sim.s['xp'].clone()
        self.set_goals = torch.zeros(n, 2, device=self.dev)
        self.x, self.y = ([], [])
        self.raw = None
        self.gen = sim.gen
        self.striker = sim.who[0]
        self.role = env.role
        self.team_explore = per
        self.plan_temp = plan_temp
        self._acc = None
        self.track_slots = False
        self.slot = {}
        if env.plan_by_draft:
            env.plan_chooser = self.choose_plans

    @property
    def who(self):
        return self.env.sim.who

    def _features(self, rows):
        sim, T = (self.env.sim, self.env.team)
        held = sim.held[rows]
        r, P = held.shape[:2]
        st = self.who[rows]
        f = self.model.features(st.reshape(-1), self.role.repeat(r), held.reshape(r * P, N), sim.gear[rows].reshape(-1)).view(r, P, -1)
        style = self.env.style[rows].view(r, 2, T).mean(-1)
        mp = sim.s['map'][rows]
        q = [self.model.plan_features(style[:, t], mp, st[:, t * T:(t + 1) * T], self.role[t * T:(t + 1) * T].expand(r, -1), held[:, t * T:(t + 1) * T], foe=st[:, (1 - t) * T:(2 - t) * T]) for t in (0, 1)]
        return torch.cat([f[:, :T].sum(1) - f[:, T:].sum(1), q[0] - q[1]], 1)

    def choose_plans(self, rows):
        idx = rows.nonzero().flatten()
        if len(idx) == 0:
            return
        env, sim, T = (self.env, self.env.sim, self.env.team)
        r, held, mp = (len(idx), sim.held[idx], sim.s['map'][idx])
        who = self.who[idx]
        for t in (0, 1):
            v = self.model.plan_value(mp, who[:, t * T:(t + 1) * T], self.role[t * T:(t + 1) * T].expand(r, -1), held[:, t * T:(t + 1) * T], foe=who[:, (1 - t) * T:(2 - t) * T])
            pick = plan_pick(v, self.plan_temp, self.gen)
            rand = torch.randint(len(STYLES), (r,), device=self.dev, generator=self.gen)
            go = torch.rand(r, device=self.dev, generator=self.gen) < self.team_explore[t]
            env.plan[idx, t] = torch.tensor(STYLES, device=self.dev)[torch.where(go, rand, pick)]

    def start(self, done):
        if hasattr(self.env, 'take_due'):
            self.env.take_due(done)
        rows = done.nonzero().flatten()
        if len(rows) == 0:
            return
        sim = self.env.sim
        st = self.who[rows]
        if self.track_slots:
            gone = set(rows.tolist())
            self.slot = {key: v for key, v in self.slot.items() if key[0] not in gone}
        built = built_mask(self.dev, sim.active_only)
        luck = torch.rand(len(rows), N, device=self.dev, generator=self.gen).masked_fill(~built, -1.0)
        two = second_offer(luck.argsort(-1, descending=True), self.dev)[:, :2]
        offer = torch.zeros(len(rows), N, dtype=torch.bool, device=self.dev).scatter(1, two, True)
        self.seen[rows] = offer
        held = sim.held.clone()
        held[rows] = False
        P = sim.P
        T, r = (self.env.team, len(rows))
        pick = torch.zeros(r, P, dtype=torch.long, device=self.dev)
        for t in (0, 1):
            pl = slice(t * T, (t + 1) * T)
            pick[:, pl] = choose(self.models[t], st[:, pl].reshape(-1), self.role[pl].repeat(r), held[rows][:, pl].reshape(-1, N), offer[:, None].expand(-1, T, -1).reshape(-1, N), self.explore[pl].repeat(r), self.gen).view(r, T)
        held[rows] = torch.nn.functional.one_hot(pick.flatten(), N).bool().view(r, P, N)
        if self.seed_syn > 0:
            self._seed_synergy(rows, held, built)
        gear = sim.gear.clone()
        goalie = (torch.arange(P, device=self.dev) % self.env.team == 0).repeat(len(rows))
        g = torch.stack([self.models[t].pick_gear(st.reshape(-1), self.role.repeat(len(rows)), goalie, self.explore.repeat(len(rows)), self.gen).view(len(rows), P) for t in (0, 1)])
        gear[rows] = torch.where(torch.arange(P, device=self.dev) < self.env.team, g[0], g[1])
        sim.set_builds(held, gear)
        self.set_xp[rows] = sim.s['xp'][rows]
        self.set_goals[rows] = 0

    def _seed_synergy(self, rows, held, built):
        bad, S, CI = (useless_mask(self.dev), synergy.SRC.to(self.dev), synergy.CONV_IDX.to(self.dev))
        rand = lambda: float(torch.rand(1, device=self.dev, generator=self.gen))
        for i, row in enumerate(rows.tolist()):
            for p in range(held.shape[1]):
                if rand() >= self.seed_syn:
                    continue
                ok = built & ~bad[self.who[row, p]]
                convs = ok[CI].nonzero().flatten()
                c = convs[int(rand() * len(convs))]
                srcs = ((S[c] > 0) & ok).nonzero().flatten()
                if len(srcs) == 0:
                    continue
                k = min(len(srcs), 1 + (rand() < 0.4))
                take = srcs[torch.randperm(len(srcs), device=self.dev, generator=self.gen)[:k]]
                held[row, p] = False
                held[row, p, CI[c]] = True
                held[row, p, take] = True
                self.seen[row, CI[c]] = True
                self.seen[row, take] = True

    def after_step(self, info):
        goal = info['goal']
        self.set_goals += torch.stack([goal > 0, goal < 0], 1).float()
        if 'set_end' not in info:
            return
        ended = info['set_end'].nonzero().flatten()
        if len(ended) == 0:
            return
        if self.record:
            self.x.append(self._features(ended).cpu())
            self.y.append(self.set_goals[ended, 0] - self.set_goals[ended, 1])
        if self.raw is not None:
            sim, T = (self.env.sim, self.env.team)
            self.raw.append(dict(held=sim.held[ended].cpu(), who=sim.who[ended].cpu(), gear=sim.gear[ended].cpu(), map=sim.s['map'][ended].cpu(), style=self.env.style[ended].view(len(ended), 2, T).mean(-1).cpu(), y=(self.set_goals[ended, 0] - self.set_goals[ended, 1]).cpu()))
        over = info['match_end'][ended]
        going = ended[~over]
        if len(going):
            self._intermission(going, info['set_winner'][going])
        self.set_goals[ended] = 0
        if over.any():
            self.start(info['match_end'])

    def _intermission(self, rows, winner):
        sim, T, P = (self.env.sim, self.env.team, self.env.sim.P)
        built = built_mask(self.dev, sim.active_only)
        from .levels import level
        earned = level(sim.s['xp'][rows])
        luck = torch.rand(len(rows), N, device=self.dev, generator=self.gen).masked_fill(~built | self.seen[rows], -1.0)
        eight = luck.argsort(-1, descending=True)[:, :8]
        pool = torch.zeros(len(rows), N, dtype=torch.bool, device=self.dev).scatter(1, eight, True) & (luck >= 0)
        self.seen[rows] |= pool
        held = sim.held.clone()
        if self.combo > 0:
            self._offer_mates(rows, pool, held, built)
        elif FUTURE_FAST and self.look == ('future', 'future'):
            return self._future_picks(rows, winner, earned, pool, held, built)
        for i, row in enumerate(rows.tolist()):
            striker = self.who[row]
            order = self._order(earned[i], int(winner[i]), T)
            for at, p in enumerate(order, 1):
                opts = pool[i] & ~held[row, p]
                if not opts.any():
                    continue
                t = int(p >= T)
                if self.look[t] == 'future':
                    a_, b_ = (int(self.env.sets[row, t]), int(self.env.sets[row, 1 - t]))
                    cpu = self._cpu_models()
                    sc = future_value(cpu, striker.cpu(), self.role.cpu(), held[row].cpu(), pool[i].cpu(), self.seen[row].cpu(), built.cpu(), order, at - 1, [int(q >= T) for q in range(P)], set_weights(a_, b_), gen=self._cpu_gen)
                    k = sc.argmax().to(self.dev)
                    if float(self.explore[p]) > 0 and float(torch.rand(1, device=self.dev, generator=self.gen)) < float(self.explore[p]):
                        k = choose(self.models[t], striker[p:p + 1], self.role[p:p + 1], held[row, p:p + 1], opts[None], 1.0, self.gen)[0]
                elif self.look[t]:
                    sc = lookahead(self.models, striker, self.role, held[row], pool[i], order, at - 1, [int(q >= T) for q in range(P)])
                    k = sc.argmax()
                    if float(self.explore[p]) > 0 and float(torch.rand(1, device=self.dev, generator=self.gen)) < float(self.explore[p]):
                        k = choose(self.models[t], striker[p:p + 1], self.role[p:p + 1], held[row, p:p + 1], opts[None], 1.0, self.gen)[0]
                else:
                    k = choose(self.models[t], striker[p:p + 1], self.role[p:p + 1], held[row, p:p + 1], opts[None], self.explore[p:p + 1], self.gen)[0]
                if self.combo > 0 and float(torch.rand(1, device=self.dev, generator=self.gen)) < self.combo:
                    c = combo_pick(held[row, p], opts & ~useless_mask(self.dev)[striker[p]], self.gen)
                    k = k if c is None else c
                held[row, p, k] = True
                if self.track_slots:
                    self.slot[row, p, int(k)] = at
                pool[i, k] = False
        sim.set_builds(held)
        self.set_xp[rows] = sim.s['xp'][rows]

    def _future_picks(self, rows, winner, earned, pool, held, built):
        sim, T, P = (self.env.sim, self.env.team, self.env.sim.P)
        cpu = self._cpu_models()
        if getattr(self, '_tables', None) is None or self._tables[0] is not cpu:
            made = {}
            self._tables = (cpu, [made.setdefault(id(m), FutureTables(m)) for m in cpu])
        host = lambda x: x.cpu().numpy()
        H, Q, who, seen, blt, role = (host(held[rows]).copy(), host(pool).copy(), self.who[rows].tolist(), host(self.seen[rows]), host(built), self.role.tolist())
        lvl, win, sets, explore = (earned.cpu(), winner.tolist(), self.env.sets[rows].tolist(), self.explore.tolist())
        team_of = [int(q >= T) for q in range(P)]
        for i, row in enumerate(rows.tolist()):
            order = self._order(lvl[i], int(win[i]), T)
            for at, p in enumerate(order, 1):
                opts = Q[i] & ~H[i, p]
                if not opts.any():
                    continue
                t = team_of[p]
                k = int(future_fast(self._tables[1], who[i], role, H[i], Q[i], seen[i], blt, order, at - 1, team_of, set_weights(int(sets[i][t]), int(sets[i][1 - t])), gen=self._cpu_gen).argmax())
                if explore[p] > 0 and float(torch.rand(1, device=self.dev, generator=self.gen)) < explore[p]:
                    k = int(choose(self.models[t], self.who[row, p:p + 1], self.role[p:p + 1], torch.as_tensor(H[i, p:p + 1], device=self.dev), torch.as_tensor(opts[None], device=self.dev), 1.0, self.gen)[0])
                H[i, p, k], Q[i, k] = (True, False)
                if self.track_slots:
                    self.slot[row, p, k] = at
        held[rows] = torch.as_tensor(H, device=self.dev)
        sim.set_builds(held)
        self.set_xp[rows] = sim.s['xp'][rows]

    def _cpu_models(self):
        if getattr(self, '_cpu', None) is None:
            self._cpu = []
            for m in self.models:
                c = DraftModel(n_strikers=m.base.shape[0], n_roles=m.base.shape[1], device='cpu')
                c.load_state_dict({k: v.cpu() for k, v in m.state_dict().items()})
                self._cpu.append(c)
            self._cpu_gen = torch.Generator().manual_seed(int(torch.randint(1 << 30, (1,), device=self.dev, generator=self.gen)))
        return self._cpu

    def _offer_mates(self, rows, pool, held, built):
        M = FAM.to(self.dev).bool()
        bad = useless_mask(self.dev)
        P = held.shape[1]
        W = EXPLORE_W.to(self.dev)
        for i, row in enumerate(rows.tolist()):
            added = torch.zeros(N, dtype=torch.bool, device=self.dev)
            for p in range(P):
                if float(torch.rand(1, device=self.dev, generator=self.gen)) >= self.combo:
                    continue
                fams = (M & held[row, p][None]).any(1)
                if not fams.any():
                    continue
                f = torch.multinomial(W * fams, 1, generator=self.gen)[0]
                mates = (M[f] & built & ~self.seen[row] & ~held[row, p] & ~bad[self.who[row, p]]).nonzero().flatten()
                if len(mates) == 0:
                    continue
                new = mates[torch.randint(len(mates), (1,), device=self.dev, generator=self.gen)][0]
                slots = (pool[i] & ~added).nonzero().flatten()
                if len(slots) == 0:
                    break
                self._swap(i, row, pool, slots, new)
                added[new] = True

    def _swap(self, i, row, pool, slots, new):
        out = slots[torch.randint(len(slots), (1,), device=self.dev, generator=self.gen)][0]
        pool[i, out], pool[i, new] = (False, True)
        self.seen[row, out], self.seen[row, new] = (False, True)

    @staticmethod
    def _order(earned, winner, T):
        teams = [list(range(winner * T, winner * T + T)), list(range((1 - winner) * T, (1 - winner) * T + T))]
        ranked = [sorted(t, key=lambda p: -float(earned[p])) for t in teams]
        order = []
        for k in range(T):
            order += [ranked[0][k], ranked[1][k]]
        return order
