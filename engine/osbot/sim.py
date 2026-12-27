import math
import torch
from .arenas import AHTEN, NAMES, Arenas, distance
from .config import GameConfig
from .real_engine import kb_map, real, real_wanted, soft_speed
from .gimmicks import DRUM, GATE, P_EXPLODE_R, TELEPORT, WELL, Gimmicks
from .build import Build
from .rules import Rules
from .levels import BONUS, XP, Levels
from .kits import BD_MIN_STUN, BD_STUN, DREKAR_CHARGES_REFILL_ON_RESET, ID_AIMI, ID_ASHER, ID_DREKAR, ID_DUBU, ID_ESTELLE, ID_ERA, ID_JULIETTE, ID_KAI, ID_LUNA, ID_OCTAVIA, ID_RASMUS, ID_X, ROCKET_MAX, ROCKET_MIN, SLAM_FREEZE, SLAM_STUN, CANNON_STUN_SHARE, SWIPE_MIN, WARP_MAX, WARP_MIN, CORE_SLOW_REDUCTION, ERA_ORB_SURVIVES_GOAL, XSTRIKE_MIN_STUN, YANK, Kits
from .strikers import STRIKERS, table
N_MOVE, N_AIM, N_ABILITY = (9, 32, 6)
OBS_DIM = 58
KO_ASSIST_WINDOW = 5.0
MOVE_MAIN = ('Luna', 'Estelle', 'Juliette', 'Dubu')
LOW_MAIN = ('Luna', 'Juliette')
KO_SETUP_WINDOW = 2.0
STARTS = ['kickoff', 'scramble', 'barrier', 'open_goal', 'knockout', 'defend', 'energy', 'standoff', 'siege', 'overload', 'gimmick']
GIMMICK_MAPS = ('Atlas Lab', 'Taiko Temple', 'Night Market', 'Gaia Arena')
ORBS = [[-1200.0, 0.0], [-550.0, 700.0], [-550.0, -700.0], [550.0, 700.0], [550.0, -700.0], [1200.0, 0.0]]
GAME_OVERRIDES = {}

def parse_game(items):
    import dataclasses
    from .real_engine import SIM_PRESETS
    fields = {f.name: f for f in dataclasses.fields(GameConfig)}
    out = {}
    for it in items or []:
        name, eq, val = str(it).partition('=')
        name = name.strip().replace('-', '_')
        if name == 'sim':
            if val.strip() not in SIM_PRESETS:
                raise ValueError(f'--game sim={val!r}: presets are {sorted(SIM_PRESETS)}')
            out.update(SIM_PRESETS[val.strip()])
            continue
        if not eq or name not in fields:
            raise ValueError(f'--game {it!r}: not a GameConfig field (name=value)')
        cur = getattr(GameConfig(), name)
        if isinstance(cur, bool):
            low = val.strip().lower()
            if low not in ('1', '0', 'true', 'false', 'on', 'off', 'yes', 'no'):
                raise ValueError(f'--game {name}: {val!r} is not a bool')
            out[name] = low in ('1', 'true', 'on', 'yes')
        elif isinstance(cur, int):
            out[name] = int(val)
        elif isinstance(cur, float):
            out[name] = float(val)
        elif isinstance(cur, str):
            out[name] = val
        else:
            raise ValueError(f'--game {name}: a {type(cur).__name__} field cannot be set from the command line')
    return out

def use_game_flag(items_or_dict):
    d = dict(items_or_dict) if isinstance(items_or_dict, dict) else parse_game(items_or_dict)
    parse_game([f'{k}={v}' for k, v in d.items()])
    GAME_OVERRIDES.clear()
    GAME_OVERRIDES.update(d)
    return dict(GAME_OVERRIDES)
THORN_FAN_FILES = [False]

def use_thorn_flag(on):
    THORN_FAN_FILES[0] = bool(on)

def off_solids(p, sol):
    d, _ = distance(p[:, :, None], sol)
    return d.min(-1).values > 80.0

