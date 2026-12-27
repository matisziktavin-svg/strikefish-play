import torch
from .arenas import NAMES, distance
from .env import Env
from .gimmicks import KINDS, P_RECHARGE, P_TEAM
from .hazard import N_HZ, hazards, summary
from .kits import BIG, BOLT_SLOT as DREKAR_BOLT, PILLARS, ROCKET_SLOT, SLOTS, TURRET_SLOT as AIMI_TURRET, POP_SLOT as AIMI_POP
from .build import FORMER, LIVE, POOL
from .levels import XP, XP_PACE, level
from .sim import N_ABILITY
from .strikers import FROSTFIRE, STRIKERS, lineups, pool_ids
N_FAR, N_KIND, N_ROLE = (4, len(STRIKERS), 3)
ROLES = ('goalie', 'midfield', 'brawler')
OBJECTS = 8
THING_SORTS_OLD, THING_SORTS = (5, 20)
FOE_READ, CAST_SEEN = (4, 3.0)
HZ_EGO, HZ_OTHER, HZ_THINGS = (5, 4, 4)
HZ_THING = 1 + 2 + 2 + 2 + 1 + 1 + 1 + 2 + 1 + N_HZ
HZ = (HZ_EGO, HZ_OTHER, HZ_THINGS, HZ_THING)
HZ_FAR = 10.0
KAI_ID, LUNA_ID = (STRIKERS.index(next((s for s in STRIKERS if s.name == 'Kai'))), STRIKERS.index(next((s for s in STRIKERS if s.name == 'Luna'))))
RASMUS_ID = STRIKERS.index(next((s for s in STRIKERS if s.name == 'Rasmus')))
ERA_ID = STRIKERS.index(next((s for s in STRIKERS if s.name == 'Era')))
ASHER_ID = STRIKERS.index(next((s for s in STRIKERS if s.name == 'Asher')))
OCTAVIA_ID = STRIKERS.index(next((s for s in STRIKERS if s.name == 'Octavia')))
DREKAR_ID = STRIKERS.index(next((s for s in STRIKERS if s.name == 'Drekar')))
AIMI_ID = STRIKERS.index(next((s for s in STRIKERS if s.name == 'Aimi')))
MECH_STACKS = (('pf', 3.0), ('sos', 150.0), ('ifocus', 100.0), ('ramp', 5.0), ('orbs_n', 5.0), ('st_n', 200.0), ('shield', 1.0), ('chg1', 1.0), ('chg2', 1.0), ('ss_ammo', 1.0), ('calm_t', 6.5))
MECH_TIMERS = ('oia_t', 'fof_t', 'rr_t', 'ego_t', 'team_haste_t', 'burn_t', 'tp_t', 'drain_t', 'sip_t', 'soles_t', 'boots_t', 'kicks_t', 'adr_t', 'dance_t', 'rdance_t', 'hit1_t', 'cs_t', 'gc_t', 'ms_t')
MECH_STATS = len(MECH_STACKS) + len(MECH_TIMERS) + 1
WHOLE_STATS = 14
PASS_TIME, PASS_DIST, PASS_GAIN = (4.0, 400.0, 150.0)
WORSE = 300.0
SLOW_HOME = 700.0
SEND_HOME = 400.0
GIM_WINDOW = 3.0
PASS_RUN = 0.5
SHOT_TIME = 1.5
FORCED_R = 250.0
STYLES = (0.0, 0.25, 0.5, 0.75, 1.0)
POINTS, SETS = (3, 3)

def kind_at():
    return TeamEnv(1, 'cpu').kind_at

def terrain_sizes():
    e = TeamEnv(1, 'cpu')
    return dict(terrain=e.sizes['terrain'], tiles=e.sizes['tiles'])

