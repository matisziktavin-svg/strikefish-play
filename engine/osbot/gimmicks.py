import torch
from .arenas import DATA, FAR, distance, shape, bound
GATE, CONVEYOR, WELL, KOZONE, PAD, BLAST, TELEPORT, DRUM = (1, 2, 3, 4, 5, 6, 7, 8)
KINDS = 12
P_HASTE, P_LINGER, P_LINGER_T, P_RECHARGE, P_FRIC, P_SLOW_BELOW, P_SET_TO, P_BOOST, P_CAP = range(9)
P_CORE0, P_CORE, P_MAN0, P_MAN, P_DEAD, P_EXPLODE_R, P_DELAY, P_ROCK_ONLY, P_START_ON, P_ROUND_OFF = range(9, 19)
P_TEAM, P_TARGET, P_LIVE, P_DMG, P_AIM_X, P_AIM_Y, P_END = range(19, 26)
N_PARAM = 26
GATE_P = {P_HASTE: 0.0, P_LINGER: 1.0, P_LINGER_T: 1.25, P_RECHARGE: 4.0, P_FRIC: 0.5, P_SLOW_BELOW: 800.0, P_SET_TO: 1200.0, P_BOOST: 400.0, P_CAP: 2100.0}
CONVEYOR_P = {P_HASTE: 0.3, P_LINGER: 0.3, P_LINGER_T: 1.0, P_FRIC: -1.0, P_SLOW_BELOW: 700.0, P_SET_TO: 800.0, P_BOOST: 100.0, P_CAP: 2100.0}
WELL_P = {P_CORE0: 1800.0, P_CORE: 425.0, P_MAN0: 500.0, P_MAN: 100.0, P_DEAD: 100.0, P_DELAY: 0.0, P_ROCK_ONLY: 0.0, P_START_ON: 1.0, P_ROUND_OFF: 0.0, P_RECHARGE: 20.0}
SONIC_P = {**WELL_P, P_CORE0: -1800.0, P_CORE: -600.0, P_MAN0: -500.0, P_MAN: -100.0, P_DELAY: 0.5, P_ROCK_ONLY: 1.0, P_START_ON: 0.0, P_ROUND_OFF: 1.0}
WELL_SLOW, WELL_SLOW_T = (0.1, 0.1)
WELL_RATE = 5.0
EXPLODE = dict(man_kb=700.0, damage=600.0, core_kb=1600.0)
PAD_P = {P_DELAY: 3.0, P_RECHARGE: 60.0, P_LIVE: 2.0}
BLAST_P = {P_DELAY: 1.0, P_LIVE: 2.0, P_MAN: 900.0, P_DMG: 100.0, P_CORE: 2000.0, P_END: 160.0}
BLAST_EVERY = 0.1
TEAM = {'EAssignedTeam::TeamOne': 0, 'EAssignedTeam::TeamTwo': 1}
PAIRS = (('TeleV_Box_C_5', 'TeleV_Box_C_1'), ('TeleV_Box_C_0', 'TeleV_Box_C_4'))
TELE_AGAIN, TELE_OUT = (1.0, 55.0)
TELE_HIDE = 0.25
DRUM_KB = (500.0, 1920.0)
DRUM_P = {P_RECHARGE: 0.01, P_CORE: 1.5}
SIDE_DRUM_P = {P_RECHARGE: 5.0, P_CORE: 1.5}
BLAST_CREDIT = 2.0

