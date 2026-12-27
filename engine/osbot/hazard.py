import math
import torch
from .kits import BIG, BIG_LIFE, BIG_NEAR, BIG_R, BIG_SPEED, BLAST_GAP, BLAST_LIFE, BLAST_N, BLAST_R, BLAST_SPEED, KAI_AHEAD, BLOCK_BACK, BLOCK_CLEAR, BLOCK_LIFE, BLOCK_R, BLOCK_SPEED, CLEAVE_R, JUG_BOX, LOG_BRAKE, LOG_HALF, LOG_LIFE, LOG_R, LOG_SPEED, LOG_WAIT, MISSILE_HIGH, MISSILE_LIFE, MISSILE_LOW, MISSILE_LOW_T, MISSILE_R, MISSILE_SLOT, ROCKET_R, ROCKET_SLOT, ROCKET_SWEET, SLAM_R, SLAM_TOUCH, THORN_AHEAD, THORN_LIFE, THORN_R, THORN_SPEED, WARP_R, WARP_SEEK, WARP_SPEED, turned
from .strikers import IDS
KINDS = ('primary', 'secondary', 'log', 'leap', 'slam', 'block', 'thorn', 'warp', 'warp_shot', 'jab', 'kick', 'missile', 'juggernaut', 'rocket', 'rocket_sweet', 'cleave', 'blast', 'big_blast')
N_HZ = len(KINDS)
K = {k: i for i, k in enumerate(KINDS)}
EPS = 0.0001
PAD = 1.0
NO_WAY = 9999.0
MISSILE_PACE = (MISSILE_LOW, MISSILE_HIGH, MISSILE_LOW_T)
DUBU, ESTELLE, JULIETTE, LUNA, X, KAI = (IDS['Dubu'], IDS['Estelle'], IDS['Juliette'], IDS['Luna'], IDS['X'], IDS['Kai'])

def _ceil_ticks(x, dt):
    return torch.ceil((x - EPS) / dt).clamp(min=0)

def _alive_ticks(t, dt):
    return torch.ceil((t - EPS) / dt).clamp(min=0)

def _across(d):
    return torch.stack([-d[..., 1], d[..., 0]], -1)

class _Entries:

    def __init__(self, sim):
        self.sim, self.rows = (sim, [])

    def add(self, kind, valid, p0, d, *, lo=0.0, hi=0.0, W=0.0, r=0.0, a=0.0, b=0.0, j0=0.0, j1=0.0, hr=True, homing=None, sector=None, block=None):
        self.rows.append(dict(kind=kind, valid=valid, p0=p0, d=d, lo=lo, hi=hi, W=W, r=r, a=a, b=b, j0=j0, j1=j1, hr=hr, homing=homing, sector=sector, block=block))

def _t(x, like):
    return x if torch.is_tensor(x) else torch.full_like(like, float(x))

def _k(sim, name, default):
    v = sim.k(name, default)
    return v[..., 0] if torch.is_tensor(v) else v