class TeamEnv(Env):

    def __init__(self, n, device='cuda', seed=0, strikers=FROSTFIRE, pool=None, pool_share=0.0):
        self.pool_on = False
        self.flip = torch.ones(n, 2 * len(strikers), device=device)
        self.flip_odds, self.flip_who = (0.0, None)
        self.clock_game = None
        self.clock_cap = None
        self.hide_odds = 0.0
        self._hz = False
        super().__init__(n, device, seed, team=len(strikers), strikers=strikers)
        self.shown = torch.ones(n, 2 * len(strikers), len(POOL), dtype=torch.bool, device=device)
        self.gear_shown = torch.ones(n, 2 * len(strikers), dtype=torch.bool, device=device)
        s, T, P = (self.sim, self.team, 2 * self.team)
        s.xp_in_sim = False
        self.role = torch.arange(P, device=device) % T
        self.lineup_due = torch.zeros(n, dtype=torch.bool, device=device)
        z = lambda *k: torch.zeros(n, *k, device=device)
        self.last, self.prev = (z().long() - 1, z().long() - 1)
        self.last_t, self.prev_t = (z() + 99, z() + 99)
        self.then = z(P, 2)
        self.last_at, self.best = (z(2), z() - 9999)
        self.shot = z(2).bool()
        self.cg_by, self.cg_t, self.sg_t = (z().long() - 1, z() + 99, z(P) + 99)
        self.by_pass = z().bool()
        self.sent_own = z().bool()
        self.set_paid = z().bool()
        self.forced_track = False
        self.fs_by, self.fs_phi = (z().long() - 1, z())
        self.cast_t = z(P, 3) + 99
        self.flow = z()
        self.style = z(P) + 0.5
        self.style_odds = torch.ones(3, len(STYLES), device=device) / len(STYLES)
        self.mixed = False
        self.team_plan, self.plan_by_draft, self.plan_chooser = (0.0, False, None)
        self.plan = z(2) - 1
        self.plan_odds = torch.ones(len(STYLES), device=device) / len(STYLES)
        self.match = False
        self.points, self.sets = (z(2), z(2))
        self.sizes = dict(ego=self.ego().shape[-1], other=self.others().shape[-1], thing=self.things().shape[-1], whole=self.whole().shape[-1], stats=True, mech=True, terrain=self.terrain().shape[-1], tiles=self.terrain().shape[-2], kinds=N_KIND, roles=N_ROLE, foe=True)
        if pool_share > 0:
            self.use_pool(pool, pool_share)

    @property
    def hazard_obs(self):
        return self._hz

    @hazard_obs.setter
    def hazard_obs(self, on):
        self._hz = bool(on)
        if self._hz:
            self.sizes['hz'] = HZ
        else:
            self.sizes.pop('hz', None)

    def read_by(self, *nets):
        self.hazard_obs = any((net.reads_hazards() for net in nets))

    @property
    def kind(self):
        return self.sim.who

    def use_pool(self, pool=None, share=1.0, rows=None, teams=(True, True), seed=None):
        n, dev = (self.n, self.device)
        if rows is None:
            rows = torch.arange(n, device=dev) * 0.6180339887498949 % 1 < share
        rows = torch.as_tensor(rows, dtype=torch.bool, device=dev)
        self.pool = pool_ids(pool)
        self.lineups = lineups(pool if pool else self.pool).to(dev)
        self.pool_team = rows[:, None] & torch.as_tensor(teams, dtype=torch.bool, device=dev)
        self.pool_on = bool(self.pool_team.any())
        self.sim.lineups_vary = self.pool_on
        self.lineup_gen = torch.Generator(dev).manual_seed(7919 + (self.sim.gen.initial_seed() if seed is None else seed))
        self.lineup_due = torch.zeros(n, dtype=torch.bool, device=dev)
        self.draw_lineups(rows)

    def draw_lineups(self, rows):
        if not self.pool_on:
            return
        pick = torch.randint(len(self.lineups), (self.n, 2), device=self.device, generator=self.lineup_gen)
        new = self.lineups[pick].flatten(1)
        go = (self.pool_team & rows[:, None]).repeat_interleave(self.team, 1)
        if go.any():
            self.set_lineups(go.any(1), torch.where(go, new, self.kind))

    def set_lineups(self, rows, who):
        self.sim.recast(rows, who)

    def take_due(self, rows):
        if self.pool_on:
            due = rows & self.lineup_due
            self.lineup_due = self.lineup_due & ~rows
            self.draw_lineups(due)

    def ego(self):
        sim, s, c = (self.sim, self.sim.s, self.sim.c)
        one = lambda x: x[..., None].float()
        rough = lambda x: one(torch.round(x * 40) / 40)
        each = lambda x: x[:, None].expand(-1, sim.P)
        pos, core = (self.seen[:, :, 0], self.seen[:, :, -1])
        goal = torch.tensor([c.half_x, 0.0], device=self.device)
        h = self.hist
        past = torch.cat([sim.move_dirs[h[..., 0]], sim.aim_dirs[h[..., 1]], torch.nn.functional.one_hot(h[..., 2], N_ABILITY).float(), h[..., 3:].float() / 3], -1)
        bar = torch.stack([sim.shut(), (s['fall'] > 0).float()], -1)
        orb = torch.stack([s['orb'], s['orb'].flip(1)], 1).float()[:, sim.tm]
        p = sim.p
        stats = torch.stack([p['speed'] / 450, p['stagger'] / 1300, p['hit_r'] / 60], -1)
        held = sim.held & self.shown
        head = [pos / 1000, self.speed[:, :, 0] / 1000, core / 1000, self.speed[:, :, -1] / 1000, (core - pos) / 1000, (goal - core) / 1000, (-goal - core) / 1000, (-goal - pos) / 1000, one((core - pos).norm(dim=-1) / 1000), rough(s['stagger'] / p['stagger']), one(s['staggered']), rough(s['energy'] / c.energy_max), one(s['evade'] / c.evade_time), one(s['immune'] > 0), one(s['stun'] > 0), one((s['dead'] / c.respawn).clamp(max=1)), one(s['control'] / c.control_time), one(s['slow'] > 0), one(each((s['control'] > 0).any(1) | (s['frozen'] > 0))), sim.cd_seen() / sim.cooldown, one(s['sp_cd'] / p['sp_cooldown']), one(s['energy_cd'] / c.energy_cd), s['act'] * 2, one(s['ec'] * 4), one(s['sp']), one(s['lock'] * 4), bar[:, sim.tm].flatten(2), bar[:, 1 - sim.tm].flatten(2), orb, one(each(s['orb_t'] / 20)), one(self.clock_rows()), one(each(s['time'] >= c.overtime_at)), one(sim.in_arc()), stats, past.flatten(2)]
        self.kind_at = sum((x.shape[-1] for x in head))
        parts = head + [torch.nn.functional.one_hot(self.kind, N_KIND).float().expand(self.n, -1, -1), torch.nn.functional.one_hot(self.role, N_ROLE).float().expand(self.n, -1, -1), self.style[..., None], one(self.delay), torch.nn.functional.one_hot(s['map'], len(NAMES)).float()[:, None].expand(-1, sim.P, -1), *self.levels_seen(), one(self.plan[:, sim.tm] >= 0), held[..., :len(LIVE)].float() * sim.builds, torch.nn.functional.one_hot(sim.gear.clamp(min=0), 9).float() * ((sim.gear >= 0) & sim.builds & self.gear_shown)[..., None], held[..., len(LIVE):len(LIVE) + len(FORMER)].float() * sim.builds, *self.gear_seen(), held[..., len(LIVE) + len(FORMER):].float() * sim.builds]
        return torch.cat(parts, -1)

    def gear_seen(self):
        sim, s = (self.sim, self.sim.s)
        on = float(sim.builds)
        back = (torch.stack([s['recall_x'], s['recall_y']], -1) - s['pos']) * sim.side / 1000 * (s['recall_t'] > 0)[..., None]
        return [(s['recall_t'] / 3.25)[..., None] * on, back * on, s['ss_ammo'][..., None] * on, (s['ss_t'] / 11)[..., None] * on]

    def others(self):
        sim, s, c, v = (self.sim, self.sim.s, self.sim.c, self.sim.view[:, 1:])
        one = lambda x: x[:, v][..., None].float()
        rough = lambda x: one(torch.round(x * 40) / 40)
        pos, core, me = (self.seen[:, :, 1:-1], self.seen[:, :, -1:], self.seen[:, :, :1])
        rel = pos - me
        mate = (sim.tm[v] == sim.tm[:, None]).float().expand(self.n, -1, -1)[..., None]
        kind = torch.nn.functional.one_hot(self.kind[:, v], N_KIND).float()
        role = torch.nn.functional.one_hot(self.role[v], N_ROLE).float().expand(self.n, -1, -1, -1) * mate
        goalie = (self.role[v] == 0).float()[None, ..., None].expand(self.n, -1, -1, -1) * (1 - mate)
        cast = (1 - self.cast_t[:, v] / CAST_SEEN).clamp(min=0)
        return torch.cat([rel / 1000, pos / 1000, self.speed[:, :, 1:-1] / 1000, (core - pos) / 1000, rel.norm(dim=-1, keepdim=True) / 1000, (core - pos).norm(dim=-1, keepdim=True) / 1000, rough(s['stagger'] / sim.p['stagger']), one(s['staggered']), rough(s['energy'] / c.energy_max), one(s['evade'] > 0), one(s['immune'] > 0), one(s['stun'] > 0), one((s['dead'] / c.respawn).clamp(max=1)), one(s['control'] > 0), one(sim.in_arc()), mate, kind, role, goalie, cast], -1)

    def things(self):
        sim, s, P = (self.sim, self.sim.s, self.sim.P)
        at = torch.cat([s['fly'], s['pil']], 2).flatten(1, 2)
        go = torch.cat([s['flyd'] * s['flyv'][..., None], torch.zeros_like(s['pil'])], 2).flatten(1, 2)
        left = torch.cat([s['flyt'], s['pilt']], 2).flatten(1)
        slot = torch.arange(SLOTS + PILLARS, device=self.device).repeat(P)
        owner = torch.arange(P, device=self.device).repeat_interleave(SLOTS + PILLARS)
        dubu = self.kind[:, owner] == 1
        sort = torch.where(slot >= SLOTS, 0, torch.where(dubu, torch.where(slot == 0, 1, 2), torch.where(slot < 7, 3, 4)))
        kai, luna = (self.kind[:, owner] == KAI_ID, self.kind[:, owner] == LUNA_ID)
        sort = torch.where((slot < SLOTS) & kai, torch.where(slot == BIG, 6, 5), sort)
        sort = torch.where((slot < SLOTS) & luna, torch.where(slot == ROCKET_SLOT, 8, 7), sort)
        sort = torch.where((slot < SLOTS) & (self.kind[:, owner] == RASMUS_ID), 9, sort)
        sort = torch.where((slot < SLOTS) & (self.kind[:, owner] == ERA_ID), 10, sort)
        asher = (slot < SLOTS) & (self.kind[:, owner] == ASHER_ID)
        if 'a_bar' in s:
            sort = torch.where(asher & (slot == 0), torch.where(s['a_bar'][:, owner], 12, 11), sort)
            sort = torch.where(asher & (slot == 1), 13, sort)
        sort = torch.where((slot < SLOTS) & (self.kind[:, owner] == OCTAVIA_ID), 14, sort)
        drekar = (slot < SLOTS) & (self.kind[:, owner] == DREKAR_ID)
        sort = torch.where(drekar, torch.where(slot == DREKAR_BOLT, 16, 15), sort)
        aimi = (slot < SLOTS) & (self.kind[:, owner] == AIMI_ID)
        sort = torch.where(aimi, torch.where(slot == AIMI_POP, 17, torch.where(slot == AIMI_TURRET, 18, 19)), sort)
        fy = torch.stack([torch.ones_like(self.flip), self.flip], -1)
        me = self.seen[:, :, 0] * fy * sim.side
        gap = torch.where(left[:, None] > 0.0001, (at[:, None] - me[:, :, None]).norm(dim=-1), 1000000.0)
        d, i = gap.topk(OBJECTS, -1, largest=False)
        there = (d < 100000.0).float()[..., None]
        take = lambda x: x[:, None].expand(-1, P, -1, -1).gather(2, i[..., None].expand(-1, -1, -1, 2)) * sim.side[:, None] * fy[:, :, None]
        pos, mine = (take(at), (sim.tm[owner][i] == sim.tm[:, None]).float()[..., None])
        me = self.seen[:, :, :1]
        return torch.cat([there, (pos - me) / 1000, pos / 1000, take(go) / 1000, (self.seen[:, :, -1:] - pos) / 1000, mine, left[:, None].expand(-1, P, -1).gather(2, i)[..., None], torch.nn.functional.one_hot(sort.gather(1, i.flatten(1)).view_as(i), THING_SORTS).float()], -1) * there

    def terrain(self):
        sim, s, P = (self.sim, self.sim.s, self.sim.P)
        A, gim, mp = (sim.arena, sim.gim, s['map'])
        box = torch.cat([A.piece_box[mp], A.solid_box[mp], gim.prim[mp]], 1)
        nb, ns, ng = (A.pieces, A.solid_box.shape[1], gim.G)
        there = box[..., 0] < 5000
        cat = torch.cat([torch.zeros(nb), torch.ones(ns), torch.full((ng,), 2.0)]).long().to(self.device)
        me_tm = sim.tm[None, :, None]
        own = torch.cat([A.team[mp], torch.full((self.n, ns), -1, device=self.device), gim.par[mp][..., P_TEAM].long()], 1)
        mine = (own[:, None] == me_tm) & (own >= 0)[:, None]
        state = torch.cat([s['piece'].float(), torch.zeros(self.n, ns, device=self.device), s['g_on'].float()], 1)
        timer = torch.cat([s['pfall'].clamp(max=1), torch.zeros(self.n, ns, device=self.device), (s['g_cd'] / gim.par[mp][..., P_RECHARGE].clamp(min=0.001)).clamp(max=1)], 1)
        busy = torch.cat([torch.zeros(self.n, nb + ns, device=self.device), ((s['g_wait'] > 0) | (s['g_live'] > 0)).float()], 1)
        kind = torch.cat([torch.zeros(self.n, nb + ns, dtype=torch.long, device=self.device), gim.kind[mp]], 1)
        ko = torch.cat([torch.zeros(self.n, nb, device=self.device), A.solid_ko[mp].float(), torch.zeros(self.n, ng, device=self.device)], 1)
        fy = torch.stack([torch.ones_like(self.flip), self.flip], -1)
        turn = sim.side[None, :, None] * fy[:, :, None]
        at = box[:, None, :, :2] * turn
        axis = box[:, None, :, 2:4] * turn
        me_world = self.seen[:, :, 0] * fy * sim.side
        gap, _ = distance(me_world[:, :, None], box[:, None])
        one = lambda x: x[:, None].expand(-1, P, -1)[..., None].float()
        rows = torch.cat([one(there), (at - self.seen[:, :, :1]) / 1000, at / 1000, axis, one(box[..., 4] / 1000), one(box[..., 5] / 1000), one(box[..., 6] / 1000), (gap / 1000).clamp(max=3)[..., None], torch.nn.functional.one_hot(cat, 3).float().expand(self.n, P, -1, -1), mine[..., None].float(), one(state), one(timer), one(busy), one(ko), torch.nn.functional.one_hot(kind, KINDS)[:, None].expand(-1, P, -1, -1).float()], -1)
        return rows * one(there)

    def clock_rows(self):
        each = lambda x: x[:, None].expand(-1, self.sim.P)
        if self.clock_game is None:
            return each(self.clock_seen())
        c = self.sim.c
        t = self.sim.s['time'] if self.clock_cap is None else self.sim.s['time'].clamp(max=self.clock_cap)
        return torch.where(self.clock_game, each(t.clamp(max=c.overtime_at) / c.overtime_at), each((t / c.max_time).clamp(max=1)))

    def clock_seen(self):
        s, c = (self.sim.s, self.sim.c)
        t = s['time'] if self.clock_cap is None else s['time'].clamp(max=self.clock_cap)
        if c.time_obs_game:
            return t.clamp(max=c.overtime_at) / c.overtime_at
        return (t / c.max_time).clamp(max=1)

    def obs(self):
        parts = [self.ego(), self.others().flatten(2), self.things().flatten(2), self.terrain().flatten(2)]
        if self._hz:
            parts.append(self.danger())
        return torch.cat(parts, -1)

    def _view(self, v):
        fy = torch.stack([torch.ones_like(self.flip), self.flip], -1)
        turn = self.sim.side * fy
        return v * turn.view(*turn.shape[:2], *[1] * (v.dim() - 3), 2)

    def danger(self):
        sim, s, n, P = (self.sim, self.sim.s, self.n, self.sim.P)
        h = hazards(sim)
        sm = summary(h, dense=getattr(self, 'hz_dense', False), most=n * P // 8)
        ego = torch.cat([sm['inside_any'][..., None].float(), (sm['t_hit'].clamp(max=2.0) / 2)[..., None], (sm['exit'] / 1000).clamp(max=1.0)[..., None], self._view(sm['exit_dir'])], -1)
        act, on_t = (s['act'], sim.active_t)
        wind = act > on_t + 0.0001
        left = torch.where(wind, act - on_t, 9.0)
        sp = s['sp'] > 0.0001
        flags = torch.cat([wind[..., 1:], sp[..., None]], -1).float()
        soon = torch.minimum(left[..., 1:].amin(-1), torch.where(sp, s['sp'], 9.0))
        soon = torch.where(flags.any(-1) > 0, soon.clamp(max=1.0), 0.0)
        per = torch.cat([flags, soon[..., None]], -1)
        other = per[:, sim.view[:, 1:]].flatten(2)
        O, H = h['inside'].shape[2:]
        key = torch.where(h['inside'], h['t_hit'], HZ_FAR + h['gap'].clamp(max=10000.0) / 100)
        key = torch.where(h['valid'], key, 1000000000.0).flatten(2)
        k = min(HZ_THINGS, key.shape[-1])
        best, i = key.topk(k, -1, largest=False)
        there = (best < 100000000.0).float()[..., None]
        pick = lambda x: x.flatten(2).gather(2, i)
        pick2 = lambda x: x.flatten(2, 3).gather(2, i[..., None].expand(-1, -1, -1, 2))
        own = lambda x: x[:, None].expand(-1, P, *x.shape[1:])
        centre = self._view(pick2(own(h['centre'])))
        me = self.seen[:, :, :1]
        kind = h['kind'].repeat(O)[i]
        rows = torch.cat([there, (centre - me) / 1000, self._view(pick2(own(h['axis']))), (pick(own(h['half_len'])) / 1000)[..., None], (pick(own(h['half_w'])) / 1000)[..., None], pick(h['inside']).float()[..., None], (pick(h['t_hit']).clamp(max=2.0) / 2)[..., None], (pick(h['exit']) / 1000).clamp(max=1.0)[..., None], self._view(pick2(h['exit_dir'])), (pick(h['gap']) / 1000).clamp(max=3.0)[..., None], torch.nn.functional.one_hot(kind, N_HZ).float()], -1) * there
        if k < HZ_THINGS:
            rows = torch.cat([rows, rows.new_zeros(n, P, HZ_THINGS - k, HZ_THING)], 2)
        return torch.cat([ego, other, rows.flatten(2)], -1)

    def play_style(self, per_role):
        self.mixed, self.style = (False, torch.as_tensor(per_role, dtype=torch.float32, device=self.device)[self.role].expand(self.n, -1).clone())

    def whole(self):
        sim, s, c, v = (self.sim, self.sim.s, self.sim.c, self.sim.view)
        one = lambda x: x[..., None].float()
        per = torch.cat([one(s['stagger'] / sim.p['stagger']), one(s['staggered']), one(s['energy'] / c.energy_max), s['cd'] / sim.cooldown, one(s['sp_cd'] / sim.p['sp_cooldown']), one(s['stun']), one(s['dead'] / c.respawn), one(s['control']), one(s['evade'])], -1)[:, v].flatten(2)
        where = torch.cat([s['pos'][:, v], s['kv'][:, v], s['core'][:, None, None].expand(-1, sim.P, 1, -1), s['cv'][:, None, None].expand(-1, sim.P, 1, -1)], 2)
        flags = torch.cat([one(self.last_t.clamp(max=5) / 5), self.shot.float()], -1)[:, None].expand(-1, sim.P, -1)
        mine = (torch.where(self.last >= 0, sim.tm[self.last.clamp(min=0)], 2)[:, None] == sim.tm).float()[..., None]
        fy = torch.stack([torch.ones_like(self.flip), self.flip], -1)[:, :, None]
        return torch.cat([per, (where * sim.side[:, None] * fy / 1000).flatten(2), flags, mine, self.true_stats(), self.mech_state()], -1)

    def true_stats(self):
        p, v = (self.sim.p, self.sim.view)
        x = torch.cat([torch.stack([p['power'] / 100, p['speed'] / 450, p['stagger'] / 1300, p['hit_r'] / 60, p['sp_cooldown'] / 30], -1), p['cooldown'] / 10, p['core_kb'] / 1500, p['player_kb'] / 250], -1)
        return x[:, v].flatten(2)

    def mech_state(self):
        s, v = (self.sim.s, self.sim.view)
        if not getattr(self, 'mech', False):
            return torch.zeros(self.n, self.sim.P, len(v[0]) * MECH_STATS, device=self.device)
        stacks = [(s[k] / cap).clamp(0, 1) for k, cap in MECH_STACKS]
        timers = [(s[k] > 0).float() for k in MECH_TIMERS]
        marks = (s['otp_t'] > 0).any(-1).float()
        x = torch.stack(stacks + timers + [marks], -1)
        return x[:, v].flatten(2)

    def heading_in(self, horizon=SHOT_TIME, bank=False, gates=True):
        c, s = (self.sim.c, self.sim.s)
        out = []
        for team, side in ((0, -1.0), (1, 1.0)):
            v = s['cv'][:, 0] * side
            gap = c.half_x - s['core'][:, 0] * side
            reach = 1 - c.drag * gap / v.clamp(min=1.0)
            time = -torch.log(reach.clamp(min=0.001)) / c.drag
            y = s['core'][:, 1] + s['cv'][:, 1] * gap / v.clamp(min=1.0)
            if bank:
                W = c.half_y - c.core_r
                y = torch.remainder(y + W, 4 * W)
                y = torch.where(y > 2 * W, 4 * W - y, y) - W
            wide = self.sim.gate_half()[:, team].clamp(max=c.goal_half) if gates else c.goal_half
            out.append((v > 50) & (reach > 0) & (time < horizon) & (y.abs() < wide))
        return torch.stack(out, 1)

    def levels_seen(self):
        sim = self.sim
        lv = level(sim.s['xp']) / 10 * sim.levels
        team = lv.view(self.n, 2, self.team).mean(-1)
        mine = team[:, sim.tm]
        return [lv[..., None], mine[..., None], team.flip(1)[:, sim.tm][..., None]]

    def _own(self, seen):
        return seen * torch.stack([torch.ones_like(self.flip), self.flip], -1)[:, :, None]

    def _world(self, action):
        if not (self.flip < 0).any():
            return action
        sim, up = (self.sim, self.flip < 0)
        A, M = (sim.aim_dirs.shape[0], sim.move_dirs.shape[0] - 1)
        move = torch.where(action[..., 0] > 0, 1 + (M - (action[..., 0] - 1)) % M, 0)
        aim = (A - action[..., 1]) % A
        out = action.clone()
        out[..., 0], out[..., 1] = (torch.where(up, move, action[..., 0]), torch.where(up, aim, action[..., 1]))
        return out

    def play_matches(self, on=True, builds=False):
        self.match = on
        self.sim.levels = on
        self.sim.draw_levels = not on
        self.sim.builds, self.sim.draw_builds = (builds and on, not on)
        self.sim.in_match[:] = on
        self.sim.new_match[:] = True
        if on:
            self.sim.only('kickoff')
            self.sim.s['xp'][:] = 0
            self.points.zero_()
            self.sets.zero_()

    def mix_matches(self, rows):
        assert self.sim.levels and self.sim.builds
        self.match = bool(rows.any())
        self.sim.in_match = rows.clone()
        self.sim.new_match[:] = True
        self.sim.s['xp'] = torch.where(rows[:, None], 0.0, self.sim.s['xp'])
        self.points.zero_()
        self.sets.zero_()

    def _score(self, goal, info):
        scored = torch.stack([goal > 0, goal < 0], 1).float() * self.sim.in_match[:, None]
        self.points = self.points + scored
        set_end = (self.points >= POINTS).any(1)
        winner = self.points.argmax(1)
        self.sets = self.sets + torch.nn.functional.one_hot(winner, 2) * set_end[:, None]
        self.points = torch.where(set_end[:, None], 0.0, self.points)
        if self.sim.builds and set_end.any():
            self.sim.rules_set_start(set_end.nonzero().flatten())
        st = self.sim.s
        st['energy'] = torch.where(set_end[:, None], self.sim.c.energy_start, st['energy'])
        st['cd'], st['sp_cd'] = (torch.where(set_end[:, None, None], 0.0, st['cd']), torch.where(set_end[:, None], 0.0, st['sp_cd']))
        match_end = (self.sets >= SETS).any(1)
        info['set_end'], info['set_winner'] = (set_end, torch.where(set_end, winner, -1))
        info['match_end'], info['match_winner'] = (match_end, torch.where(match_end, self.sets.argmax(1), -1))
        self.sets = torch.where(match_end[:, None], 0.0, self.sets)
        self.sim.new_match = self.sim.new_match | match_end
        if self.pool_on:
            self.lineup_due = self.lineup_due | match_end & self.pool_team.any(1)
        self.sim.s['xp'] = torch.where(match_end[:, None], 0.0, self.sim.s['xp'])

    def draw_plans(self, rows):
        if self.plan_by_draft:
            rows = rows & ~self.sim.in_match
        g = self.sim.gen
        on = torch.rand(self.n, 2, device=self.device, generator=g) < self.team_plan
        pick = torch.tensor(STYLES, device=self.device)[torch.multinomial(self.plan_odds.expand(self.n * 2, -1), 1, generator=g).view(self.n, 2)]
        self.plan = torch.where(rows[:, None], torch.where(on, pick, -1.0), self.plan)

    def apply_plans(self, rows):
        plan = self.plan[:, self.sim.tm]
        self.style = torch.where(rows[:, None] & (plan >= 0), plan, self.style)

    def reset(self, done):
        starting = self.sim.new_match.clone() if hasattr(self, 'sim') else None
        if self.flip_odds > 0:
            new = torch.where(torch.rand_like(self.flip) < self.flip_odds, -1.0, 1.0)
            if self.flip_who is not None:
                new = torch.where(self.flip_who, new, 1.0)
            self.flip = torch.where(done[:, None], new, self.flip)
        if self.pool_on:
            self.take_due(done & self.sim.in_match)
            self.draw_lineups(done & ~self.sim.in_match)
        super().reset(done)
        if self.hide_odds > 0 and hasattr(self, 'shown'):
            g = self.sim.gen
            keep = torch.rand(self.shown.shape, device=self.device, generator=g) >= self.hide_odds
            self.shown = torch.where(done[:, None, None], keep, self.shown)
            keep = torch.rand(self.gear_shown.shape, device=self.device, generator=g) >= self.hide_odds
            self.gear_shown = torch.where(done[:, None], keep, self.gear_shown)
        if not hasattr(self, 'last'):
            return
        if self.mixed:
            odds = self.style_odds[self.role].repeat(self.n, 1)
            new = torch.tensor(STYLES, device=self.device)[torch.multinomial(odds, 1).view(self.n, -1)]
            self.style = torch.where(done[:, None], new, self.style)
        if self.team_plan > 0:
            self.draw_plans(done & ~(self.sim.in_match & ~starting))
            if self.plan_by_draft and self.plan_chooser is not None:
                self.plan_chooser(done & self.sim.in_match & starting)
        self.apply_plans(done)
        self.last, self.prev = (torch.where(done, -1, self.last), torch.where(done, -1, self.prev))
        self.last_t, self.prev_t = (torch.where(done, 99.0, self.last_t), torch.where(done, 99.0, self.prev_t))
        self.best = torch.where(done, -9999.0, self.best)
        self.flow = torch.where(done, self.sim.s['core'][:, 0], self.flow)
        self.shot, self.by_pass = (self.shot & ~done[:, None], self.by_pass & ~done)
        self.sent_own, self.set_paid = (self.sent_own & ~done, self.set_paid & ~done)
        self.fs_by = torch.where(done, -1, self.fs_by)
        self.cg_by, self.cg_t = (torch.where(done, -1, self.cg_by), torch.where(done, 99.0, self.cg_t))
        self.sg_t = torch.where(done[:, None], 99.0, self.sg_t)
        self.cast_t = torch.where(done[:, None, None], 99.0, self.cast_t)