def rows():
    out = []
    for m in DATA:
        linked = {}
        for i, b in enumerate(m['barriers']):
            for key in ('LinkedAnomalies', 'LinkedKOZones', 'LinkedActivationPads'):
                for a in b['own'].get(key, []):
                    linked.setdefault(a, []).append(i)
        mine = []
        for g in m['gimmicks']:
            cls, by = (g['cls'], {p.get('comp'): p for p in g['prims']})
            if cls == 'GTV_TemporarySplitGateSpeedZone_C':
                mine.append((GATE, shape(by['Box']), GATE_P, []))
            elif cls.startswith('GTV_TwoWayConveyer'):
                mine.append((CONVEYOR, shape(by['Box']), CONVEYOR_P, []))
            elif cls.startswith('GTV_UnstableAnomaly'):
                well = by['GravityWellBigCapsule']
                sonic = 'SonicBuffer' in cls
                p = dict(SONIC_P if sonic else WELL_P)
                p[P_EXPLODE_R] = by['ExplodeCapsule']['circle'][2] * (well['circle'][2] / 400.0 if sonic else 1.0)
                mine.append((WELL, shape(well), p, linked.get(g['actor'], [])))
            elif cls == 'KOV_Box_Dynamic_C':
                mine.append((KOZONE, shape(by['BoxCollision']), {P_START_ON: 0.0}, linked.get(g['actor'], [])))
            elif cls == 'GTV_ActivationPad_C':
                blasts = [x for x in m['gimmicks'] if x['actor'] in g['own']['LinkedWaterBlasters']]
                p = {**PAD_P, P_TEAM: TEAM[g['own']['AffectedTeams'][0]], P_TARGET: blasts[0]['actor']}
                mine.append((PAD, shape(by['CapsuleCollision']), p, linked.get(g['actor'], [])))
            elif cls == 'GTV_SummerSplashBlast_C':
                beam, end = (shape(by['BoxCollision']), shape(by['EndBoxCollision']))
                ally = g['own']['AllyTeam'] - 1
                aim = (-924.1, -259.9) if ally == 1 else (924.1, 259.9)
                sign = 1.0 if (end[0] - beam[0]) * beam[2] + (end[1] - beam[1]) * beam[3] > 0 else -1.0
                beam = beam[:2] + [beam[2] * sign, beam[3] * sign] + beam[4:]
                mine.append((BLAST, beam, {**BLAST_P, P_TEAM: ally, P_AIM_X: aim[0], P_AIM_Y: aim[1]}, []))
            elif cls == 'TeleportVolume_C' and any((g['actor'] in pr for pr in PAIRS)):
                pair = next((i for i, pr in enumerate(PAIRS) if g['actor'] in pr))
                other = next((x for x in PAIRS[pair] if x != g['actor']))
                box = by['BoxCollision']
                partner = next((x for x in m['gimmicks'] if x['actor'] == other))
                shift = partner['prims'][0]['box'][0] - box['box'][0]
                mine.append((TELEPORT, shape(box), {P_TARGET: other, P_AIM_X: shift, P_AIM_Y: float(pair)}, []))
            elif cls == 'Terrain_Map_Drum_C':
                mine.append((DRUM, bound([shape(p) for p in g['prims']]), DRUM_P, []))
            elif cls == 'Terrain_Map_Drum_Side_C':
                mine.append((DRUM, shape(by['BoxMiddle']), SIDE_DRUM_P, []))
        rows_ = []
        actors = row_actors(m)
        for k, sh, p, li in mine:
            if P_TARGET in p:
                p = {**p, P_TARGET: float(actors.index(p[P_TARGET]))}
            rows_.append((k, sh, p, li))
        out.append(rows_)
    return out

def row_actors(m):
    return [g['actor'] for g in m['gimmicks'] if g['cls'] in ('GTV_TemporarySplitGateSpeedZone_C', 'KOV_Box_Dynamic_C', 'GTV_ActivationPad_C', 'GTV_SummerSplashBlast_C') or g['cls'].startswith(('GTV_TwoWayConveyer', 'GTV_UnstableAnomaly', 'Terrain_Map_Drum')) or (g['cls'] == 'TeleportVolume_C' and any((g['actor'] in pr for pr in PAIRS)))]

class Table:

    def __init__(self, device, pieces):
        rs = rows()
        G = max(1, max((len(r) for r in rs)))
        kind = torch.zeros(len(rs), G, dtype=torch.long)
        prim = torch.tensor([FAR, FAR, 1.0, 0.0, 0.0, 0.0, 0.0]).repeat(len(rs), G, 1)
        par = torch.zeros(len(rs), G, N_PARAM)
        link = torch.zeros(len(rs), G, pieces, dtype=torch.bool)
        for m, r in enumerate(rs):
            for g, (k, sh, p, li) in enumerate(r):
                kind[m, g], prim[m, g] = (k, torch.tensor(sh))
                for i, v in p.items():
                    par[m, g, i] = v
                for i in li:
                    link[m, g, i] = True
        self.G = G
        self.kind, self.prim, self.par, self.link = (kind.to(device), prim.to(device), par.to(device), link.to(device))
        K = max(1, max((len(m.get('ko_boxes', [])) for m in DATA)))
        kov = torch.tensor([FAR, FAR, 1.0, 0.0, 0.0, 0.0, 0.0]).repeat(len(DATA), K, 1)
        off = torch.zeros(len(DATA), K, G, dtype=torch.bool)
        for i, m in enumerate(DATA):
            acts = row_actors(m)
            for k, b in enumerate(m.get('ko_boxes', [])):
                kov[i, k] = torch.tensor(shape(b))
                for a in b['disabled_by']:
                    if a in acts:
                        off[i, k, acts.index(a)] = True
        self.kov, self.kov_off = (kov.to(device), off.to(device))