def _entries(sim):
    c, s, dt = (sim.c, sim.s, sim.c.dt)
    E = _Entries(sim)
    who, pos = (sim.who, s['pos'])
    zero = torch.zeros_like(s['sp'])
    alive = s['dead'] <= 0
    free = sim._free()
    act, adir = (s['act'], s['adir'])
    act_t = sim.active_t
    first = lambda i: _ceil_ticks(act[..., i] - act_t[..., i], dt)
    last = lambda i: _alive_ticks(act[..., i], dt) - 1
    hit_opp = s['hit_opp']
    for i in (1, 2):
        cap = sim.radius[..., i] > 0
        dash = (sim.p['dash_speed'] > 0) & (i == 2)
        live = alive & cap & (act[..., i] > EPS) & torch.where(dash, free, True)
        if sim.kits:
            live = live & ~(sim.is_estelle & (s['hit_core'][..., 1] | hit_opp[:, :, 1].any(-1)) & (i == 1))
        jw, jl = (first(i), last(i))
        v = torch.where(dash, sim.p['dash_speed'], 0.0) * dt
        box = sim.p['box'][..., i] if 'box' in sim.p else torch.zeros_like(cap)
        rad = sim.radius[..., i].clamp(min=0)
        E.add(K['primary' if i == 1 else 'secondary'], live, pos, adir[:, :, i], lo=sim.p['start'][..., i], hi=sim.reach[..., i], W=torch.where(box, rad, 0.0), r=torch.where(box, 0.0, rad), a=v * (1 - jw), b=v, j0=jw, j1=jl, block=hit_opp[:, :, i])
    if not sim.kits:
        sector_entries(E, sim, alive)
        return E
    dubu = who == DUBU
    life = _k(sim, 'log_life', LOG_LIFE)
    flyt = s['flyt'][..., 0]
    log = dubu & (flyt > EPS)
    age = life - flyt
    jb = _ceil_ticks(LOG_WAIT - age, dt)
    rolling = s['flyv'][..., 0] > 0
    q = 1 - _k(sim, 'log_brake', LOG_BRAKE) * dt
    v1 = torch.where(rolling, s['flyv'][..., 0] * q, LOG_SPEED)
    size = _k(sim, 'log_size', 1.0)
    E.add(K['log'], log, s['fly'][:, :, 0], s['flyd'][:, :, 0], W=LOG_HALF * size, r=LOG_R * size, j0=torch.where(rolling, 0.0, jb), j1=_alive_ticks(flyt, dt) - 1, homing=('log', v1 * dt, _t(q, zero)))
    leap = dubu & alive & free & (act[..., 2] > EPS)
    jw, jl = (first(2), last(2))
    v = sim.p['dash_speed'] * dt
    E.add(K['leap'], leap, pos, adir[:, :, 2], r=SLAM_TOUCH, a=v * (1 - jw), b=v, j0=jw, j1=jl)
    end = pos + adir[:, :, 2] * (v * (jl - jw + 1))[..., None]
    E.add(K['slam'], leap, end, adir[:, :, 2], r=SLAM_R, j0=jl, j1=jl)
    blife = _k(sim, 'block_life', BLOCK_LIFE)
    sp_rel = _ceil_ticks(s['sp'] - dt, dt)
    pre = dubu & alive & free & (s['sp'] > EPS)
    dk = turned(s['sdir'], sim.block_fan)
    vb = BLOCK_SPEED * dt
    i_min = math.ceil((BLOCK_CLEAR - 1) / vb - 1e-06)
    n_alive = _alive_ticks(_t(blife, zero), dt)
    for k in range(5):
        spawn = pos + (dk[:, :, k] - s['sdir']) * BLOCK_BACK
        E.add(K['block'], pre, spawn, dk[:, :, k], r=BLOCK_R, a=vb * (1 - sp_rel), b=vb, j0=sp_rel + i_min, j1=sp_rel + n_alive - 1, block=s['sp_opp'])
        ft = s['flyt'][..., k + 1]
        fly = dubu & (ft > EPS)
        bage = blife - ft
        j0 = torch.ceil(((BLOCK_CLEAR - 1) / BLOCK_SPEED - bage) / dt - 1e-06).clamp(min=0)
        E.add(K['block'], fly, s['fly'][:, :, k + 1], s['flyd'][:, :, k + 1], r=BLOCK_R, a=vb, b=vb, j0=j0, j1=_alive_ticks(ft, dt) - 1, block=s['sp_opp'])
    est = who == ESTELLE
    tlife = _k(sim, 'thorn_life', THORN_LIFE)
    pre = est & alive & free & (s['sp'] > EPS)
    dk = turned(s['sdir'], sim.thorns())
    vt = THORN_SPEED * dt
    n_alive = _alive_ticks(_t(tlife, zero), dt)
    for k in range(7):
        E.add(K['thorn'], pre, pos + dk[:, :, k] * THORN_AHEAD, dk[:, :, k], r=THORN_R, a=vt * (1 - sp_rel), b=vt, j0=sp_rel, j1=sp_rel + n_alive - 1, block=s['sp_opp'])
        ft = s['flyt'][..., k]
        E.add(K['thorn'], est & (ft > EPS), s['fly'][:, :, k], s['flyd'][:, :, k], r=THORN_R, a=vt, b=vt, j0=0.0, j1=_alive_ticks(ft, dt) - 1, block=s['sp_opp'])
    warp = est & alive & free & (act[..., 2] > EPS)
    to = pos + adir[:, :, 2] * s['far'][..., None]
    to = sim._walls(to, sim.p['walk_r'], c.walk_x, c.walk_y, c.walk_diag)[0]
    to = sim.out_of_solids(to)
    jw = _ceil_ticks(act[..., 2] - dt, dt)
    E.add(K['warp'], warp, to, adir[:, :, 2], r=WARP_SEEK, hr=False, j0=jw, j1=jw, homing=('seek', jw))
    shot = est & (s['flyt'][..., 7] > EPS)
    E.add(K['warp_shot'], shot, s['fly'][:, :, 7], s['flyd'][:, :, 7], r=WARP_R, j0=0.0, j1=_alive_ticks(s['flyt'][..., 7], dt) - 1, homing=('shot', s['aim_at']))
    sector_entries(E, sim, alive)
    if sim.has_luna:
        luna = who == LUNA
        mlife = _k(sim, 'missile_life', MISSILE_LIFE)
        rel_t = _ceil_ticks(act[..., 1] - dt, dt)
        pre = luna & alive & free & (act[..., 1] > EPS)
        E.add(K['missile'], pre, pos, adir[:, :, 1], r=MISSILE_R, j0=rel_t, homing=('missile', _t(0.0, zero), _t(mlife, zero), MISSILE_PACE))
        mt = s['flyt'][..., MISSILE_SLOT]
        fly = luna & (mt > EPS)
        E.add(K['missile'], fly, s['fly'][:, :, MISSILE_SLOT], s['flyd'][:, :, MISSILE_SLOT], r=MISSILE_R, j0=zero, homing=('missile', mlife - mt, _t(mlife, zero), MISSILE_PACE))
        jug = luna & alive & free & (act[..., 2] > EPS)
        jw, jl = (first(2), last(2))
        v = sim.p['dash_speed'] * dt
        E.add(K['juggernaut'], jug, pos, adir[:, :, 2], lo=0.0, hi=JUG_BOX[0], W=JUG_BOX[1], a=v * (1 - jw), b=v, j0=jw, j1=jl)
        rt = s['flyt'][..., ROCKET_SLOT]
        rocket = luna & (rt > EPS)
        jr = _ceil_ticks(rt - dt, dt)
        at = s['fly'][:, :, ROCKET_SLOT]
        E.add(K['rocket'], rocket, at, s['flyd'][:, :, ROCKET_SLOT], r=ROCKET_R, j0=jr, j1=jr)
        E.add(K['rocket_sweet'], rocket, at, s['flyd'][:, :, ROCKET_SLOT], r=ROCKET_SWEET, j0=jr, j1=jr)
    if sim.has_kai:
        kai = who == KAI
        blife = _k(sim, 'blast_life', BLAST_LIFE)
        for k in range(BLAST_N):
            ft = s['flyt'][..., k]
            E.add(K['blast'], kai & (ft > EPS), s['fly'][:, :, k], s['flyd'][:, :, k], r=BLAST_R, j0=zero, homing=('missile', blife - ft, _t(blife, zero), (BLAST_SPEED, BLAST_SPEED, 0.0)))
        out0 = BLAST_N - s['shots']
        fire = kai & alive & free & (s['shots'] > 0)
        aim = adir[:, :, 1]
        for k in range(BLAST_N):
            jk = _ceil_ticks(k * BLAST_GAP - s['shot_e'], dt)
            E.add(K['blast'], fire & (out0 <= k), pos + aim * KAI_AHEAD, aim, r=BLAST_R, j0=jk, homing=('missile', _t(0.0, zero), _t(blife, zero), (BLAST_SPEED, BLAST_SPEED, 0.0)))
        glife = _k(sim, 'big_life', BIG_LIFE)
        pre = kai & alive & free & (s['sp'] > EPS)
        at = pos + s['sdir'] * KAI_AHEAD
        E.add(K['big_blast'], pre, at, s['sdir'], r=BIG_NEAR, j0=sp_rel, j1=sp_rel)
        E.add(K['big_blast'], pre, at, s['sdir'], r=BIG_R, j0=sp_rel, homing=('missile', _t(0.0, zero), _t(glife, zero), (BIG_SPEED, BIG_SPEED, 0.0)))
        ft = s['flyt'][..., BIG]
        E.add(K['big_blast'], kai & (ft > EPS), s['fly'][:, :, BIG], s['flyd'][:, :, BIG], r=BIG_R, j0=zero, homing=('missile', glife - ft, _t(glife, zero), (BIG_SPEED, BIG_SPEED, 0.0)))
    if sim.has_x:
        cleave = (who == X) & alive & free & (act[..., 1] > EPS)
        jw = first(1)
        R = CLEAVE_R * sim.x_grow()
        E.add(K['cleave'], cleave, pos, adir[:, :, 1], r=_t(R, zero), j0=jw, j1=last(1), block=hit_opp[:, :, 1])
    return E