class Sim(Kits, Gimmicks, Levels, Build, Rules):

    def __init__(self, n, device='cuda', cfg=GameConfig(), seed=0, team=1, strikers=None):
        if real_wanted():
            cfg = real(cfg)
        if GAME_OVERRIDES:
            import dataclasses
            cfg = dataclasses.replace(cfg, **GAME_OVERRIDES)
        self.n, self.device, self.c, self.T, self.P = (n, device, cfg, team, 2 * team)
        T, P = (self.T, self.P)
        self.tm = torch.arange(P, device=device) // T
        self.foes = torch.arange(T, device=device)[None] + T * (1 - self.tm)[:, None]
        mates = [[q for q in range(p // T * T, p // T * T + T) if q != p] for p in range(P)]
        self.view = torch.tensor([[p] + mates[p] + self.foes[p].tolist() for p in range(P)], device=device)
        self.start_odds = torch.tensor([0.5, 0.5] + [0.0] * (len(STARTS) - 2), device=device)
        self.low_others = 0.4
        self.move_escape = 0.5
        self.still_reach = 0.0
        self.still_touch_min = 0.0
        self.thorn_fan_files = THORN_FAN_FILES[0]
        self.jugg_wall_stop = False
        self.finish_kinds = None
        self.burst_shot_far = 280.0
        self.burst_kinds = None
        self._dz = self._dhit = self._dsave = None
        self._ev_was = self._ev_mine = None
        self.swap_sides = True
        self.keep_side = torch.zeros(n, dtype=torch.bool, device=device)
        self.gen = torch.Generator(device).manual_seed(seed)
        t = lambda x: torch.tensor(x, device=device, dtype=torch.float32)
        ang = torch.arange(8, device=device) * (math.pi / 4)
        self.move_dirs = torch.cat([torch.zeros(1, 2, device=device), torch.stack([ang.cos(), ang.sin()], -1)])
        ang = torch.arange(N_AIM, device=device) * (2 * math.pi / N_AIM)
        self.aim_dirs = torch.stack([ang.cos(), ang.sin()], -1)
        self.side = t([[1.0, 1.0], [-1.0, -1.0]])[self.tm]
        self.arena = Arenas(device)
        self.map_pool = torch.tensor([AHTEN], device=device)
        self.gimmick_weights = None
        self.drill_gate_player = 0.0
        self.light = torch.tensor(cfg.light, device=device)
        self.tables = table(device)
        self.tables['lvl_bonus'] = torch.tensor([BONUS[x.name] for x in STRIKERS], device=device)
        self.levels, self.draw_levels = (False, True)
        self.pvp_timer = False
        self.pf_light = False
        self.xp_in_sim = True
        self.builds, self.draw_builds, self.build_size = (False, True, (1, 3))
        self.in_match = torch.zeros(n, dtype=torch.bool, device=device)
        self.new_match = torch.ones(n, dtype=torch.bool, device=device)
        strikers = strikers or (ID_JULIETTE,) * T
        self.kits = any((k != ID_JULIETTE for k in strikers))
        self.play_as(torch.tensor(strikers * 2, device=device).expand(n, P))
        self.regen_wait = torch.where(self.light, cfg.regen_wait_light, cfg.regen_wait)
        self.sp_jab, self.sp_jab_core = (x[0] + x[1] * cfg.power for x in (cfg.sp_jab, cfg.sp_jab_core))
        self.jab_at = torch.arange(cfg.sp_jabs, device=device) * cfg.sp_gap
        z = lambda *s: torch.zeros(n, *s, device=device)
        self.s = dict(pos=z(P, 2), kv=z(P, 2), stagger=z(P), staggered=z(P).bool(), regen_t=z(P), energy=z(P), energy_cd=z(P), evade=z(P), immune=z(P), stun=z(P), slow=z(P), dead=z(P), cd=z(P, 3), act=z(P, 3), adir=z(P, 3, 2), hit_core=z(P, 3).bool(), hit_opp=z(P, 3, T).bool(), kt=z(P), kt0=z(P), kt_last=z(P), ec=z(P), barrier=z(2).bool(), fall=z(2), gate=z(2) - 1, map=z().long(), piece=z(self.arena.pieces).bool(), pfall=z(self.arena.pieces), bcon=z().long(), sp=z(P), sp_cd=z(P), sp_hit=z(P).bool(), sp_core=z(P).bool(), sdir=z(P, 2), orb=z(6).bool(), orb_t=z(), practice=z().bool(), xp=z(P), core=z(2), cv=z(2), red=z(), control=z(P), time=z(), idle=z(), t0=z(), still=z(), nudged=z().bool(), bt=z(P), orb_ago=z(P) + 99, tcw=z().long(), tcp=z().long(), tct=z() + 99, tcpt=z() + 99, pvp=z(P) + 4, hitby=z(P).long(), dodged=z(P).bool(), dodge_best=z(P), frozen=z(), c_by=z().long(), w_save=z().bool(), w_stop=z().bool(), w_block=z().bool(), w_turn=z().bool(), ka=z(P, T) + 99)
        self.mover, self.moved = (z().long() - 1, z(P).bool())
        if self.kits:
            self.s.update(self.kit_state())
        self.s.update(self.gimmick_state(n))
        self.build_state()
        self.rules_state()
        self.reset(torch.ones(n, dtype=torch.bool, device=device))

    def rand(self, *shape):
        return torch.rand(self.n, *shape, device=self.device, generator=self.gen) * 2 - 1

    def only(self, start):
        self.start_odds = torch.tensor([float(s == start) for s in STARTS], device=self.device)
        self.swap_sides = False

    def play_as(self, who):
        self.who = who
        self.p = {k: v[who] for k, v in self.tables.items()}
        self.base_stagger, self.lvl_bonus = (self.p['stagger'].clone(), self.p['lvl_bonus'])
        self.is_dubu, self.is_estelle, self.is_juliette, self.is_kai = (who == ID_DUBU, who == ID_ESTELLE, who == ID_JULIETTE, who == ID_KAI)
        self.is_x, self.is_luna, self.is_rasmus = (who == ID_X, who == ID_LUNA, who == ID_RASMUS)
        self.is_era, self.is_asher, self.is_octavia, self.is_drekar = (who == ID_ERA, who == ID_ASHER, who == ID_OCTAVIA, who == ID_DREKAR)
        self.is_aimi = who == ID_AIMI
        p = self.p
        self.has_kai, self.has_x, self.has_luna = (bool(self.is_kai.any()), bool(self.is_x.any()), bool(self.is_luna.any()))
        self.has_rasmus = bool(self.is_rasmus.any())
        self.has_era, self._era_dirty = (bool(self.is_era.any()), False)
        self.has_asher = bool(self.is_asher.any())
        self._a_on = torch.zeros_like(self.is_asher)
        self.has_octavia, self._o_hits = (bool(self.is_octavia.any()), None)
        self.has_drekar = bool(self.is_drekar.any())
        self.has_aimi = bool(self.is_aimi.any())
        self.open_on = bool(p['open'].any())
        self.box_on = bool(p['box'].any())
        self.walk_on, self.free_on = (bool(p['walk'].any()), bool(p['free'].any()))
        own = bool(p['own_light'].any())
        self.light_p = torch.where(p['own_light'][..., None], p['light'], self.light) if own else self.light
        self.light_fly = own and bool(self.light_p[..., 1:].any())
        self.e_gain = torch.where(self.light_p, self.c.energy_light, self.c.energy_hit)
        self.core_kb, self.player_kb, self.damage = (p['core_kb'], p['player_kb'], p['damage'])
        self.cooldown, self.windup, self.active_t, self.reach, self.radius = (p['cooldown'], p['windup'], p['active'], p['reach'], p['radius'])

    def recast(self, rows, who):
        assert self.kits, 'a simulator made for Juliette alone has no kit state for other strikers'
        old = self.p
        self.play_as(torch.where(rows[:, None], who.to(self.device), self.who))
        keep = ~rows
        for k, v in old.items():
            if k in self.p and torch.is_tensor(v) and (v.shape[:2] == self.p[k].shape[:2]):
                self.p[k] = torch.where(keep.view(-1, *[1] * (v.dim() - 1)), v, self.p[k])
        p = self.p
        self.core_kb, self.player_kb, self.damage = (p['core_kb'], p['player_kb'], p['damage'])
        self.cooldown, self.windup, self.active_t, self.reach, self.radius = (p['cooldown'], p['windup'], p['active'], p['reach'], p['radius'])

    def _foes_any(self, x):
        return x[:, self.foes].any(-1)

    def _victims(self, x):
        return torch.cat([x[:, self.T:].transpose(1, 2), x[:, :self.T].transpose(1, 2)], 1)

    def _to_foes(self):
        return self.s['pos'][:, self.foes] - self.s['pos'][:, :, None]

    def reset(self, mask):
        c, s, n, dev, T, P = (self.c, self.s, self.n, self.device, self.T, self.P)
        if c.press_buffer > 0:
            self._press_queue()
        if 'q_ab' in s:
            s['q_ab'] = torch.where(mask[:, None], 0, s['q_ab'])
        kind = torch.multinomial(self.start_odds, 1 if self.start_odds.dim() == 2 else n, replacement=True, generator=self.gen).view(-1)
        kind = torch.where(self.in_match, STARTS.index('kickoff'), kind)
        if getattr(self, 'start_kind', None) is not None:
            self.start_kind = torch.where(mask, kind, self.start_kind)
        drawn = mask & ~self.in_match
        is_ = lambda *names: torch.stack([kind == STARTS.index(x) for x in names]).any(0)
        u = lambda *shape: (self.rand(*shape) + 1) / 2
        pick = lambda cond, a, b: torch.where(cond.view(-1, *[1] * (max(a.dim(), b.dim()) - 1)), a, b)
        kick = is_('kickoff')
        A = self.arena
        rounds = None
        if self.builds and self.draw_builds:
            new_held, rounds = self.draw_match(n)
        if self.levels:
            s['xp'] = torch.where(drawn[:, None], self.draw_xp(n, rounds) if self.draw_levels else s['xp'], s['xp'])
            if not self.builds:
                self.apply_levels(heal=False)
        if self.builds:
            if self.draw_builds:
                self.set_builds(torch.where(drawn[:, None, None], new_held, self.held), torch.where(drawn[:, None], self.draw_gear(n), self.gear))
            for k, v in self.dyn.items():
                if torch.is_tensor(v):
                    self.dyn[k] = torch.where(mask.view(n, *[1] * (v.dim() - 1)), torch.zeros_like(v), v)
            self.apply_stats(heal=False)
        mp = self.map_pool[torch.randint(0, len(self.map_pool), (n,), device=dev, generator=self.gen)]
        mp = torch.where(mask & (~self.in_match | self.new_match), mp, s['map'])
        gmaps = torch.tensor([NAMES.index(x) for x in GIMMICK_MAPS], device=dev)
        gim = mask & ~self.in_match & is_('gimmick')
        if self.gimmick_weights is None:
            pick_g = torch.randint(0, len(gmaps), (n,), device=dev, generator=self.gen)
        else:
            pick_g = torch.multinomial(torch.as_tensor(self.gimmick_weights, dtype=torch.float, device=dev), n, replacement=True, generator=self.gen)
        mp = torch.where(gim, gmaps[pick_g], mp)
        was_new = self.new_match.clone() if self.has_era else None
        same_match = self.in_match & ~self.new_match
        self.new_match = self.new_match & ~mask
        scale = torch.tensor([c.half_x * 0.65, c.half_y * 0.75], device=dev)
        v2 = lambda x, y: torch.stack([x, y], -1)
        lead, hurt, enemy = (torch.arange(P, device=dev) == 0, torch.arange(P, device=dev) == T, self.tm == 1)
        put = lambda cond, i, v, x: torch.where((cond[:, None] & (torch.arange(P, device=dev) == i))[..., None], v[:, None], x)
        pos, core, cv = (self.rand(P, 2) * scale, self.rand(2) * scale, self.rand(2) * 700)
        energy, stag = (u(P) * c.energy_max, (u(P) * 0.7 + 0.3) * self.p['stagger'])
        cd = self.rand(P, 3).clamp(min=0) * self.cooldown
        barrier, dead = (self.rand(2) > 0, torch.zeros(n, P, device=dev))
        staggered = torch.zeros(n, P, dtype=torch.bool, device=dev)
        sp_cd = self.rand(P).clamp(min=0) * self.p['sp_cooldown']
        practice = (self.rand() > 0) & (T == 1)
        first = torch.where(practice, c.orb_first[1], c.orb_first[0])
        orb_t = u() * torch.where(practice, c.orb_every[1], c.orb_every[0])
        orb = (self.rand(6) > -0.2) & (A.pad_kind[mp] >= 0)
        if T > 1:
            at_home = self.rand(2) > -0.6
            spot = torch.stack([-1000 + self.rand(2) * 300, self.rand(2) * 450], -1) * torch.tensor([[1.0], [-1.0]], device=dev)
            pos = pos.clone()
            pos[:, [0, T]] = torch.where(at_home[..., None], spot, pos[:, [0, T]])
        if T == 1:
            start = torch.tensor([[-c.start_x, 0.0]], device=dev)
            start = torch.cat([start, -start])
        else:
            start = A.starts[mp][:, :, :T].flatten(1, 2)
        pos = pick(kick, start + self.rand(P, 2) * 60, pos)
        which = (u() * A.n_spawn[mp]).long().clamp(max=2)
        spot = A.spawns[mp].gather(1, which[:, None, None].expand(-1, 1, 2)).squeeze(1)
        core, cv = (pick(kick, spot, core), pick(kick, torch.zeros_like(cv), cv))
        ended = s['energy'] if 'energy' in s else torch.full((n, P), c.energy_start, device=dev)
        if not hasattr(self, 'kicked'):
            self.kicked = torch.zeros(n, dtype=torch.bool, device=dev)
            self.ends = torch.full((4096, P), c.energy_start, device=dev)
        done_kick = mask & self.kicked
        if done_kick.any():
            got = ended[done_kick]
            at = torch.randint(0, self.ends.shape[0], (got.shape[0],), device=dev, generator=self.gen)
            self.ends[at] = got
        earlier = self.ends[torch.randint(0, self.ends.shape[0], (n,), device=dev, generator=self.gen)]
        carried = torch.where(self.kicked[:, None], ended, earlier)
        carried = torch.where((self.rand() > 0.5)[:, None], c.energy_start, carried)
        carried = torch.where(self.in_match[:, None], ended, carried)
        energy = pick(kick, carried, energy)
        self.kicked = torch.where(mask, kick, self.kicked)
        stag = pick(kick, self.p['stagger'], stag)
        fresh_cd = self.rand() > 0
        cd, sp_cd = (pick(kick & fresh_cd, torch.zeros_like(cd), cd), pick(kick & fresh_cd, torch.zeros_like(sp_cd), sp_cd))
        barrier, orb = (barrier | kick[:, None], orb & ~kick[:, None])
        orb_t = torch.where(kick, first, orb_t)
        ang, near = (self.rand() * math.pi, 100 + u() * torch.where(is_('energy'), 300.0, 900.0))
        around = pos[:, 0] + v2(ang.cos(), ang.sin()) * near[:, None]
        lim = torch.tensor([1000.0, 750.0], device=dev)
        core = pick(is_('barrier', 'open_goal', 'energy'), torch.maximum(torch.minimum(around, lim), -lim), core)
        guarded = is_('open_goal') & (self.rand() > -0.6)
        guard = v2(950 + u() * 350, self.rand() * 350)
        pos = put(guarded, T, guard, pos)
        solo = is_('barrier') | is_('open_goal') & ~guarded | is_('defend') & (self.rand() > 0)
        dead = torch.where(solo[:, None] & enemy, c.respawn, dead)
        theirs = torch.where(is_('barrier'), True, torch.where(is_('open_goal'), False, barrier[:, 1]))
        ko = is_('knockout')
        wall = torch.where(self.rand() > 0, 1.0, -1.0)
        foe = v2(self.rand() * 850, wall * (700 + u() * 200))
        gap = 150 + u() * 300
        me = foe + v2(self.rand() * gap * 0.6, -wall * gap)
        pos = put(ko, T, foe, put(ko, 0, me, pos))
        staggered = staggered | ko[:, None] & hurt
        stag = torch.where(ko[:, None] & hurt, u(P) * 0.4 * self.p['stagger'], stag)
        cd = pick(ko, torch.zeros_like(cd), cd)
        if T > 1:
            edge = ko & (self.rand() > 0)
            by_wall = v2(self.rand() * 800, wall * (c.walk_y - 70 - u() * 110))
            pos = put(edge, T, by_wall, put(edge, 0, by_wall + v2(self.rand() * gap * 0.8, -wall * gap), pos))
            staggered = staggered & ~(edge[:, None] & hurt)
            stag = torch.where(edge[:, None] & hurt, (0.45 + 0.55 * u(P)) * self.p['stagger'], stag)
        df = is_('defend')
        shot = v2(self.rand() * 400, self.rand() * 600)
        target = v2(torch.full((n,), -c.half_x, device=dev), self.rand() * 450)
        way = target - shot
        way = way / way.norm(dim=-1, keepdim=True)
        core, cv = (pick(df, shot, core), pick(df, way * (900 + u() * 800)[:, None], cv))
        keeper = v2(-1000 - u() * 350, (target[:, 1] + self.rand() * 350).clamp(-480, 480))
        pos = put(df, 0, keeper, pos)
        mine = barrier[:, 0] & ~df
        so = is_('standoff')
        rest = v2(self.rand() * 600, self.rand() * 600)
        back = torch.stack([v2(rest[:, 0] + g * 350 + g * (u() * 500), self.rand() * 600) for g in [-1] * T + [1] * T], 1)
        back = back.clamp(-1250, 1250)
        core, cv, pos = (pick(so, rest, core), pick(so, self.rand(2) * 40, cv), pick(so, back, pos))
        mine, theirs = (mine & ~so, theirs & ~so)
        idle = torch.where(so, u() * 6, 0.0)
        if T > 1:
            sg = is_('siege')
            deep = v2(450 + u() * 600, self.rand() * 700)
            off = lambda near, far: v2(deep[:, 0] + near + (far - near) * u(), self.rand() * 700)
            up = [off(-450.0, -100.0)] + [off(-250.0, 250.0)] * (T - 2)
            back = [v2(1000 + u() * 300, self.rand() * 450)] + [off(0.0, 350.0)] + [off(-400.0, 100.0)] * (T - 2)
            home = v2(-1000 + self.rand() * 300, self.rand() * 450)
            near = torch.stack([home] + up + back, 1)
            near = torch.maximum(torch.minimum(near, torch.tensor([1300.0, 900.0], device=dev)), torch.tensor([-1300.0, -900.0], device=dev))
            core, cv, pos = (pick(sg, deep, core), pick(sg, self.rand(2) * 400, cv), pick(sg, near, pos))
            ov = is_('overload')
            mid = v2(-350 + u() * 700, self.rand() * 650)
            by = lambda x0, x1: v2(mid[:, 0] + x0 + (x1 - x0) * u(), self.rand() * 750)
            spots = [home, mid + v2(-140 - 60 * u(), self.rand() * 60)] + [by(-250.0, 450.0)] * (T - 2) + [back[0]] + [by(200.0, 700.0)] * (T - 1)
            spots = torch.maximum(torch.minimum(torch.stack(spots, 1), torch.tensor([1300.0, 900.0], device=dev)), torch.tensor([-1300.0, -900.0], device=dev))
            core, cv, pos = (pick(ov, mid, core), pick(ov, self.rand(2) * 150, cv), pick(ov, spots, pos))
            gone = torch.arange(P, device=dev) == (T + torch.randint(1, T, (n,), device=dev, generator=self.gen))[:, None]
            dead = torch.where(ov[:, None], gone * (5 + 7 * u())[:, None], dead)
            swap = ov & (self.rand() > 0)
            pos = torch.where(swap[:, None, None], torch.cat([pos[:, :1], pos[:, [2, 1]], pos[:, 3:]], 1), pos) if T == 3 else pos
        energy = torch.where(is_('energy')[:, None] & lead, c.energy_max, energy)
        if 'cd' in s:
            cd, sp_cd = (pick(self.in_match, s['cd'], cd), pick(self.in_match, s['sp_cd'], sp_cd))
        fresh = dict(idle=idle, orb_ago=torch.full((n, P), 99.0, device=dev), tct=torch.full((n,), 99.0, device=dev), tcpt=torch.full((n,), 99.0, device=dev), pvp=torch.full((n, P), 4.0, device=dev), pos=pos, core=core, cv=cv, energy=energy, stagger=stag, staggered=staggered, cd=cd, dead=dead, barrier=torch.stack([mine, theirs], 1), sp_cd=sp_cd, practice=practice, orb=orb, orb_t=orb_t, map=mp)
        if T > 1 and self.swap_sides:
            order = torch.arange(P, device=dev).expand(n, -1).clone()
            lead = torch.where(df | kick | so | is_('scramble', 'siege', 'overload'), 0, torch.randint(1, T, (n,), device=dev, generator=self.gen))
            victim = T + torch.where(ko, torch.randint(0, T, (n,), device=dev, generator=self.gen), 0)
            row = torch.arange(n, device=dev)
            order[row, 0], order[row, lead] = (lead, 0)
            order[row, T], order[row, victim] = (victim, T)
            for k in ('pos', 'energy', 'stagger', 'staggered', 'cd', 'dead'):
                x = fresh[k]
                fresh[k] = x.gather(1, order.view(n, P, *[1] * (x.dim() - 2)).expand_as(x))
            fresh['stagger'] = torch.where(kick[:, None], self.p['stagger'], torch.minimum(fresh['stagger'], self.p['stagger']))
        if self.swap_sides:
            turn = (self.rand() > 0) & ~self.keep_side & ~self.in_match
            for k in ('pos', 'energy', 'stagger', 'staggered', 'cd', 'dead', 'barrier', 'sp_cd', 'orb', 'core', 'cv'):
                x = fresh[k]
                y = -x if k in ('core', 'cv') else -x.roll(T, 1) if k == 'pos' else x.flip(1) if k in ('barrier', 'orb') else x.roll(T, 1)
                fresh[k] = pick(turn, y, x)
        if getattr(self, 'lineups_vary', False):
            fresh['stagger'] = torch.where(kick[:, None], self.p['stagger'], torch.minimum(fresh['stagger'], self.p['stagger']))
            fresh['cd'] = torch.minimum(fresh['cd'], self.cooldown)
            fresh['sp_cd'] = torch.minimum(fresh['sp_cd'], self.p['sp_cooldown'])
        fresh['piece'] = fresh['barrier'].gather(1, A.team[mp].clamp(min=0)) & A.has[mp]
        fresh['xp'] = s['xp']
        carry = self.in_match | (not self.draw_builds)
        for k in ('pf', 'pf_live', 'sos', 'ifocus', 'ramp', 'gc_t', 'orbs_n', 'drone_used', 'oia_unit'):
            if k in s:
                fresh[k] = pick(carry, s[k], fresh.get(k, torch.zeros_like(s[k])))
        fresh['g_cd'] = s['g_cd']
        if c.gaia_pair_files and 'tele_pair' in s:
            fresh['tele_pair'] = torch.where(same_match, s['tele_pair'], -1.0)
        if self.has_drekar and (not DREKAR_CHARGES_REFILL_ON_RESET):
            fresh['d_used'], fresh['d_ct'] = (s['d_used'], s['d_ct'])
        if self.has_era and ERA_ORB_SURVIVES_GOAL:
            self.era_carry(fresh, was_new)
        for k, v in s.items():
            s[k] = pick(mask, fresh.get(k, torch.zeros_like(v)), v)
        s['ka'] = torch.where(mask[:, None, None], 99.0, s['ka'])
        if self._ev_was is not None:
            self._ev_was = self._ev_was & ~mask[:, None]
        if hasattr(self, 'jug_on'):
            self.jug_on = self.jug_on & ~mask[:, None]
        self.gimmick_reset(mask, s['map'])
        self._barriers()
        if self.builds:
            self.rules_round_start(mask)
            self.apply_stats(heal=False)
        s['gate'] = torch.where(mask[:, None], torch.where(s['barrier'], -1.0, 99.0), s['gate'])
        if gim.any():
            self.gimmick_drill(gim)
        free = mask & ~self.in_match & ~gim
        taken = None
        if c.core_start_clear:
            s['core'] = torch.where(mask[:, None], self._core_out_of_solids(s['core'], s['map']), s['core'])
    DODGE_OPTS = ((ID_ESTELLE, 2, 200.0, 1000.0, 120.0), (ID_DUBU, 2, 250.0, 750.0, 80.0), (ID_DUBU, 3, 400.0, 550.0, 60.0), (ID_JULIETTE, 5, 265.0, 325.0, 40.0), (ID_X, 2, 100.0, 330.0, 100.0), (ID_KAI, 5, 500.0, 1200.0, 60.0), (ID_LUNA, 5, 300.0, 1250.0, 350.0))
    DODGE_T = (0.4, 1.2)

    def gimmick_drill(self, rows):
        s, dev, n, T, P = (self.s, self.device, self.n, self.T, self.P)
        u = lambda *shape: (self.rand(*shape) + 1) / 2
        v2 = lambda x, y: torch.stack([x, y], -1)
        mp = s['map']
        kind = self.gim.kind[mp]
        usable = (kind == WELL) | (kind == DRUM) | (kind == GATE) | (kind == TELEPORT)
        on = usable & s['g_on']
        choose = torch.where(on.any(-1, keepdim=True), on, usable)
        rows = rows & choose.any(-1)
        g = torch.multinomial(choose.float() + 1e-09, 1, generator=self.gen).squeeze(-1)
        prim = self.gim.prim[mp].gather(1, g[:, None, None].expand(-1, 1, 7)).squeeze(1)
        centre, size = (prim[:, :2], prim[:, 4:6].norm(dim=-1) + prim[:, 6])
        lim = torch.tensor([1000.0, 750.0], device=dev)
        clamp = lambda x: torch.maximum(torch.minimum(x, lim), -lim)
        ang = self.rand() * math.pi
        core = clamp(centre + v2(ang.cos(), ang.sin()) * (size + 80 + u() * 300)[:, None])
        ang = self.rand() * math.pi
        me = clamp(core + v2(ang.cos(), ang.sin()) * (120 + u() * 200)[:, None])
        if self.drill_gate_player > 0:
            tele = (kind.gather(1, g[:, None]).squeeze(1) == TELEPORT) & (u() < self.drill_gate_player)
            out = -torch.sign(centre[:, 1])
            reach = prim[:, 5]
            mouth = v2(centre[:, 0] + self.rand() * 40, centre[:, 1] + out * (reach + 30 + u() * 120))
            me = torch.where(tele[:, None], clamp(mouth), me)
        team = (self.rand() > 0).long()
        lead = team * T + (torch.randint(1, T, (n,), device=dev, generator=self.gen) if T > 1 else 0)
        who = torch.arange(P, device=dev)
        is_lead = who == lead[:, None]
        pos = torch.where(is_lead[..., None], me[:, None], s['pos'])
        well = rows & (kind.gather(1, g[:, None]).squeeze(1) == WELL)
        foes_by = self.rand() > 0
        by_team = torch.where(foes_by, 1 - team, team)
        near = (self.tm == by_team[:, None]) & ~is_lead & (who % T > 0 if T > 1 else torch.ones_like(is_lead))
        ang = self.rand(P) * math.pi
        boom = self.gim.par[mp][..., P_EXPLODE_R].gather(1, g[:, None])
        far = boom + 60 + u(P) * (size[:, None] * 0.8 - boom - 60).clamp(min=0)
        spot = centre[:, None] + v2(ang.cos(), ang.sin()) * far[..., None]
        pos = torch.where((well[:, None] & near)[..., None], spot, pos)
        put = rows[:, None]
        s['pos'] = torch.where(put[..., None], pos, s['pos'])
        s['core'] = torch.where(put, core, s['core'])
        s['cv'] = torch.where(put, self.rand(2) * 150, s['cv'])
        s['dead'] = torch.where(put & is_lead, 0.0, s['dead'])
        s['idle'] = torch.where(rows, 0.0, s['idle'])
        s['still'] = torch.where(rows, 0.0, s['still'])
        s['nudged'] = s['nudged'] & ~rows
        s['kv'] = torch.where(put[..., None], 0.0, s['kv'])

    def gate_half(self):
        s, c = (self.s, self.c)
        half = (c.gate_speed * s['gate'] - c.gate_overlap).clamp(min=0)
        return torch.where(s['gate'] >= c.gate_open_time, 10000.0, half)

    def shut(self):
        return 1 - (self.s['gate'].clamp(min=0) / self.c.gate_open_time).clamp(max=1)

    def _gates(self):
        s, c, dt = (self.s, self.c, self.c.dt)
        s['gate'] = torch.where(s['barrier'], -1.0, s['gate'])
        start = ~s['barrier'] & (s['gate'] == -1)
        wait = -torch.rand(len(s['gate']), 1, device=self.device, generator=self.gen) * c.gate_check
        s['gate'] = torch.where(start, wait - 1e-06, s['gate'])
        s['gate'] = torch.where(~s['barrier'] & (s['gate'] > -1), (s['gate'] + dt).clamp(max=99.0), s['gate'])

    def use_maps(self, maps):
        self.map_pool = torch.as_tensor(maps, device=self.device).view(-1)

    @property
    def orbs(self):
        return self.arena.pads[self.s['map']][:, None]

    def _barriers(self):
        s = self.s
        team = self.arena.team[s['map']]
        shut, fall = ([], [])
        for i in range(2):
            mine = s['piece'] & (team == i)
            shut.append(mine.any(-1))
            last = mine.any(-1) & ~(mine & (s['pfall'] <= 0)).any(-1)
            fall.append(torch.where(last, (s['pfall'] * mine).amax(-1), 0.0))
        s['barrier'], s['fall'] = (torch.stack(shut, 1), torch.stack(fall, 1))

    def _sync_pieces(self):
        s, A = (self.s, self.arena)
        team = A.team[s['map']]
        want = s['barrier'].gather(1, team.clamp(min=0)) & A.has[s['map']]
        has = torch.stack([(s['piece'] & (team == i)).any(-1) for i in range(2)], 1).gather(1, team.clamp(min=0))
        changed = want != has
        s['piece'] = torch.where(changed, want, s['piece'])
        s['pfall'] = torch.where(changed, 0.0, s['pfall'])
        s['gate'] = torch.where(s['barrier'], -1.0, torch.where((s['gate'] == -1) | (s['gate'] == 0), 99.0, s['gate']))

    def masks(self):
        s, c = (self.s, self.c)
        acting = s['act'] > 0.0001
        if self.open_on:
            acting = acting & ~self.p['open']
        through = None
        if c.juliette_dash_open:
            through = self.is_juliette & (s['act'][..., 2] > 0.0001) & (s['act'][..., 2] <= self.active_t[..., 2] + 0.0001)
            acting = acting & ~(through[..., None] & (torch.arange(3, device=self.device) == 2))
        winding = acting.any(-1) | (s['ec'] > 0) | (s['sp'] > 0)
        if self.kits:
            winding = winding | (s['lock'] > 0)
        ok = self._free() & ~winding
        energy = ok & (s['energy_cd'] <= 0) & (s['energy'] >= c.evade_cost)
        special = ok & (s['sp_cd'] <= 0) & (self.special_unlocked() if self.levels else True)
        if self.has_era:
            special = special | ok & self.era_orb_open()
        ready = s['cd'] <= 0
        if self.has_x:
            ready = torch.cat([torch.where(self.x_brawling(), s['x_cd'] <= 0, ready[..., 0])[..., None], ready[..., 1:]], -1)
        if self.has_rasmus:
            ready = torch.cat([ready[..., :2], ready[..., 2:] | self.whip_recast_open()[..., None]], -1)
        if self.builds:
            ready = torch.cat([ready[..., :2], ready[..., 2:] | self.recall_open()[..., None]], -1)
        if self.has_drekar:
            ready = self.drekar_masks(ready)
        if self.has_aimi:
            ready = self.aimi_masks(ready)
        slots = ok[..., None] & ready
        if through is not None:
            slots = slots & ~(through[..., None] & (torch.arange(3, device=self.device) == 2))
            energy = energy & ~through
        if self.has_asher:
            slots = torch.cat([slots[..., :1] | (self.asher_strike_ok() & ready[..., 0])[..., None], slots[..., 1:]], -1)
        if self.free_on:
            loose = self._free() & (s['ec'] <= 0) & (s['lock'] <= 0 if self.kits else True)
            slots = slots | loose[..., None] & self.p['free'] & ready
        if self.has_aimi:
            slots = torch.cat([slots[..., :1], (slots[..., 1] | self.aimi_loose(winding))[..., None], slots[..., 2:]], -1)
        return torch.cat([torch.ones_like(ok)[..., None], slots, energy[..., None], special[..., None]], -1)

    def press_blocks(self, ability, age):
        s, c = (self.s, self.c)
        one = ability[..., None] == torch.arange(1, 4, device=self.device)
        special, use = (ability == 5, ability == 4)
        burst = use & (s['energy'] >= c.energy_max)
        left = lambda t: (t - (age if t.dim() == 2 else age[..., None])).clamp(min=0)
        new = dict(act=torch.where(one, left(self.windup + self.active_t), s['act']), cd=torch.where(one, left(self.cooldown + self.p['late']), s['cd']), sp=torch.where(special, left(self.p['sp_time']), s['sp']), sp_cd=torch.where(special, left(self.p['sp_cooldown']), s['sp_cd']), energy=s['energy'] - torch.where(burst, c.energy_max, torch.where(use, c.evade_cost, 0.0)), energy_cd=torch.where(use, (c.energy_cd - age).clamp(min=0), s['energy_cd']), ec=torch.where(use, (c.energy_lock - age).clamp(min=0), s['ec']))
        now = {k: s[k] for k in new}
        s.update(new)
        legal = self.masks()
        s.update(now)
        button = ability[..., None] == torch.arange(legal.shape[-1], device=self.device)
        again = torch.zeros_like(legal)
        if self.has_rasmus:
            again[..., 3] = self.is_rasmus
        if self.has_era:
            again[..., 5] = self.is_era
        if self.builds:
            again[..., 3] = again[..., 3] | self.gear_is('Eject Button')
        if self.has_aimi:
            again[..., 2] = self.is_aimi
        if self.has_drekar:
            again = again | self.is_drekar[..., None]
        return (ability > 0)[..., None] & ~legal & ~(button & again)

    def cd_seen(self):
        s = self.s
        seen = s['cd']
        if self.has_rasmus:
            seen = torch.cat([s['cd'][..., :2], torch.where(self.whip_recast_open(), 0.0, s['cd'][..., 2])[..., None]], -1)
        if self.has_drekar:
            seen = self.drekar_cd_seen(seen)
        return self.aimi_cd_seen(seen) if self.has_aimi else seen

    def positions(self):
        return self._seen_by_each(self.s['pos'], self.s['core'])

    def _seen_by_each(self, players, core):
        return torch.cat([players[:, self.view], core[:, None, None].expand(-1, self.P, 1, -1)], 2) * self.side[:, None]

    def obs(self, seen=None, foe=None):
        s, c = (self.s, self.c)
        if seen is None:
            seen = (self.positions(), self._seen_by_each(s['kv'], s['cv']))
        if foe is None:
            foe = torch.zeros(self.n, self.P, dtype=torch.long, device=self.device)
        theirs = lambda x: x[:, self.foes].gather(2, foe[..., None]).squeeze(2)
        at = (self.T + foe)[..., None, None].expand(-1, -1, 1, 2)
        (pos, opos, core), (v, ov, cv) = ((x[:, :, 0], x.gather(2, at).squeeze(2), x[:, :, -1]) for x in seen)
        L, V = (1000.0, 1000.0)
        one = lambda x: x[..., None].float()
        on = lambda x: one(x > 0)
        coarse = lambda x: one(torch.round(x * 40) / 40)
        pub = lambda f: [coarse(f(s['stagger'] / self.p['stagger'])), one(f(s['staggered'])), coarse(f(s['energy'] / c.energy_max)), on(f(s['evade'])), on(f(s['immune'])), on(f(s['stun'])), one(f((s['dead'] / c.respawn).clamp(max=1))), on(f(s['control']))]
        goal = torch.tensor([c.half_x, 0.0], device=self.device)
        bar = torch.stack([self.shut(), (s['fall'] > 0).float()], -1)
        orb = torch.stack([s['orb'], s['orb'].flip(1)], 1).float()[:, self.tm]
        wave = (s['orb_t'] / 20)[:, None, None].expand(-1, self.P, 1)
        parts = [pos / L, v / V, opos / L, ov / V, core / L, cv / V, (core - pos) / L, (opos - pos) / L, (goal - core) / L, *pub(lambda x: x), *pub(theirs), bar[:, self.tm], bar[:, 1 - self.tm], self.cd_seen() / self.cooldown, one(s['energy_cd'] / c.energy_cd), s['act'] * 4, one(s['ec'] * 4), one(s['control'] / c.control_time), one(s['evade'] / c.evade_time), orb, wave, one(s['sp_cd'] / self.p['sp_cooldown']), one(s['sp']), one((s['idle'] / 10).clamp(max=1)[:, None].expand(-1, self.P))]
        return torch.cat(parts, -1)

    def still_touches(self, touches, was_still):
        s = self.s
        rested = (was_still >= self.still_touch_min)[:, None]
        attack = torch.where(self.tm == 0, 1.0, -1.0)[None]
        forward = s['cv'][:, None, 0] * attack > 0
        return ((touches > 0) & rested & forward).float()

    def nudge_core(self, step_s, terminated):
        c, s = (self.c, self.s)
        if c.stall_nudge_after <= 0:
            return torch.zeros(self.n, device=self.device)
        at_rest = s['cv'].norm(dim=-1) < 1.0
        s['still'] = torch.where(at_rest, s['still'] + step_s, 0.0)
        due = (s['still'] >= c.stall_nudge_after) & (~s['nudged'] | c.stall_nudge_repeat) & ~terminated & (s['frozen'] <= 0) & ~(s['control'] > 0).any(1)
        side = torch.where(self.rand() > 0, 1.0, -1.0)
        push = torch.stack([torch.zeros_like(side), side * c.stall_nudge_speed], -1)
        if c.stall_nudge_center:
            d = s['core'].norm(dim=-1, keepdim=True)
            push = torch.where(d > 1.0, -s['core'] / d.clamp(min=1.0) * c.stall_nudge_speed, push)
        if c.stall_nudge_goalward:
            on_mid = s['core'][:, :1].abs() <= c.stall_nudge_mid
            push = torch.where(on_mid, torch.stack([side * c.stall_nudge_speed, torch.zeros_like(side)], -1), push)
        if c.stall_nudge_center and c.stall_nudge_clear and due.any():
            push = self._clear_push(push, side)
        s['cv'] = torch.where(due[:, None], push, s['cv'])
        s['nudged'] = s['nudged'] | due
        return due.float()

    def _push_blocked(self, push):
        c, s = (self.c, self.s)
        sp = push.norm(dim=-1, keepdim=True)
        way = push / sp.clamp(min=1e-06)
        t = torch.linspace(0.0, 1.0, 16, device=self.device)[None, :, None] * (sp / c.drag)[:, None]
        pts = s['core'][:, None] + way[:, None] * t
        d, _ = distance(pts[:, :, None], self.arena.sol[s['map']][:, None])
        return (d < c.core_r).flatten(1).any(-1)

    def _clear_push(self, push, side):
        a = torch.stack([-push[:, 1], push[:, 0]], -1) * side[:, None]
        blocked, a_blocked, b_blocked = (self._push_blocked(push), self._push_blocked(a), self._push_blocked(-a))
        return torch.where((blocked & ~a_blocked)[:, None], a, torch.where((blocked & a_blocked & ~b_blocked)[:, None], -a, push))

    def _core_out_of_solids(self, core, mp):
        c, A = (self.c, self.arena)
        d, nrm = distance(core[:, None], A.solid_box[mp])
        near, idx = d.min(-1)
        bn = nrm.gather(1, idx[:, None, None].expand(-1, 1, 2)).squeeze(1)
        return core + bn * torch.where(near < c.core_r, c.core_r + 1.0 - near, 0.0)[:, None]

    def standing(self):
        c, s = (self.c, self.s)
        up = (s['dead'] <= 0).float()
        hp, en = (s['stagger'] / self.p['stagger'] * up, s['energy'] / c.energy_max * up)
        ahead = lambda x: x[:, :self.T].mean(1) - x[:, self.T:].mean(1)
        health, power = (ahead(hp), ahead(en))
        away = torch.where(up > 0, (s['core'][:, None] - s['pos']).norm(dim=-1) / 1000, 2.0)
        reach = away[:, self.T:].min(1).values - away[:, :self.T].min(1).values
        return 0.3 * s['core'][:, 0] / c.half_x + 0.25 * health + 0.08 * power + 0.06 * reach

    def core_moved(self, by):
        s, one = (self.s, by.any(1))
        who = by.float().argmax(1)
        self.mover, self.moved = (torch.where(one, who, self.mover), self.moved | by)
        s['c_by'] = torch.where(one, who + 1, s['c_by'])
        for k in ('w_save', 'w_stop', 'w_block', 'w_turn'):
            s[k] = s[k] & ~one

    def _press_buffered(self, new, pressed, aim, far):
        s = self.s
        self._press_queue()
        s['q_ab'] = torch.where(new, pressed, s['q_ab'])
        s['q_t'] = torch.where(new, self.c.press_buffer, s['q_t'])
        s['q_aim'] = torch.where(new[..., None], aim, s['q_aim'])
        s['q_far'] = torch.where(new, far, s['q_far'])
        lost = s['dead'] > 0
        if self.c.press_buffer_stun_clears:
            lost = lost | (s['stun'] > 0) & ~s['q_stun'] & ~new
            s['q_stun'] = s['stun'] > 0
        s['q_ab'] = torch.where(lost, 0, s['q_ab'])
        go = torch.where(self.masks().gather(-1, s['q_ab'][..., None]).squeeze(-1), s['q_ab'], 0)
        way, dist = (s['q_aim'], s['q_far'])
        keep = getattr(self, 'l_reach', None)
        if self.has_luna:
            s['q_reach'] = torch.where(new, self.l_reach, s['q_reach'])
            self.l_reach = s['q_reach']
        went = self._press(go, way, dist)
        if self.has_luna:
            self.l_reach = keep
        s['q_t'] = s['q_t'] - self.c.dt
        s['q_ab'] = torch.where((go > 0) | (s['q_t'] <= 1e-06), 0, s['q_ab'])
        return (went, way)

    def _press_queue(self):
        s = self.s
        if 'q_ab' not in s:
            z = lambda *more: torch.zeros(self.n, self.P, *more, device=self.device)
            s.update(q_ab=z().long(), q_t=z(), q_aim=z(2), q_far=z(), q_reach=z(), q_stun=z().bool())

    def _press(self, ability, aim, far):
        if self.builds:
            ability = self.eject_before_cast(ability)
        self._cast(ability, aim, far)
        if self.builds:
            self.eject_after_cast(ability)
        return ability

    def _cast(self, ability, aim, far):
        c, s = (self.c, self.s)
        onehot = ability[..., None] == torch.arange(1, 4, device=self.device)
        for k, went in (('strike_cast', onehot[..., 0]), ('fist_cast', onehot[..., 1]), ('dash_cast', onehot[..., 2]), ('sp_cast', ability == 5), ('casts', ability > 0)):
            self.count[k] = self.count[k] + went
        cd0 = s['cd'][..., 0].clone() if self.has_x else None
        cd_prev = s['cd'].clone() if self.has_rasmus else None
        aimi_prev = (s['cd'].clone(), s['adir'].clone(), s['org'].clone(), s['act'].clone()) if self.has_aimi else None
        era_prev = (s['sp_cd'].clone(), s['org'].clone()) if self.has_era else None
        s['act'] = torch.where(onehot, self.windup + self.active_t, s['act'])
        s['cd'] = torch.where(onehot, self.cooldown + self.p['late'], s['cd'])
        s['adir'] = torch.where(onehot[..., None], aim[:, :, None], s['adir'])
        s['hit_core'] = s['hit_core'] & ~onehot
        s['hit_opp'] = s['hit_opp'] & ~onehot[..., None]
        special = ability == 5
        s['sp'] = torch.where(special, self.p['sp_time'], s['sp'])
        s['sp_cd'] = torch.where(special, self.p['sp_cooldown'], s['sp_cd'])
        s['sp_hit'], s['sp_core'] = (s['sp_hit'] & ~special, s['sp_core'] & ~special)
        if self.builds:
            fresh = torch.cat([onehot[..., 1:], special[..., None]], -1)
            for k in ('hot_done', 'hi_done'):
                s[k] = s[k] & ~fresh
            s['hi_seen'] = s['hi_seen'] & ~fresh[..., None]
            s['hi_help'] = torch.where(fresh, 0.0, s['hi_help'])
        s['sdir'] = torch.where(special[..., None], aim, s['sdir'])
        if 'org' in s:
            cast = torch.cat([onehot, special[..., None]], -1)
            s['org'] = torch.where(cast[..., None], s['pos'][:, :, None], s['org'])
        s['evade'] = torch.where(onehot.any(-1) | special, 0.0, s['evade'])
        if self.kits:
            self.kit_cast(onehot, aim, far)
        if self.has_x:
            self.x_cast(onehot, special, cd0)
        if self.has_luna:
            reach = getattr(self, 'l_reach', None)
            self.luna_cast(onehot, special, torch.full_like(s['sp'], ROCKET_MAX) if reach is None else reach)
        if self.has_rasmus:
            self.rasmus_cast(onehot, special, cd_prev)
        if self.has_era:
            self.era_cast(onehot, special, era_prev)
        if self.has_asher:
            self.asher_cast(onehot, special)
        if self.has_octavia:
            self.octavia_cast(onehot, special)
        if self.has_drekar:
            self.drekar_cast(onehot, special, ability == 4)
        if self.has_aimi:
            self.aimi_cast(onehot, special, aimi_prev)
        use = ability == 4
        burst = use & (s['energy'] >= c.energy_max)
        s['energy'] = s['energy'] - torch.where(burst, c.energy_max, torch.where(use, c.evade_cost, 0.0))
        s['energy_cd'] = torch.where(use, c.energy_cd, s['energy_cd'])
        s['ec'] = torch.where(use, c.energy_lock, s['ec'])
        s['evade'] = torch.where(use, c.evade_time, s['evade'])
        s['dodged'] = s['dodged'] & ~use
        s['dodge_best'] = torch.where(use, 0.0, s['dodge_best'])
        self.count['evade_cast'] = self.count['evade_cast'] + (use & ~burst)
        near = (s['core'][:, None] - s['pos']).norm(dim=-1) < c.burst_radius + c.core_r
        dt_tick = c.dt
        take = burst & near & ~(s['control'] > 0).any(1, keepdim=True) & (s['frozen'] <= 0)[:, None]
        take = take & ~self._foes_any(take)
        take = take & (take.cumsum(1) == 1)
        taken = take.any(1)
        s['cv'] = torch.where(taken[:, None], 0.0, s['cv'])
        s['red'] = torch.where(taken, 0.0, s['red'])
        self.count['took'] = self.count['took'] + take
        self.count['burst_cast'] = self.count['burst_cast'] + burst
        s['bt'] = torch.where(burst, c.control_time + dt_tick, s['bt'])
        s['control'] = torch.where(take, c.control_time, s['control'])
        d = self._to_foes()
        dist = d.norm(dim=-1)
        reached = burst[..., None] & (dist < c.burst_radius + self.p['hit_r'][:, self.foes])
        hit = reached & self._hittable()[:, self.foes]
        self._dodge(reached, self.p['burst_damage'], self.p['burst_kb'])
        direction = d / dist.clamp(min=0.001)[..., None]
        self._hurt(hit, self.p['burst_damage'], self.p['burst_kb'][..., None, None] * direction, c.regen_wait, False)
        safe = self.in_arc() & ~s['staggered']
        stun = torch.where(safe, c.burst_stun * c.zone_stun, c.burst_stun)
        s['stun'] = torch.where(self._victims(hit).any(-1), torch.maximum(s['stun'], stun), s['stun'])
        self._burst_paid(hit.any(-1))
        s['energy'] = (s['energy'] + hit.sum(-1) * c.energy_hit).clamp(max=c.energy_max)

    def in_arc(self):
        p = self.s['pos']
        arc = self.arena.arc[self.s['map']][:, self.tm]
        deep = p[..., 0] - arc[..., 0]
        past = (p[..., 1].abs() - arc[..., 1]).clamp(min=0)
        return (deep ** 2 + past ** 2).sqrt() < arc[..., 2] + self.p['walk_r']

    def wall_gap(self):
        c, (x, y), r = (self.c, self.s['pos'].abs().unbind(-1), self.p['walk_r'])
        side = self._side_gap()
        end = torch.where(y < c.goal_half, c.walk_x - r - x, 10000.0)
        return torch.minimum(side, end).clamp(min=0)

    def _side_gap(self):
        c, (x, y), r = (self.c, self.s['pos'].abs().unbind(-1), self.p['walk_r'])
        if c.side_ko_kov:
            p = self.s['pos']
            gap = self.kov_gap(torch.stack([p[..., 0], p[..., 1].clamp(-(c.walk_y - r), c.walk_y - r)], -1))
            return torch.where(x + c.walk_y < c.walk_diag, gap, 10000.0)
        return torch.where(x + c.walk_y < c.walk_diag, c.walk_y - r - y, 10000.0)

    def _free(self):
        s = self.s
        return (s['dead'] <= 0) & (s['stun'] <= 0)

    def _burst_paid(self, hit):
        s = self.s
        paid = hit & (s['bt'] > 0)
        self.count['burst_paid'] = self.count['burst_paid'] + paid
        s['bt'] = torch.where(paid, 0.0, s['bt'])

    def _dodge(self, reached, damage, kb):
        s = self.s
        by = self._victims(reached)
        saved = by.any(-1) & (s['evade'] > 0) & (s['dead'] <= 0) & (s['immune'] <= 0)
        if self._dsave is not None:
            self._dsave = self._dsave | reached.bool() & ((s['evade'] > 0) & (s['dead'] <= 0))[:, self.foes]
        worst = (by * self._victims(damage[..., None].expand(-1, -1, self.T))).amax(-1) / self.p['stagger']
        push = self.push(kb)
        deadly = self._victims(reached & (push > 0) & (push >= self.wall_gap()[:, self.foes])).any(-1) & saved
        better = saved * (worst - s['dodge_best']).clamp(min=0)
        self.count['evade_paid'] = self.count['evade_paid'] + (saved & ~s['dodged'])
        self.count['dodge_worth'] = self.count['dodge_worth'] + better
        self.count['dodge_ko'] = self.count['dodge_ko'] + (deadly & (s['dodge_best'] < 5))
        s['dodged'] = s['dodged'] | saved
        s['dodge_best'] = torch.where(deadly, 9.0, s['dodge_best'] + better)

    def _evade_waste(self):
        s, c = (self.s, self.count)
        live = s['evade'] > 0
        if self._ev_was is None:
            self._ev_was, self._ev_mine = (torch.zeros_like(live), torch.zeros_like(live))
        ev, burst = (c['evade_cast'] > 0, c['burst_cast'] > 0)
        self._ev_mine = torch.where(ev, True, torch.where(burst, False, self._ev_mine))
        ended = (self._ev_was | ev | burst) & ~live
        c['evade_waste'] = (ended & self._ev_mine & ~s['dodged']).float()
        self._ev_was = live

    def push(self, kb, light=None):
        s, c, foes = (self.s, self.c, self.foes)
        resist = 1 / (1 + (c.base_resist + c.zone_resist * self.in_arc()) / 100)
        healthy = resist[:, foes] if light is None else resist[:, foes] * ~light[..., None]
        scale = torch.where(s['staggered'][:, foes], c.stag_kb, healthy)
        to = self._to_foes()
        way = to / to.norm(dim=-1, keepdim=True).clamp(min=1.0)
        return kb[..., None] * scale * (way * self.wall_way()[:, foes]).sum(-1).clamp(min=0)

    def wall_way(self):
        c, p = (self.c, self.s['pos'])
        x, y = p.abs().unbind(-1)
        side = self._side_gap() + self.p['walk_r'] if c.side_ko_kov else torch.where(x + c.walk_y < c.walk_diag, c.walk_y - y, 10000.0)
        end = torch.where(y < c.goal_half, c.walk_x - x, 10000.0)
        sign = torch.where(p >= 0, 1.0, -1.0)
        return torch.where((side <= end)[..., None], torch.stack([torch.zeros_like(x), sign[..., 1]], -1), torch.stack([sign[..., 0], torch.zeros_like(x)], -1))

    def _hittable(self):
        s = self.s
        return (s['evade'] <= 0) & (s['immune'] <= 0) & (s['dead'] <= 0)

    def _hurt(self, hit, damage, kb, wait, light, min_stun=None, stun_share=None):
        c, s = (self.c, self.s)
        pair = damage if damage.dim() == 3 else damage[..., None].expand(-1, -1, self.T)
        if self.builds and hit.any():
            amp = self.punch_amp(hit)
            pair, kb = (pair * amp, kb * amp[..., None])
            damage = pair
            self.on_hurt(hit, light, damage)
        by = self._victims(hit)
        hit_v = by.any(-1)
        if self._dhit is not None:
            self._dhit = self._dhit | hit.bool()
        if self.has_luna and (not light):
            self.luna_knocked(hit_v)
        kb_by = self._victims(kb * hit[..., None])
        strongest = kb_by.norm(dim=-1).argmax(-1)[..., None, None].expand(-1, -1, 1, 2)
        kb_v = kb_by.gather(2, strongest).squeeze(2)
        s['hitby'] = torch.where(hit_v, self.foes.expand(self.n, -1, -1).gather(2, strongest[..., 0]).squeeze(2), s['hitby'])
        was = s['staggered']
        share = torch.where(was[:, self.foes], c.stag_damage, 1.0) / self.p['stagger'][:, self.foes]
        self.count['damage'] = self.count['damage'] + (hit * share * pair).sum(-1)
        s['ka'] = torch.where(by & (self._victims(pair) > 0), 0.0, s['ka'])
        dmg = (by * self._victims(pair)).sum(-1) * torch.where(was, c.stag_damage, 1.0)
        if self.has_asher:
            dmg = self.asher_hurt(dmg)
        shield = torch.zeros_like(hit_v)
        if self.builds:
            dmg = dmg * self.dmg_taken
            shield = self.unstoppable(hit_v)
            dmg = torch.where(shield, 0.0, dmg)
        s['stagger'] = (s['stagger'] - dmg).clamp(min=0)
        s['staggered'] = was | (s['stagger'] <= 0)
        resist = c.base_resist + c.zone_resist * self.in_arc()
        if self.has_asher:
            resist = resist + self.asher_kbr()
        scale = torch.where(s['staggered'], c.stag_kb, 0.0 if light else 1 / (1 + resist / 100))
        push = kb_v * (scale * torch.where(shield, 0.0, 1.0))[..., None]
        dist = push.norm(dim=-1)
        knocked = hit_v & (dist > 1)
        speed = torch.where(s['staggered'], c.stag_speed, c.knock_speed)
        s['kv'] = torch.where(knocked[..., None], push * (speed / dist.clamp(min=1.0))[..., None], s['kv'])
        s['kt'] = torch.where(knocked, dist / speed, s['kt'])
        s['kt_last'] = torch.where(knocked, torch.zeros_like(s['kt_last']), s['kt_last'])
        stun = torch.maximum(s['stun'], (dist / speed * (c.stun_share if stun_share is None else stun_share)).clamp(min=c.min_stun if min_stun is None else min_stun))
        s['stun'] = torch.where(knocked, stun, s['stun'])
        if light:
            s['slow'] = torch.where(hit_v, c.light_slow_time, s['slow'])
        s['regen_t'] = torch.where(hit_v, torch.maximum(s['regen_t'], torch.as_tensor(wait, device=self.device)), s['regen_t'])

    def ko_assists(self, ko):
        s = self.s
        att = self.foes.expand(self.n, -1, -1)
        helped = ko[..., None] & (s['ka'] < KO_ASSIST_WINDOW) & (att != s['hitby'][..., None])
        out = torch.zeros(self.n, self.P, device=self.device).scatter_add(1, att.flatten(1), helped.float().flatten(1))
        setup = helped & (s['ka'] < KO_SETUP_WINDOW)
        if hasattr(self, 'count'):
            self.count['ko_setup'] = self.count.get('ko_setup', 0.0) + torch.zeros_like(out).scatter_add(1, att.flatten(1), setup.float().flatten(1))
        s['ka'] = torch.where(ko[..., None], 99.0, s['ka'])
        return out

    def _overlap(self, rel, target_r):
        rel, way = (rel[:, :, None], self.s['adir'][:, :, :, None])
        along = torch.maximum(torch.minimum((rel * way).sum(-1), self.reach[..., None]), self.p['start'][..., None])
        gap = (rel - way * along[..., None]).norm(dim=-1)
        tr = target_r if isinstance(target_r, float) else target_r[:, :, None]
        inside = gap < self.radius[..., None] + tr
        if self.box_on:
            across = torch.stack([-way[..., 1], way[..., 0]], -1)
            side = (rel * across).sum(-1)
            side = torch.maximum(torch.minimum(side, self.radius[..., None]), -self.radius[..., None])
            near = (rel - way * along[..., None] - across * side[..., None]).norm(dim=-1)
            inside = torch.where(self.p['box'][..., None], near < tr, inside)
        return inside

    def _sized(self, arc):
        return (arc[0] * self.grow[..., None], arc[1]) if self.builds else arc

    def _arc(self, rel, target_r, arc):
        c, d = (self.c, self.s['sdir'][:, :, None])
        rel = rel + d * c.sp_back
        dist = rel.norm(dim=-1).clamp(min=1.0)
        angle = torch.acos(((rel * d).sum(-1) / dist).clamp(-1, 1))
        return (dist < arc[0] + target_r) & (angle < math.radians(arc[1] / 2) + torch.atan(target_r / dist))

    def _lean(self, rel, arc):
        d = self.s['sdir'][:, :, None]
        angle = torch.atan2(d[..., 0] * rel[..., 1] - d[..., 1] * rel[..., 0], (d * rel).sum(-1))
        turn = (angle / 1.5).clamp(-math.radians(arc[1] / 3), math.radians(arc[1] / 3))
        co, si = (turn.cos(), turn.sin())
        return torch.stack([d[..., 0] * co - d[..., 1] * si, d[..., 0] * si + d[..., 1] * co], -1)

    def _bounce(self, v, normal):
        refl = v - 2 * (v * normal).sum(-1, keepdim=True) * normal
        sp = refl.norm(dim=-1, keepdim=True)
        return refl * (sp.clamp(self.c.bounce_min, self.c.core_cap) / sp.clamp(min=0.001))

    def _walls(self, p, r, lim_x, lim_y, diag):
        c = self.c
        q, sg = (p.abs(), torch.where(p >= 0, 1.0, -1.0))
        x, y = q.unbind(-1)
        pocket = x > c.mouth_x
        over_x = x - (lim_x - r)
        over_y = y - torch.where(pocket, c.goal_half - r, lim_y - r)
        over_d = torch.where(pocket, -1.0, (x + y - diag) / math.sqrt(2) + r)
        worst, which = torch.stack([over_x, over_y, over_d], -1).max(-1)
        h = math.sqrt(0.5)
        normal = torch.tensor([[1.0, 0.0], [0.0, 1.0], [h, h]], device=self.device)[which]
        shift = over_d.clamp(min=0) * h
        fixed = torch.stack([x - over_x.clamp(min=0) - shift, y - over_y.clamp(min=0) - shift], -1)
        return (fixed * sg, normal * sg, worst > 0, which)