class Gimmicks:

    def gimmick_state(self, n):
        self.gim = Table(self.device, self.arena.pieces)
        G, P = (self.gim.G, self.P)
        z = lambda *k: torch.zeros(n, *k, device=self.device)
        return dict(g_on=z(G).bool(), g_cd=z(G), g_wait=z(G), g_live=z(G), g_ignore=z(G).bool(), g_in=z(P, G).bool(), g_core_in=z(G).bool(), linger=z(P), linger_t=z(P), fric_t=z(), tele_t=z(P), tele_pair=z() - 1, hide_t=z(P), core_off=z(2), c_hold=z(), c_dest=z(2), g_by=z(G).long() - 1, blast_by=z(P).long() - 1, blast_t=z(P))

    def gimmick_reset(self, mask, mp):
        s, par = (self.s, self.gim.par[mp])
        on = (par[..., P_START_ON] > 0) & (self.gim.kind[mp] > 0)
        gate_on = self.gim.kind[mp] == GATE
        keep_cd = s['g_cd'] > 0
        fresh = torch.where(par[..., P_ROUND_OFF] > 0, False, (on | gate_on) & ~keep_cd)
        s['g_on'] = torch.where(mask[:, None], fresh, s['g_on'])
        s['g_wait'] = torch.where(mask[:, None], 0.0, s['g_wait'])
        s['g_live'] = torch.where(mask[:, None], 0.0, s['g_live'])
        splash = (self.gim.kind[mp] == PAD) | (self.gim.kind[mp] == KOZONE) | (self.gim.kind[mp] == BLAST)
        s['g_cd'] = torch.where(mask[:, None] & splash, 0.0, s['g_cd'])
        s['g_in'] = torch.where(mask[:, None, None], False, s['g_in'])
        s['g_core_in'] = torch.where(mask[:, None], False, s['g_core_in'])
        for k in ('linger', 'linger_t'):
            s[k] = torch.where(mask[:, None], 0.0, s[k])
        s['fric_t'] = torch.where(mask, 0.0, s['fric_t'])
        s['core_off'] = torch.where(mask[:, None], 0.0, s['core_off'])
        s['g_by'] = torch.where(mask[:, None], -1, s['g_by'])
        s['blast_by'] = torch.where(mask[:, None], -1, s['blast_by'])
        s['blast_t'] = torch.where(mask[:, None], 0.0, s['blast_t'])
        tele = self.gim.kind[mp] == TELEPORT
        first = torch.randint(0, 2, s['tele_pair'].shape, device=self.device, generator=self.gen).float()
        pair = torch.where(s['tele_pair'] < 0, first, 1 - s['tele_pair'])
        s['tele_pair'] = torch.where(mask & tele.any(-1), pair, s['tele_pair'])
        live = tele & (self.gim.par[mp][..., P_AIM_Y] == s['tele_pair'][:, None])
        s['g_on'] = torch.where(mask[:, None] & tele, live, s['g_on'])
        drum = self.gim.kind[mp] == DRUM
        s['g_on'] = torch.where(mask[:, None] & drum, True, s['g_on'])
        s['tele_t'] = torch.where(mask[:, None], 0.0, s['tele_t'])
        s['hide_t'] = torch.where(mask[:, None], 0.0, s['hide_t'])
        s['c_hold'] = torch.where(mask, 0.0, s['c_hold'])

    def gimmick_pieces_gone(self, gone):
        s, mp = (self.s, self.s['map'])
        hit = (self.gim.link[mp] & gone[:, None]).any(-1)
        kind = self.gim.kind[mp]
        s['g_on'] = s['g_on'] | hit & ((kind == WELL) | (kind == KOZONE))
        pad = hit & (kind == PAD)
        s['g_on'] = s['g_on'] & ~pad
        s['g_wait'] = torch.where(pad, self.gim.par[mp][..., P_DELAY], s['g_wait'])

    def gimmick_move(self, alive, hittable):
        s, c, dt, mp = (self.s, self.c, self.c.dt, self.s['map'])
        kind, prim, par = (self.gim.kind[mp], self.gim.prim[mp], self.gim.par[mp])
        col = lambda i: par[..., i]
        d, _ = distance(s['pos'][:, :, None], prim[:, None])
        inside = (d < self.p['walk_r'][..., None]) & alive[..., None] & (kind > 0)[:, None]
        dc, _ = distance(s['core'][:, None], prim)
        core_in = (dc < c.core_r) & (kind > 0)
        on = s['g_on']
        enter = inside & ~s['g_in']
        core_enter = core_in & ~s['g_core_in']
        gate, conv, well = (kind == GATE, kind == CONVEYOR, kind == WELL)
        fire = gate & on & (enter.any(1) | core_enter)
        took = (enter & (gate & on)[:, None]).any(-1)
        self._tally('gate_take', took)
        self._tally('gim_self', took)
        lift = enter & (gate & on)[:, None]
        leave = s['g_in'] & ~inside & conv[:, None]
        lift = lift | leave
        amount = torch.where(lift, col(P_LINGER)[:, None], 0.0).amax(-1)
        span = torch.where(lift, col(P_LINGER_T)[:, None], 0.0).amax(-1)
        new = lift.any(-1)
        s['linger'] = torch.where(new, amount, torch.where((enter & conv[:, None]).any(-1), 0.0, s['linger']))
        s['linger_t'] = torch.where(new, span, torch.where((enter & conv[:, None]).any(-1), 0.0, s['linger_t']))
        haste = (inside & conv[:, None]).float().mul(col(P_HASTE)[:, None]).amax(-1) + s['linger'] * (s['linger_t'] > 0)
        kick = core_enter & (gate & on | conv)
        sp = s['cv'].norm(dim=-1, keepdim=True)
        self._tally('gim_core', (core_enter & gate & on).any(-1) | (core_enter & well & on).any(-1) & (sp[:, 0] > 900))
        way = s['cv'] / sp.clamp(min=0.0001)
        k = kick.float().argmax(-1, keepdim=True)
        pick = lambda i: col(i).gather(1, k)
        boosted = torch.where(sp < pick(P_SLOW_BELOW), pick(P_SET_TO), torch.where(sp > pick(P_CAP), sp, sp + torch.minimum(pick(P_CAP) - sp, pick(P_BOOST))))
        boosted = torch.where(conv.gather(1, k), torch.where(sp < pick(P_SLOW_BELOW), pick(P_SET_TO), torch.where(sp > pick(P_CAP), sp, sp + pick(P_BOOST))), boosted)
        s['cv'] = torch.where(kick.any(-1, keepdim=True), way * boosted, s['cv'])
        s['fric_t'] = torch.where((core_enter & gate & on).any(-1), torch.maximum(s['fric_t'], torch.full_like(s['fric_t'], GATE_P[P_FRIC])), s['fric_t'])
        centre = prim[..., :2]
        rel = centre[:, None] - s['pos'][:, :, None]
        far = rel.norm(dim=-1)
        live = inside & (well & on)[:, None]
        force = torch.where(enter, col(P_MAN0)[:, None], col(P_MAN)[:, None]) * (far >= col(P_DEAD)[:, None])
        man_off = (rel / far.clamp(min=0.001)[..., None] * (force * live)[..., None]).sum(2)
        slowed = (live & (far >= col(P_DEAD)[:, None])).any(-1)
        relc = centre - s['core'][:, None]
        farc = relc.norm(dim=-1)
        livec = core_in & well & on
        force = torch.where(core_enter, col(P_CORE0), col(P_CORE)) * (farc >= col(P_DEAD))
        core_off = (relc / farc.clamp(min=0.001)[..., None] * (force * livec)[..., None]).sum(1)
        if c.well_force:
            pull = col(P_CORE) * (farc >= col(P_DEAD)) * WELL_RATE * dt
            s['cv'] = s['cv'] + (relc / farc.clamp(min=0.001)[..., None] * (pull * livec)[..., None]).sum(1)
            core_off = torch.zeros_like(core_off)
        else:
            left = (s['g_core_in'] & ~core_in & well).any(-1, keepdim=True)
            s['cv'] = torch.where(left, s['cv'] + s['core_off'], s['cv'])
        s['core_off'] = core_off
        touch_p = (far < col(P_EXPLODE_R)[:, None] + self.p['walk_r'][..., None]) & live & hittable[..., None] & (col(P_ROCK_ONLY) < 0.5)[:, None]
        touch_m = touch_p.any(1)
        touch_c = (farc < col(P_EXPLODE_R) + c.core_r) & livec
        start = (touch_m | touch_c) & (s['g_wait'] <= 0)
        s['g_by'] = torch.where(start, torch.where(touch_m, touch_p.float().argmax(1), -1), s['g_by'])
        s['g_wait'] = torch.where(start, col(P_DELAY) + 1e-06, s['g_wait'])
        due = (s['g_wait'] > 0) & (s['g_wait'] <= dt + 1e-06)
        s['g_wait'] = (s['g_wait'] - dt).clamp(min=0)
        boom = due & on & well
        pad, blast = (kind == PAD, kind == BLAST)
        armed = due & pad
        fired = due & blast
        s['g_on'] = s['g_on'] | armed | fired
        s['g_live'] = torch.where(fired, col(P_LIVE), s['g_live'])
        s['g_ignore'] = s['g_ignore'] & ~fired
        stepper = inside & hittable[..., None] & (self.tm[None, :, None] == col(P_TEAM)[:, None].long()) & (pad & on)[:, None]
        step = stepper.any(1)
        self._tally('gim_self', stepper.any(-1))
        target = col(P_TARGET).long()
        warn = torch.zeros_like(step).scatter(1, torch.where(step, target, 0), step) & blast & (s['g_live'] <= 0) & (s['g_wait'] <= 0)
        s['g_wait'] = torch.where(warn, col(P_DELAY), s['g_wait'])
        s['g_on'] = s['g_on'] & ~step
        s['g_cd'] = torch.where(step, col(P_RECHARGE), s['g_cd'])
        self._jets(blast, prim, col, alive, hittable)
        self._teleport(kind == TELEPORT, prim, col, alive, inside, core_in)
        if boom.any():
            self._explode(boom, centre, prim[..., 6], alive, hittable)
        s['g_on'] = s['g_on'] & ~fire & ~boom
        s['g_cd'] = torch.where(fire | boom, col(P_RECHARGE), s['g_cd'])
        ended = blast & (s['g_live'] > 0) & (s['g_live'] <= dt + 1e-06)
        s['g_live'] = (s['g_live'] - dt).clamp(min=0)
        s['g_on'] = s['g_on'] & ~ended
        back = (s['g_cd'] > 0) & (s['g_cd'] <= dt + 1e-06)
        s['g_cd'] = (s['g_cd'] - dt).clamp(min=0)
        s['g_on'] = s['g_on'] | back
        s['g_in'] = inside & ~back[:, None]
        s['g_core_in'] = core_in & ~back
        s['linger_t'] = (s['linger_t'] - dt).clamp(min=0)
        s['tele_t'] = (s['tele_t'] - dt).clamp(min=0)
        s['hide_t'] = (s['hide_t'] - dt).clamp(min=0)
        s['fric_t'] = (s['fric_t'] - dt).clamp(min=0)
        s['blast_t'] = (s['blast_t'] - dt).clamp(min=0)
        coast = (s['fric_t'] > 0) | (core_in & (conv | well & on)).any(-1)
        speed = (1 + haste) * torch.where(slowed, 1 - WELL_SLOW, 1.0)
        return (speed, man_off, core_off, coast)

    def gimmick_ko(self, pos, knocked, alive):
        s, mp = (self.s, self.s['map'])
        zone = (self.gim.kind[mp] == KOZONE) & s['g_on']
        d, _ = distance(pos[:, :, None], self.gim.prim[mp][:, None])
        return ((d < self.p['walk_r'][..., None]) & zone[:, None]).any(-1) & knocked & alive

    def edge_gap(self):
        s, mp, A = (self.s, self.s['map'], self.arena)
        r, pos = (self.p['walk_r'], s['pos'])
        d, _ = distance(pos[:, :, None], A.sol[mp][:, None])
        solid = torch.where(A.ko[mp][:, None], d, 10000.0).min(-1).values
        zone = (self.gim.kind[mp] == KOZONE) & s['g_on']
        dz, _ = distance(pos[:, :, None], self.gim.prim[mp][:, None])
        live = torch.where(zone[:, None], dz, 10000.0).min(-1).values
        return torch.minimum(self.wall_gap(), (torch.minimum(solid, live) - r).clamp(min=0))

    def _teleport(self, tele, prim, col, alive, inside, core_in):
        s = self.s
        live = tele & s['g_on']
        if not live.any():
            return
        send = lambda p, r, g: self._tele_send(p, r, g, col(P_AIM_X), prim[..., 1])
        go = inside & live[:, None] & (s['tele_t'] <= 0)[..., None] & alive[..., None]
        who = go.any(-1)
        self._tally('gim_self', who)
        if who.any():
            g = go.float().argmax(-1)
            s['pos'] = torch.where(who[..., None], send(s['pos'], self.p['walk_r'], g), s['pos'])
            s['tele_t'] = torch.where(who, TELE_AGAIN, s['tele_t'])
            s['hide_t'] = torch.where(who, TELE_HIDE + self.c.dt, s['hide_t'])
        into = s['cv'][:, 1:2] * torch.sign(prim[..., 1]) > 0
        goc = core_in & live & into
        if self.c.tele_hold:
            goc = goc & (s['c_hold'] <= 0)[:, None]
        self._tally('tele_core', goc.any(-1))
        self._tally('gim_core', goc.any(-1))
        if goc.any():
            g = goc.float().argmax(-1, keepdim=True)
            dest = send(s['core'][:, None], self.c.core_r, g).squeeze(1)
            if self.c.tele_hold:
                s['c_hold'] = torch.where(goc.any(-1), TELE_HIDE, s['c_hold'])
                s['c_dest'] = torch.where(goc.any(-1, keepdim=True), dest, s['c_dest'])
                s['frozen'] = torch.where(goc.any(-1), torch.maximum(s['frozen'], torch.full_like(s['frozen'], TELE_HIDE)), s['frozen'])
            else:
                s['core'] = torch.where(goc.any(-1, keepdim=True), dest, s['core'])

    @staticmethod
    def _tele_send(p, r, g, shift, wall):
        x = p[..., 0] + shift.gather(-1, g)
        sign = -torch.sign(wall.gather(-1, g))
        depth = (wall.gather(-1, g).abs() - p[..., 1].abs()).clamp(min=TELE_OUT + r)
        return torch.stack([x, sign * (wall.gather(-1, g).abs() - depth)], -1)

    def tele_core_swept(self, start, moved):
        s, c, mp = (self.s, self.c, self.s['map'])
        live = (self.gim.kind[mp] == TELEPORT) & s['g_on']
        if not live.any():
            return moved
        prim, par = (self.gim.prim[mp], self.gim.par[mp])
        lim = c.half_y - c.core_r
        side = torch.sign(prim[..., 1])
        y0, y1 = (start[:, 1:2] * side, moved[:, 1:2] * side)
        into = (s['cv'][:, 1:2] * side > 0) & (y1 > lim) & (y1 > y0)
        t = ((lim - y0) / (y1 - y0).clamp(min=1e-06)).clamp(0, 1)
        cross = start[:, None] + t[..., None] * (moved - start)[:, None]
        cross = torch.stack([cross[..., 0], side * torch.minimum(cross[..., 1] * side, torch.full_like(t, lim))], -1)
        dc, _ = distance(cross, prim)
        go = live & into & (dc < c.core_r)
        went = go.any(-1)
        self._tally('tele_core', went)
        self._tally('gim_core', went)
        if not went.any():
            return moved
        g = go.float().argmax(-1, keepdim=True)
        at = cross.gather(1, g[..., None].expand(-1, 1, 2)).squeeze(1)
        out = self._tele_send(at[:, None], c.core_r, g, par[..., P_AIM_X], prim[..., 1]).squeeze(1)
        if c.tele_hold:
            s['c_hold'] = torch.where(went, TELE_HIDE, s['c_hold'])
            s['c_dest'] = torch.where(went[:, None], out, s['c_dest'])
            s['frozen'] = torch.where(went, torch.maximum(s['frozen'], torch.full_like(s['frozen'], TELE_HIDE)), s['frozen'])
            return torch.where(went[:, None], at, moved)
        return torch.where(went[:, None], out, moved)

    def kov_gap(self, pos):
        s, mp = (self.s, self.s['map'])
        live = ~(self.gim.kov_off[mp] & s['g_on'][:, None]).any(-1)
        d, _ = distance(pos[:, :, None], self.gim.kov[mp][:, None])
        return torch.where(live[:, None], d, 10000.0).min(-1).values - self.p['walk_r']

    def kov_ko(self, pos, knocked, alive):
        return (self.kov_gap(pos) < 0) & knocked & alive

    def tele_safe(self, pos):
        s, mp = (self.s, self.s['map'])
        live = (self.gim.kind[mp] == TELEPORT) & s['g_on']
        prim = self.gim.prim[mp]
        along = (pos[..., :1] - prim[:, None, :, 0]).abs() < prim[:, None, :, 5]
        side = torch.sign(pos[..., 1:2]) == torch.sign(prim[:, None, :, 1])
        return (along & side & live[:, None]).any(-1)

    def drum_players(self, pos, knocked, alive):
        s, c, mp = (self.s, self.c, self.s['map'])
        drum = self.gim.kind[mp] == DRUM
        if not drum.any():
            return torch.zeros_like(knocked)
        d, nrm = distance(pos[:, :, None], self.gim.prim[mp][:, None])
        near, g = torch.where(drum[:, None], d, 1000000.0).min(-1)
        touch = (near < self.p['walk_r'] + 4) & knocked & alive & s['g_on'].gather(1, g)
        if touch.any():
            n_ = nrm.gather(2, g[..., None, None].expand(-1, -1, 1, 2)).squeeze(2)
            v = s['kv']
            way = v - 2 * (v * n_).sum(-1, keepdim=True) * n_ * ((v * n_).sum(-1, keepdim=True) < 0)
            way = way / way.norm(dim=-1, keepdim=True).clamp(min=0.001)
            far = torch.where(s['staggered'], DRUM_KB[1], DRUM_KB[0])
            speed = torch.where(s['staggered'], c.stag_speed, c.knock_speed)
            s['kv'] = torch.where(touch[..., None], way * speed[..., None], s['kv'])
            s['kt'] = torch.where(touch, far / speed, s['kt'])
            s['stun'] = torch.where(touch, torch.maximum(s['stun'], (far / speed * c.stun_share).clamp(min=c.min_stun)), s['stun'])
            rest = torch.zeros_like(s['g_on']).scatter(1, torch.where(touch, g, 0), touch) & drum
            self._rest_drums(rest)
        return touch

    def drum_core(self, core, bounced):
        s, c, mp = (self.s, self.c, self.s['map'])
        drum = (self.gim.kind[mp] == DRUM) & s['g_on']
        if not drum.any():
            return
        d, _ = distance(core[:, None], self.gim.prim[mp])
        hit = (d < c.core_r + 4) & drum & bounced[:, None]
        k = hit.any(-1, keepdim=True)
        self._tally('drum_core', k[:, 0])
        self._tally('gim_core', k[:, 0])
        v = s['cv'] * torch.where(k, self.gim.par[mp][..., P_CORE].gather(1, hit.float().argmax(-1, keepdim=True)), 1.0)
        s['cv'] = v * (c.core_cap / v.norm(dim=-1, keepdim=True).clamp(min=c.core_cap))
        self._rest_drums(hit)

    def blast_kos(self, ko):
        s = self.s
        by = s['blast_by']
        fresh = ko & (s['blast_t'] > 0) & (by >= 0)
        foe = self.tm[by.clamp(min=0)] != self.tm[None]
        one = torch.nn.functional.one_hot(by.clamp(min=0), self.P).float()
        self._tally('blast_ko', (one * (fresh & foe)[..., None]).sum(1))
        self._tally('blast_ko_own', (one * (fresh & ~foe)[..., None]).sum(1))

    def _tally(self, key, x):
        count = getattr(self, 'count', None)
        if count is not None and key in count:
            count[key] = count[key] + x.float()

    def _rest_drums(self, rest):
        s, col = (self.s, self.gim.par[self.s['map']][..., P_RECHARGE])
        start = rest & s['g_on']
        s['g_on'] = s['g_on'] & ~start
        s['g_cd'] = torch.where(start, col, s['g_cd'])

    def _jets(self, blast, prim, col, alive, hittable):
        s, c = (self.s, self.c)
        live = blast & (s['g_live'] > 0) & s['g_on']
        tick = int(round(float(s['time'].reshape(-1)[0]) / c.dt)) % max(1, round(BLAST_EVERY / c.dt)) == 0
        if not live.any() or not tick:
            return
        d, _ = distance(s['pos'][:, :, None], prim[:, None])
        team = col(P_TEAM).long()
        for g in live.any(0).nonzero().flatten().tolist():
            on = live[:, g]
            way = prim[:, g, 2:4]
            foe = self.tm[None] != team[:, g:g + 1]
            hit = on[:, None] & (d[..., g] < self.p['walk_r']) & foe & alive & hittable
            if hit.any():
                self.shove(hit, col(P_DMG)[:, g:g + 1].expand_as(hit), way[:, None] * col(P_MAN)[:, g, None, None])
            dc, _ = distance(s['core'], prim[:, g])
            s['g_ignore'][:, g] = s['g_ignore'][:, g] & (dc < c.core_r)
            core = on & (dc < c.core_r) & ~s['g_ignore'][:, g]
            ahead = ((s['core'] - prim[:, g, :2]) * way).sum(-1)
            at_end = ahead > prim[:, g, 4] - col(P_END)[:, g]
            aim = torch.stack([col(P_AIM_X)[:, g], col(P_AIM_Y)[:, g]], -1) - s['core']
            push = torch.where(at_end[:, None], aim / aim.norm(dim=-1, keepdim=True).clamp(min=0.001), way)
            sp = s['cv'].norm(dim=-1)
            along = (s['cv'] * push).sum(-1) / sp.clamp(min=0.001)
            base = col(P_CORE)[:, g]
            out = torch.where((sp < 5) | (along < 0.7071), base, torch.maximum(base, sp) + 0.025 * torch.minimum(base, sp))
            s['cv'] = torch.where(core[:, None], push * out[:, None], s['cv'])
            self._tally('gim_core', core)
            s['g_ignore'][:, g] = s['g_ignore'][:, g] | core & at_end

    def shove(self, hit, damage, kb):
        c, s = (self.c, self.s)
        was = s['staggered']
        s['stagger'] = (s['stagger'] - hit * damage * torch.where(was, c.stag_damage, 1.0)).clamp(min=0)
        s['staggered'] = was | hit & (s['stagger'] <= 0)
        resist = c.base_resist + c.zone_resist * self.in_arc()
        push = kb * torch.where(s['staggered'], c.stag_kb, 1 / (1 + resist / 100))[..., None]
        dist = push.norm(dim=-1)
        knocked = hit & (dist > 1)
        speed = torch.where(s['staggered'], c.stag_speed, c.knock_speed)
        s['kv'] = torch.where(knocked[..., None], push * (speed / dist.clamp(min=1.0))[..., None], s['kv'])
        s['kt'] = torch.where(knocked, dist / speed, s['kt'])
        stun = torch.maximum(s['stun'], (dist / speed * c.stun_share).clamp(min=c.min_stun))
        s['stun'] = torch.where(knocked, stun, s['stun'])
        s['regen_t'] = torch.where(hit, torch.maximum(s['regen_t'], torch.full_like(s['regen_t'], c.regen_wait)), s['regen_t'])

    def _explode(self, boom, centre, radius, alive, hittable):
        s, c = (self.s, self.c)
        for g in boom.any(0).nonzero().flatten().tolist():
            b, at, r = (boom[:, g], centre[:, g], radius[:, g])
            rel = s['pos'] - at[:, None]
            dist = rel.norm(dim=-1)
            hit = b[:, None] & (dist < r[:, None] + self.p['walk_r']) & alive & hittable
            by = s['g_by'][:, g]
            who = torch.nn.functional.one_hot(by.clamp(min=0), self.P) * (by >= 0)[:, None]
            mine = self.tm[None] == self.tm[by.clamp(min=0)][:, None]
            self._tally('blast_own', who * (hit & mine).sum(-1, keepdim=True))
            self._tally('blast_foe', who * (hit & ~mine).sum(-1, keepdim=True))
            s['blast_by'] = torch.where(hit & (by >= 0)[:, None], by[:, None], s['blast_by'])
            s['blast_t'] = torch.where(hit & (by >= 0)[:, None], BLAST_CREDIT, s['blast_t'])
            way = rel / dist.clamp(min=0.001)[..., None]
            self.shove(hit, torch.full_like(dist, EXPLODE['damage']), way * EXPLODE['man_kb'])
            relc = s['core'] - at
            dc = relc.norm(dim=-1)
            core = b & (dc < r + c.core_r)
            s['cv'] = torch.where(core[:, None], relc / dc.clamp(min=0.001)[:, None] * EXPLODE['core_kb'], s['cv'])