def sector_entries(E, sim, alive):
    c, s, dt = (sim.c, sim.s, sim.c.dt)
    jul = sim.is_juliette & alive & (s['sp'] > EPS)
    into = c.sp_time - s['sp']
    jabs = torch.floor((sim.jab_at + EPS - into[..., None]) / dt)
    jabs = torch.where(jabs >= 0, jabs, 1000000000.0).amin(-1)
    kick = torch.floor((c.sp_kick_at + EPS - into) / dt)
    left = _alive_ticks(s['sp'], dt)
    for kind, j, arc in ((K['jab'], jabs, c.sp_jab_arc), (K['kick'], kick, c.sp_kick_arc)):
        ok = jul & (j >= 0) & (j < left)
        E.add(kind, ok, s['pos'], s['sdir'], j0=j.clamp(min=0), j1=j.clamp(min=0), sector=arc)

def hazards(sim):
    c, s, dt, n, P = (sim.c, sim.s, sim.c.dt, sim.n, sim.P)
    E = _entries(sim)
    vpos, hr_v = (s['pos'], sim.p['hit_r'])
    enemy = (sim.tm[:, None] != sim.tm[None, :])[None]
    v_alive = (s['dead'] <= 0)[:, :, None]
    obs = {k: [] for k in ('valid', 'inside', 't_hit', 'exit', 'exit_dir', 'gap', 'centre', 'axis', 'half_len', 'half_w', 'p0', 'L0', 'L1', 'W', 'rho', 'secR')}
    kinds, halves, homing = ([], [], [])
    zero = torch.zeros(n, P, device=s['pos'].device)
    for e in E.rows:
        T_ = lambda x: _t(x, zero)
        p0, d = (e['p0'], e['d'])
        d = torch.where(d.norm(dim=-1, keepdim=True) > 1e-06, d, torch.tensor([1.0, 0.0], device=d.device))
        d = d / d.norm(dim=-1, keepdim=True)
        lo, hi, W, r, a, b, j0, j1 = (T_(e[k]) for k in ('lo', 'hi', 'W', 'r', 'a', 'b', 'j0', 'j1'))
        rel = vpos[:, :, None] - p0[:, None]
        dO = d[:, None]
        u, w = ((rel * dO).sum(-1), (rel * _across(dO)).sum(-1))
        rho = r[:, None] + (hr_v[:, :, None] if e['hr'] else 0.0)
        B = lambda x: x[:, None]
        valid = (e['valid'][:, None] & enemy & v_alive).expand(n, P, P)
        if e['block'] is not None:
            valid = valid & ~_by_victim(sim, e['block'])
        hom = e['homing']
        if e['sector'] is not None:
            inside, t_hit, ex, ed, gap = _sector(sim, e, rel, d, hr_v)
            L0, L1 = (zero, T_(e['sector'][0]))
        elif hom is not None and hom[0] == 'missile':
            inside, t_hit, ex, ed, gap, L1 = _missile(sim, e, u, w, rho, d, hom)
            L0 = zero
        else:
            vv = (w.abs() - B(W)).clamp(min=0)
            h = (rho ** 2 - vv ** 2).clamp(min=0).sqrt()
            reach = vv < rho
            if hom is not None and hom[0] == 'log':
                v1, q = (hom[1], hom[2])
                geo = lambda m: B(v1) * (1 - B(q) ** m) / (1 - B(q)).clamp(min=1e-06)
                Y = ((u - h - B(hi)) * (1 - B(q)) / B(v1).clamp(min=1e-06)).clamp(max=1 - 1e-07)
                m = torch.where(Y > 0, torch.floor(torch.log1p(-Y) / torch.log(B(q))) + 1, 1.0).clamp(min=1)
                j = B(j0) + m - 1
                off = geo(m)
                inside = reach & (j <= B(j1)) & (u > off + B(lo) - h) & (u < off + B(hi) + h)
                L0, L1 = (lo, lo + v1 * (1 - q ** (j1 - j0 + 1).clamp(min=0)) / (1 - q).clamp(min=1e-06) + hi)
                t_hit = j * dt
            elif hom is not None and hom[0] == 'seek':
                gap0 = rel.norm(dim=-1)
                inside = gap0 <= rho
                jj = torch.floor((gap0 - WARP_R - hr_v[:, :, None]) / (WARP_SPEED * dt)).clamp(min=0)
                t_hit = (B(j0) + jj) * dt
                L0 = L1 = zero
            elif hom is not None and hom[0] == 'shot':
                target = _by_victim(sim, torch.nn.functional.one_hot(hom[1].long(), sim.T + 1)[..., 1:].bool())
                gap0 = rel.norm(dim=-1)
                jj = torch.floor((gap0 - rho) / (WARP_SPEED * dt)).clamp(min=0)
                inside = target & (jj <= B(j1))
                t_hit = jj * dt
                L0 = L1 = zero
            else:
                bp = B(b).clamp(min=1e-09)
                jm = torch.where(B(b) > 0, torch.maximum(B(j0), torch.floor((u - B(hi) - h - B(a)) / bp) + 1), B(j0))
                off = B(a) + B(b) * jm
                inside = reach & (jm <= B(j1)) & (u > off + B(lo) - h) & (u < off + B(hi) + h)
                t_hit = jm * dt
                L0, L1 = (a + b * j0 + lo, a + b * j1 + hi)
            ex, ed, gap = _rect_exit(u, w, B(L0), B(L1), B(W), rho, dO)
            if hom is not None and hom[0] == 'shot':
                ex, ed = (torch.full_like(ex, NO_WAY), torch.zeros_like(ed))
        inside = inside & valid
        obs['valid'].append(valid)
        obs['inside'].append(inside)
        obs['t_hit'].append(torch.where(inside, t_hit, 99.0))
        obs['exit'].append(torch.where(inside, ex, 0.0))
        obs['exit_dir'].append(ed * inside[..., None])
        obs['gap'].append(torch.where(valid, torch.where(inside, 0.0, gap), 10000.0))
        L0t, L1t = (T_(L0), T_(L1))
        obs['centre'].append(p0 + d * ((L0t + L1t) / 2)[..., None])
        obs['axis'].append(d)
        obs['half_len'].append((L1t - L0t).abs() / 2 + (r if e['sector'] is None else zero))
        obs['half_w'].append(W + (r if e['sector'] is None else T_(e['sector'][0])))
        obs['p0'].append(p0)
        obs['L0'].append(L0t)
        obs['L1'].append(L1t)
        obs['W'].append(W)
        obs['rho'].append(rho.expand(n, P, P))
        sec = e['sector']
        if sec is not None:
            R = sim._sized(sec)[0]
            obs['secR'].append(T_(R[..., 0] if torch.is_tensor(R) else R))
        else:
            obs['secR'].append(zero)
        halves.append(math.radians(sec[1] / 2) if sec is not None else 0.0)
        homing.append(hom is not None and hom[0] == 'shot')
        kinds.append(e['kind'])
    out = {k: torch.stack(v, 3) for k, v in obs.items() if k not in PER_OWNER}
    for k in PER_OWNER:
        out[k] = torch.stack(obs[k], 2)
    dev = s['pos'].device
    out['kind'] = torch.tensor(kinds, device=dev)
    out['half'] = torch.tensor(halves, device=dev)
    out['homing'] = torch.tensor(homing, device=dev)
    out['sec'] = torch.tensor([i for i, x in enumerate(halves) if x > 0], dtype=torch.long, device=dev)
    out['sp_back'] = c.sp_back
    out['pos'] = vpos
    out['hr'] = hr_v
    return out
CANDIDATES, COMPASS = (4, 8)
PER_OWNER = ('centre', 'axis', 'half_len', 'half_w', 'p0', 'L0', 'L1', 'W', 'secR')

def for_victim(h, rows, victim):
    one = ('valid', 'inside', 't_hit', 'exit', 'exit_dir', 'gap', 'rho', 'pos', 'hr')
    fixed = ('kind', 'half', 'homing', 'sec')
    return {k: v if k in fixed or not torch.is_tensor(v) else v[rows, victim][:, None] if k in one else v[rows] for k, v in h.items()}

def summary(h, dense=False, most=0):
    n, V, O, H = h['inside'].shape
    flat = h['inside'].flatten(2)
    t = torch.where(flat, h['t_hit'].flatten(2), 99.0)
    soon = t.amin(-1)
    any_ = flat.any(-1)
    ex = torch.zeros(n, V, device=t.device)
    way = torch.zeros(n, V, 2, device=t.device)
    rows = None if dense else any_.any(-1).nonzero().flatten()
    if dense and 0 < most < n * V:
        i = any_.flatten().float().topk(most).indices
        e, w = _ways(for_victim(h, i // V, i % V))
        ex = torch.full((n * V,), NO_WAY, device=t.device).index_copy(0, i, e.flatten()).view(n, V)
        way = torch.zeros(n * V, 2, device=t.device).index_copy(0, i, w.flatten(0, 1)).view(n, V, 2)
    elif dense:
        ex, way = _ways(h)
    elif len(rows):
        sub = {k: v[rows] if torch.is_tensor(v) and v.dim() > 1 and (v.shape[0] == n) else v for k, v in h.items()}
        e, w = _ways(sub)
        ex[rows], way[rows] = (e, w)
    return dict(inside_any=any_, t_hit=torch.where(any_, soon, 99.0), exit=torch.where(any_, ex, 0.0), exit_dir=way * any_[..., None])

def _ways(h):
    inside = h['inside']
    n, V, O, H = inside.shape
    flat = inside.flatten(2)
    t = torch.where(flat, h['t_hit'].flatten(2), 99.0)
    k = min(CANDIDATES, flat.shape[-1])
    key = t * 100000.0 - torch.where(flat, h['exit'].flatten(2).clamp(max=NO_WAY), 0.0)
    idx = key.topk(k, -1, largest=False).indices
    own = h['exit_dir'].flatten(2, 3).gather(2, idx[..., None].expand(-1, -1, -1, 2))
    ang = torch.arange(COMPASS, device=t.device) * (2 * math.pi / COMPASS)
    compass = torch.stack([ang.cos(), ang.sin()], -1).expand(n, V, -1, -1)
    dirs = torch.cat([own, compass], 2)
    dirs = dirs / dirs.norm(dim=-1, keepdim=True).clamp(min=1e-06)
    need = _ray_exit(h, dirs)
    need = torch.where(inside[:, :, None], need, 0.0).flatten(3).amax(-1) + PAD
    ok = torch.cat([own.norm(dim=-1) > 0.5, torch.ones(n, V, COMPASS, dtype=torch.bool, device=t.device)], 2)
    end = h['pos'][:, :, None] + dirs * need[..., None]
    ok = ok & ~_in_any(h, end)
    need = torch.where(ok, need, 1000000000.0)
    best, i = need.min(-1)
    way = dirs.gather(2, i[..., None, None].expand(-1, -1, 1, 2)).squeeze(2)
    stuck = (inside & h['homing']).flatten(2).any(-1) | (best >= 100000000.0)
    return (torch.where(stuck, NO_WAY, best), way * ~stuck[..., None])

def _in_region_at(h, qx, qy, sl=slice(None)):
    p0, ax = (h['p0'][:, None, None, :, sl], h['axis'][:, None, None, :, sl])
    rx, ry = (qx - p0[..., 0], qy - p0[..., 1])
    u, w = (rx * ax[..., 0] + ry * ax[..., 1], -rx * ax[..., 1] + ry * ax[..., 0])
    L0, L1, W = (h[k][:, None, None, :, sl] for k in ('L0', 'L1', 'W'))
    rho = h['rho'][:, :, None, :, sl]
    du = torch.maximum(L0 - u, u - L1).clamp(min=0)
    dw = (w.abs() - W).clamp(min=0)
    rect = du * du + dw * dw < rho * rho
    half = h['half'][sl]
    if not bool((half > 0).any()):
        return rect
    bx, by = (rx + ax[..., 0] * h['sp_back'], ry + ax[..., 1] * h['sp_back'])
    dist = (bx * bx + by * by).sqrt().clamp(min=1.0)
    tr = h['hr'][:, :, None, None, None]
    ang = torch.acos(((bx * ax[..., 0] + by * ax[..., 1]) / dist).clamp(-1, 1))
    sec = (dist < h['secR'][:, None, None, :, sl] + tr) & (ang < half + torch.atan(tr / dist))
    return torch.where(half > 0, sec, rect)

def _in_region(h, pts):
    return _in_region_at(h, pts[..., 0][..., None, None], pts[..., 1][..., None, None])

def _in_any(h, pts):
    live = (h['valid'] & ~h['homing'])[:, :, None]
    return (_in_region(h, pts) & live).flatten(3).any(-1)

def _ray_exit(h, dirs, steps=14, far=1200.0):
    px, py = (h['pos'][..., 0][:, :, None, None, None], h['pos'][..., 1][:, :, None, None, None])
    p0, ax = (h['p0'][:, None, None], h['axis'][:, None, None])
    rx, ry = (px - p0[..., 0], py - p0[..., 1])
    u, w = (rx * ax[..., 0] + ry * ax[..., 1], -rx * ax[..., 1] + ry * ax[..., 0])
    dx, dy = (dirs[..., 0][..., None, None], dirs[..., 1][..., None, None])
    du, dw = (dx * ax[..., 0] + dy * ax[..., 1], -dx * ax[..., 1] + dy * ax[..., 0])
    L0, L1, W = (h[k][:, None, None] for k in ('L0', 'L1', 'W'))
    rho = h['rho'][:, :, None]
    best = torch.full_like(du, 1000000000.0)
    tiny = 1e-09

    def take(tt, ok):
        nonlocal best
        best = torch.where(ok & (tt >= 0), torch.minimum(best, tt), best)
    for sgn in (1.0, -1.0):
        tt = (sgn * (W + rho) - w) / torch.where(dw.abs() > tiny, dw, tiny)
        uu = u + tt * du
        take(tt, (dw * sgn > tiny) & (uu >= L0) & (uu <= L1))
    for L, sgn in ((L0 - rho, -1.0), (L1 + rho, 1.0)):
        tt = (L - u) / torch.where(du.abs() > tiny, du, tiny)
        ww = w + tt * dw
        take(tt, (du * sgn > tiny) & (ww.abs() <= W))
    for Lc, su in ((L0, -1.0), (L1, 1.0)):
        for sw in (1.0, -1.0):
            fu, fw = (u - Lc, w - sw * W)
            b = fu * du + fw * dw
            cc = fu * fu + fw * fw - rho * rho
            tt = -b + (b * b - cc).clamp(min=0).sqrt()
            take(tt, ((u + tt * du - Lc) * su >= -0.0001) & ((w + tt * dw - sw * W) * sw >= -0.0001))
    out = torch.where(best >= 100000000.0, 0.0, best)
    sec = h['sec']
    if len(sec) == 0:
        return out
    lo_ = torch.zeros(out.shape[:-1] + (len(sec),), device=u.device)
    hi_ = torch.full_like(lo_, far)
    sl = sec
    for _ in range(steps):
        mid = (lo_ + hi_) / 2
        ins = _in_region_at(h, px + dx * mid, py + dy * mid, sl)
        lo_, hi_ = (torch.where(ins, mid, lo_), torch.where(ins, hi_, mid))
    return out.index_copy(-1, sec, hi_)

def _by_victim(sim, x):
    n, P = (x.shape[0], sim.P)
    out = torch.zeros(n, P, P, dtype=x.dtype, device=x.device)
    o = torch.arange(P, device=x.device)[:, None].expand(-1, sim.T)
    out[:, sim.foes, o] = x
    return out

def _rect_exit(u, w, L0, L1, W, rho, dO):
    cu, cw = (torch.maximum(torch.minimum(u, L1), L0), w.clamp(-W, W))
    du, dw = (u - cu, w - cw)
    dd = (du ** 2 + dw ** 2).sqrt()
    out_core = dd > 1e-06
    side = torch.where(w >= 0, 1.0, -1.0)
    lat, back, fwd = (W - w.abs() + rho, u - L0 + rho, L1 - u + rho)
    best = torch.minimum(lat, torch.minimum(back, fwd))
    ex = torch.where(out_core, rho - dd, best)
    lu = torch.where(out_core, du / dd.clamp(min=1e-06), torch.where(lat <= best, 0.0, torch.where(back <= fwd, -1.0, 1.0)))
    lw = torch.where(out_core, dw / dd.clamp(min=1e-06), torch.where(lat <= best, side, 0.0))
    across = _across(dO)
    ed = dO * lu[..., None] + across * lw[..., None]
    return (ex.clamp(min=0) + PAD, ed, (dd - rho).clamp(min=0))

def _missile(sim, e, u, w, rho, d, hom):
    dt = sim.c.dt
    B = lambda x: x[:, None]
    age0, life = (B(hom[1]), B(hom[2]))
    lo_v, hi_v, lo_t = hom[3]
    F = lambda t: lo_v * t.clamp(max=lo_t) + hi_v * (t - lo_t).clamp(min=0)

    def Finv(x):
        return torch.where(x <= lo_v * lo_t, x / max(lo_v, 1e-09), lo_t + (x - lo_v * lo_t) / hi_v)
    total = F(life) - F(age0)
    vv = w.abs()
    reach = vv < rho
    h = (rho ** 2 - vv ** 2).clamp(min=0).sqrt()
    s_hit = (u - h).clamp(min=0)
    ok = reach & (u + h > 0) & (s_hit <= total)
    t_need = Finv(F(age0) + s_hit) - age0
    k = torch.ceil(t_need / dt - 1e-06).clamp(min=1)
    j = B(e['j0'] if torch.is_tensor(e['j0']) else torch.zeros_like(hom[1])) + k - 1
    ex, ed, gap = _rect_exit(u, w, torch.zeros_like(u), total, torch.zeros_like(u), rho, d[:, None])
    return (ok, j * dt, ex, ed, gap, total[:, 0])

def _sector(sim, e, rel, d, hr_v):
    c, dt = (sim.c, sim.c.dt)
    arc = sim._sized(e['sector'])
    R = arc[0] if not torch.is_tensor(arc[0]) else arc[0][..., 0][:, None]
    half = math.radians(arc[1] / 2)
    dO = d[:, None]
    rr = rel + dO * c.sp_back
    dist = rr.norm(dim=-1).clamp(min=1.0)
    tr = hr_v[:, :, None]
    ang = torch.acos(((rr * dO).sum(-1) / dist).clamp(-1, 1))
    inside = (dist < R + tr) & (ang < half + torch.atan(tr / dist))
    t_hit = e['j0'][:, None] * dt + torch.zeros_like(dist)
    radial = R + tr - dist
    sgn = torch.where(dO[..., 0] * rr[..., 1] - dO[..., 1] * rr[..., 0] >= 0, 1.0, -1.0)
    co, si = (math.cos(half), math.sin(half))
    bx = dO[..., 0] * co - dO[..., 1] * si * sgn
    by = dO[..., 0] * si * sgn + dO[..., 1] * co
    nx, ny = (-by * sgn, bx * sgn)
    p = rr[..., 0] * nx + rr[..., 1] * ny
    lat = tr - p
    use_r = radial <= lat
    ex = torch.where(use_r, radial, lat).clamp(min=0) + PAD
    ed = torch.where(use_r[..., None], rr / dist[..., None], torch.stack([nx, ny], -1))
    gap = torch.minimum((dist - R - tr).clamp(min=0), (p - tr).clamp(min=0) * (ang > half))
    return (inside, t_hit, ex, ed, gap)
