import math
import torch
from .build import soft_speed
from .strikers import IDS
SLOTS, PILLARS = (8, 5)
LOG_LIFE, LOG_WAIT, LOG_YANK, LOG_SPEED, LOG_BRAKE, LOG_AHEAD = (2.5, 0.4, 0.25, 1600.0, 2.5, 75.0)
LOG_HALF, LOG_R, YANK = (100.0, 30.0, 0.4)
THORN_LIFE, THORN_SPEED, THORN_R, THORN_AHEAD, THORN_STEP, THORN_FIRST = (0.47, 1800.0, 20.0, 50.0, 5.0, -17.5)
THORN_FILES_FIRST, THORN_FILES_STEP = (-THORN_FIRST, -THORN_STEP)
BLOCK_LIFE, BLOCK_SPEED, BLOCK_R, BLOCK_STEP, BLOCK_FIRST, BLOCK_BACK = (0.4, 1000.0, 50.0, 12.5, -25.0, 75.0)
PILLAR_LIFE, PILLAR_R, PILLAR_CORE_R, PILLAR_BOUNCE = (2.5, 60.0, 75.0, 0.5)
PILLAR_HOLD, PILLAR_THROW, PILLAR_MIN, PILLAR_SHOVE = (0.1, 1.5, 25.0, 30.0)
WALL_FAST = 300.0
JUG_REACH, JUG_BACK, JUG_LOW, JUG_FROM, JUG_TO, JUG_MOVED = (250.0, 800.0, 0.35, 500.0, 900.0, 800.0)
ROCKET_HOME_COS = 0.7071
BLOCK_SEES, BLOCK_SEES_HALF = ((10.0, 90.0), 70.0)
BLOCK_CLEAR = 75.0
BLOCK_SHORTER = 0.6
WARP_MIN, WARP_MAX, WARP_SEEK, WARP_SPEED, WARP_R = (5.0, 400.0, 402.5, 3000.0, 30.0)
SLAM_TOUCH, SLAM_R, SLAM_CORE_R, SLAM_STUN, SLAM_FREEZE, SLAM_LOCK = (110.0, 200.0, 220.0, 0.5, 0.25, 0.25)
KAI_AHEAD = 20.0
BLAST_N, BLAST_GAP, BLAST_SPEED, BLAST_LIFE, BLAST_R = (5, 0.125, 1725.0, 0.375, 25.0)
BIG, BIG_SPEED, BIG_LIFE, BIG_R = (5, 2250.0, 0.5, 80.0)
BIG_WALL_AHEAD, BIG_WALL_R = (20.0, 50.0)
BIG_NEAR, BIG_AREA = (100.0, 200.0)
RUN_TIME, RUN_HASTE, RUN_STACKS = (4.0, 0.35, 2)
CLEAVE_R, CLEAVE_SWEET, CLEAVE_SOUR, CLEAVE_SOUR_CORE = (300.0, 0.6, 0.333, 0.667)
BRAWL_TIME, BRAWL_SIZE, BRAWL_CUT = (3.5, 0.375, 1.0)
XSTRIKE_R, XSTRIKE_ACTIVE, XSTRIKE_MIN_STUN = (157.5, 0.1, 0.0)
MISSILE_SLOT, MISSILE_LOW, MISSILE_HIGH, MISSILE_LOW_T, MISSILE_LIFE, MISSILE_R = (0, 400.0, 2600.0, 0.35, 0.775, 45.0)
MISSILE_LOW_MUL, MISSILE_LOW_CORE = (0.5, 0.75)
JUG_TURN, JUG_BOX, JUG_WALL_AHEAD, JUG_WALL_R = (120.0, (70.0, 50.0), 25.0, 30.0)
JUG_WALL_BOX = (30.0, 30.0)
JUG_TURN_RAD = math.radians(JUG_TURN)
ROCKET_SLOT, ROCKET_TIME, ROCKET_MIN, ROCKET_MAX = (1, 1.0, 5.0, 1300.0)
ROCKET_SWEET, ROCKET_R, ROCKET_SOUR, ROCKET_SOUR_CORE = (250.0, 500.0, 0.6, 0.75)
ROCKET_IN_ARENA = True
SMACK_REACH, SMACK_HALF, SMACK_SWEET_R = (450.0, 40.0, 115.0)
SMACK_SOUR, SMACK_SOUR_CORE = (0.55, 0.775)
WHIP_TIME, WHIP_HASTE, WHIP_RECAST_AT = (2.25, 0.35, 0.5)
RECAST_CHANNEL, RECAST_LIFE, RECAST_R = (0.15, 0.15, 237.5)
LASSO_SLOT, LASSO_AHEAD, LASSO_SPEED, LASSO_LIFE = (0, 20.0, 2000.0, 2.25)
LASSO_FORM_T, LASSO_DECEL, LASSO_MIN, LASSO_SLOW, LASSO_LINGER = (0.19125, 4.25, 10.0, 100.0, 1.5)
LASSO_R, LASSO_SPHERE, LASSO_EARLY = (80.0, 60.0, 0.7)
LASSO_WALL_LINGERS = False
LASSO_SPEED_FIRST = False
RAY_REACH, RAY_HALF = (700.0, 75.0)
RAY_BUFF_TIME, RAY_DEBUFF_TIME = (2.0, 2.0)
RAY_POWER, RAY_SIZE = (70.0, 0.5)
NERF_POWER, NERF_SIZE, NERF_SLOW = (0.3, 0.7, 0.2)
CORE_SLOW_REDUCTION = 0.25 * (1 - 1 / 5)
HASTE_RANGE, HASTE_TIME = (700.0, 2.5)
HASTE_STEPS = ((0.5, 0.6), (1.0, 0.45), (1.5, 0.27), (2.5, 0.15))
SWARM_SLOT, SWARM_SPEED, SWARM_RECAST, SWARM_LATE = (0, 850.0, 0.25, 0.25)
SWARM_GROW, SWARM_AUTO, SWARM_BASE_R, SWARM_MIN_SCALE, SWARM_MAX_MULT = (1.25, 1.75, 50.0, 1.5, 2.2)
SWARM_LIFE = (1.0, 1.75)
SWARM_GAP, SWARM_UNDER, SWARM_UNDER_CORE, SWARM_REPEAT, SWARM_TURN = (0.15, 0.67, 0.835, 0.5, math.radians(60.0))
ERA_ORB_INITIAL_SIZE = 1.0
ERA_ORB_SURVIVES_KO = True
ERA_ORB_SURVIVES_GOAL = False
ERA_RAY_HITS_INSIDE_AT_SPAWN = True
ERA_ORB_HITS_INSIDE_AT_SHOT = True
ERA_HELPED_ALLY_XP = True
ARROW_SLOT, SHIELD_SLOT = (0, 1)
BEAM_R, BEAM_BEHIND = (350.0, 50.0)
BEAM_HALF, BEAM_SWEET_HALF, BEAM_FAN = (math.radians(30.0), math.radians(7.5), math.radians(30.0))
BEAM_SOUR, BEAM_SOUR_CORE = (0.6, 0.8)
BEAM_SLOW = 1.3
BEAM_MARK, DASH_MARK = (0.5, 0.1)
SHIELD_LIFE, SHIELD_AHEAD, SHIELD_SCALE = (0.6, 40.0, 0.2)
SHIELD_CHAR_REL, SHIELD_CORE_REL = (-85.0, 150.0)
RING_IN, RING_OUT, RING_HALF = (357.5, 420.6, math.radians(72.0))
CORE_RING_SCALE = ((1.0, 1.1), (1.1, 1.35))
SHIELD_DMG, SHIELD_CORE = ((40.0, 0.2), (318.5, 0.25))
SHIELD_TIMEOUT, SHIELD_CORE_TIMEOUT = (0.4, (0.4, 0.15))
PUSH_FAR, PUSH_NEAR_V, PUSH_NEAR = (600.0, 1200.0, 50.0)
BARRIER_CORE_NO_DIRECTION = 'zero'
DASH_BOX_AT, DASH_BOX_HALF, DASH_BOX_SIDE, DASH_AOE, DASH_CORE_DELAY = (25.0, 70.0, 90.0, 1.2, 0.1)
BUFF_TIME, BUFF_DR, BUFF_KBR, BUFF_CD = (5.0, 0.25, 75.0, 0.8)
ASHER_BUFF_CD_SLOT = 0
ARROW_DELAY, ARROW_AHEAD, ARROW_SPEED, ARROW_LIFE = (0.3, 10.0, 1400.0, 0.55)
ARROW_DELAY_LEFT = 0.4 - ARROW_DELAY
BAR_SPEED, BAR_LIFE, REPEAT_PLAYERS, REPEAT_CORE, REPEAT_DAMAGE = (200.0, 1.9, 0.4, 0.15, 0.5)
ARROW_CAP, ARROW_SPLIT, ARROW_CHECK = (7, math.radians(45.0), 250.0)
ARROW_DMG, ARROW_CORE = ((100.0, 0.5), (793.0, 0.39))
ARROW_HALF, ARROW_BACK, ARROW_R = (130.0, 35.0, 20.0)
ARROW_BAR_HALF, ARROW_BAR_BACK, ARROW_BAR_R = (217.0, 217.0, 25.0)
ARROW_STOPPED_BY_OUTER_WALLS = False
ARROW_WALL_R = 20.0
ASHER_STUN_CANCELS_LAUNCH = False
BOOM_SLOT, BOOM_SPEED, BOOM_LIFE, BOOM_R = (0, 2200.0, 0.25, 80.0)
BOOM_LATER = 0.5
BOOM_SLOW, BOOM_SLOW_TIME = (0.35, 1.0)
BOOM_TIE_ORDER = 'core'
FLOW_STACKS, FLOW_STEP, FLOW_HASTE, FLOW_TIME, FLOW_TICK, FLOW_ADD, FLOW_END = (80.0, 3.0, 0.003, 2.25, 0.5, 2.25, 0.001)
FLOW_EXTENDS_ON = 'all'
BD_FIRST, BD_GAP, BD_PULSES, BD_R, BD_LIFE, BD_STUN, BD_MIN_STUN = (0.75, 0.25, 5, 237.5, 0.1, 0.5, 0.0)
BD_SIZE_SCALES = True
OCTAVIA_DEADEYE = False
SHOT_N, BOLT_SLOT = (5, 5)
SHOT_ROOT, SHOT_FIRE = (0.35, 0.15)
SHOT_SPEED, SHOT_LIFE, SHOT_R, SHOT_BACK = (1800.0, 0.15, 20.0, 15.5)
SHOT_ANGLES = (0.0, 5.0, 10.9, -5.0, -10.9)
SHOT_FWD = (255.0, 246.4, 242.6, 246.4, 242.6)
SHOT_LAT = (0.0, 44.35, 83.4, -44.35, -83.4)
SHOT_MUL, SHOT_CORE_MUL = (0.5, 0.75)
SHOTGUN_X_SCALE = 1.15
SHOT_LONG_R, SHOT_SMALL_R, SHOT_BODY_R = (27.5, 15.0, 75.0)
SHOT_LONG = (((-45.0, 0.0), (255.0, 0.0)), ((-53.0, 20.0), (246.0, 46.0)), ((-53.0, -20.0), (246.0, -46.0)), ((-52.0, 34.0), (243.0, 86.0)), ((-52.0, -34.0), (243.0, -86.0)))
SHOT_SMALL = ((232.0, 29.0), (232.0, -29.0), (232.0, 87.0), (232.0, -87.0))
SHOT_MAX, SHOT_GAP, SHOT_RECHARGE = (2.0, 1.0, 9.0)
DREKAR_CHARGES_REFILL_ON_RESET = True
DREKAR_PRIMETIME_CHARGE = True
SHOT_BULLETS_FIRST = True
SHOT_PUSH_DIR = 'cast'
DREKAR_TIE_ORDER = 'core'
CLOAK_TIME, CLOAK_HASTE, CLOAK_GRACE, AMP_PLAYER, AMP_CORE = (1.25, 0.4, 0.25, 0.25, 0.125)
BOLT_AHEAD, BOLT_SPEED, BOLT_LIFE, BOLT_R, BOLT_BACK = (150.0, 2000.0, 0.4, 85.0, 95.0)
BOLT_SLOW, BOLT_SLOW_TIME = (0.25, 2.5)
AREA_R, AREA_LIFE, BURN_TICK, BURN_BASE, BURN_RATIO, BURN_FLOOR = (112.5, 2.5, 0.25, 20.0, 0.1, 0.001)
DREKAR_BURN_STAGGERS = False
BOLT_DISC_ON_CORE = True
DREKAR_AMP_ON_SPAWNED = True
DREKAR_DEADEYE = False
POP_SLOT, TURRET_SLOT, CANNON_SLOTS = (0, 4, (1, 2, 3))
POP_SPEED, POP_LIFE, POP_R, POP_MIN_SCALE, POP_MAX_SCALE = (1225.0, 0.735, 60.0, 1.25, 3.0)
POP_RECAST_AT, POP_BURST_LIFE = (0.2, 0.1)
POP_WALL_R = 5.0 * 1.2188
AIMI_RECAST_IGNORES_STUN = True
POP_BURSTS_ON_OUTER_WALL = True
SWIPE_MIN, SWIPE_MAX, SWIPE_BEHIND = (5.0, 600.0, 75.0)
SWIPE_R, SWIPE_BODY_R, SWIPE_BODY_AT = (40.0, 50.0, 60.0)
SWIPE_LONG = ((-6.0, 164.0, 0.0, 168.9), (-52.0, 155.0, -11.5, 176.3), (57.0, 151.0, 11.5, 176.3), (-96.0, 129.0, -23.0, 183.6), (94.0, 130.0, 23.0, 183.6))
SWIPE_ENDS = (((246.0, -190.0), (304.0, -24.0)), ((293.0, -101.0), (291.0, 75.0)), ((304.0, 8.0), (247.0, 191.0)))
AIMI_BLINK_RANGE_SCALES = True
CANNON_BEHIND, TURRET_LIFE, CANNON_EVERY = (250.0, 2.1, 0.4)
CANNON_SPEED, CANNON_LIFE, CANNON_HALF_LEN, CANNON_HALF_W = (1750.0, 0.85, 55.0, 28.75)
CANNON_STUN_SHARE = 0.0
CANNON_STOPPED_BY_OUTER_WALLS = False
AIMI_CREATION_TIME_SCALES_TURRET = False
AIMI_KO_CLEARS = False
AIMI_TIE_ORDER = 'core'
AIMI_DEADEYE = False
INF = float('inf')

def sweep(p0, d, length, c, r):
    f = p0 - c
    b = (f * d).sum(-1)
    cc = (f * f).sum(-1) - r * r
    disc = b * b - cc
    t = -b - disc.clamp(min=0).sqrt()
    return torch.where(cc <= 0, 0.0, torch.where((disc >= 0) & (t >= 0) & (t <= length), t, INF))

def fan(first, step, count, device):
    a = torch.deg2rad(first + step * torch.arange(count, device=device, dtype=torch.float32))
    return (a.cos(), a.sin())

def turned(d, cs):
    c, s = cs
    x, y = (d[..., :1], d[..., 1:])
    return torch.stack([x * c - y * s, x * s + y * c], -1)

class Kits:

    def k(self, name, default):
        km = getattr(self, 'km', None)
        return km[name][..., None] if km is not None and name in km else default

    def thorns(self):
        return self.thorn_fan_game if getattr(self, 'thorn_fan_files', False) else self.thorn_fan

    def kit_state(self):
        z = lambda *s: torch.zeros(self.n, self.P, *s, device=self.device)
        self.thorn_fan = fan(THORN_FIRST, THORN_STEP, 7, self.device)
        self.thorn_fan_game = fan(THORN_FILES_FIRST, THORN_FILES_STEP, 7, self.device)
        self.block_fan = fan(BLOCK_FIRST, BLOCK_STEP, 5, self.device)
        return dict(fly=z(SLOTS, 2), flyd=z(SLOTS, 2), flyv=z(SLOTS), flyt=z(SLOTS), pil=z(PILLARS, 2), pilt=z(PILLARS), pin_t=z(PILLARS), pin_at=z(PILLARS, 2), pin_since=torch.zeros(self.n, device=self.device), met=z(SLOTS).bool(), sp_opp=z(self.T).bool(), aim_at=z().long(), far=z(), lock=z(), org=z(4, 2), shots=z(), shot_e=z(), run_t=z(), run_n=z(), x_brawl=z(), x_cd=z(), x_xs=z().bool(), w_t=z(), w_used=z().bool(), rb_t=z(), l_age=z(), l_stop=z().bool(), e_buff=z(), e_nerf=z(), th_t=z(), th_amp=z(), e_got=z(self.P).bool(), e_ray_at=z(2), e_core_slow=torch.zeros(self.n, device=self.device), e_core_new=torch.zeros(self.n, dtype=torch.bool, device=self.device), e_orb=z(), e_age=z(), e_alpha=z(), e_full=z().bool(), e_shoot=z().bool(), e_run=z().bool(), e_acc=z(), e_in=z(self.T).bool(), e_in_c=z().bool(), e_seen=z(self.T).bool(), e_seen_c=z().bool(), e_sig=z(), a_bh=z(self.T).bool(), a_bhc=z().bool(), a_mb=z(self.T), a_mbc=z(), a_md=z(self.T), a_strong=z().bool(), a_bump=z(2), a_in=z(self.T).bool(), a_inc=z().bool(), a_to=z(self.T), a_toc=z(), a_by=z().bool(), a_dash=z().bool(), a_core_t=z(), a_q=z().bool(), a_qdir=z(2), a_buff=z(), a_lc=z().bool(), a_bar=z().bool(), a_n=z(), a_seen=z(self.T).bool(), a_seenc=z().bool(), a_inp=z(self.T).bool(), a_inpc=z().bool(), a_ap=z(), a_ac=z(), o_slow=z(), o_n=z(), o_seen=z(self.T).bool(), o_seenc=z().bool(), o_fs=z().bool(), o_rem=z(), o_stk=z(), o_acc=z(), o_bd=z().bool(), o_bd_t=z(), o_bd_n=z(), o_pv_t=z(), o_pv_at=z(2), o_pv_seen=z(self.T).bool(), o_pv_seenc=z().bool(), d_used=z(), d_ct=z(), d_cl=z(), d_gr=z(), d_amp=z(), d_seen_f=z(self.T).bool(), d_seen_c=z().bool(), d_bs_f=z(self.T).bool(), d_bs_c=z().bool(), d_don_f=z(self.T).bool(), d_don_c=z().bool(), d_dt=z(), d_slow=z(), d_burn=z(), d_bacc=z(), d_bdmg=z(), ai_bt=z(), ai_at=z(2), ai_r=z(), ai_seen=z(self.T).bool(), ai_seenc=z().bool(), ai_tn=z())

    def _launch(self, who, slots, pos, d, speed, life):
        s, w = (self.s, who[..., None])
        for k, v in (('fly', pos), ('flyd', d)):
            s[k] = torch.cat([s[k][:, :, :slots.start], torch.where(w[..., None], v, s[k][:, :, slots]), s[k][:, :, slots.stop:]], 2)
        for k, v in (('flyv', speed), ('flyt', life)):
            s[k] = torch.cat([s[k][:, :, :slots.start], torch.where(w, v, s[k][:, :, slots]), s[k][:, :, slots.stop:]], 2)

    def kit_cast(self, onehot, aim, far):
        s = self.s
        s['far'] = torch.where(onehot[..., 2], far, s['far'])
        self._launch(onehot[..., 1] & self.is_dubu, slice(0, 1), (s['pos'] + aim * LOG_AHEAD)[:, :, None], aim[:, :, None], 0.0, self.k('log_life', LOG_LIFE))
        if self.has_kai:
            blast, run = (onehot[..., 1] & self.is_kai, onehot[..., 2] & self.is_kai)
            s['shots'] = torch.where(blast, float(BLAST_N), s['shots'])
            s['shot_e'] = torch.where(blast, 0.0, s['shot_e'])
            s['run_n'] = torch.where(run, torch.where(s['run_t'] > 0.0001, (s['run_n'] + 1).clamp(max=RUN_STACKS), 1.0), s['run_n'])
            s['run_t'] = torch.where(run, RUN_TIME, s['run_t'])

    def run_speed(self):
        haste, amp = (self.haste, self.km['run_amp']) if self.builds and hasattr(self, 'haste') else (0.0, 1.0)
        return soft_speed(self.tables['speed'][self.who] * (1 + haste + RUN_HASTE * self.s['run_n'] * amp))

    def _put(self, where, pos, d, speed, life):
        s, w = (self.s, where[..., None])
        s['fly'] = torch.where(w, pos[:, :, None], s['fly'])
        s['flyd'] = torch.where(w, d[:, :, None], s['flyd'])
        s['flyv'] = torch.where(where, speed, s['flyv'])
        s['flyt'] = torch.where(where, life, s['flyt'])

    def _wall_sweep(self, p0, d, length, r):
        c, best = (self.c, None)
        x, y, dx, dy = (p0[..., 0], p0[..., 1], d[..., 0], d[..., 1])
        h = math.sqrt(2)
        for a, b, lim in ((1, 0, c.half_x), (-1, 0, c.half_x), (0, 1, c.half_y), (0, -1, c.half_y), (1, 1, c.diag), (1, -1, c.diag), (-1, 1, c.diag), (-1, -1, c.diag)):
            lim = lim - r * (h if a and b else 1.0)
            now, along = (a * x + b * y, a * dx + b * dy)
            t = torch.where(now >= lim, 0.0, torch.where(along > 1e-09, (lim - now) / along.clamp(min=1e-09), INF))
            best = t if best is None else torch.minimum(best, t)
        return torch.where(best <= length, best.clamp(min=0), INF)

    def kai_tick(self, free, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        kai, slot = (self.is_kai, torch.arange(SLOTS, device=self.device))
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core_ok = ~blocked
        s['shots'] = torch.where(free & kai, s['shots'], 0.0)
        out = BLAST_N - s['shots']
        due = (s['shots'] > 0) & (out * BLAST_GAP <= s['shot_e'] + 0.0001)
        aim = s['adir'][:, :, 1]
        self._put(due[..., None] & (slot == out.long()[..., None]), s['pos'] + aim * KAI_AHEAD, aim, BLAST_SPEED, self.k('blast_life', BLAST_LIFE))
        s['shots'] = s['shots'] - due.float()
        s['shot_e'] = torch.where(s['shots'] > 0, s['shot_e'] + dt, 0.0)
        release = (s['sp'] > 0.0001) & (s['sp'] <= dt + 0.0001) & free & kai
        sd = s['sdir']
        at = s['pos'] + sd * KAI_AHEAD
        near = release[..., None] & ((foe_pos - at[:, :, None]).norm(dim=-1) < BIG_NEAR + foe_r)
        pb_foe = near & can
        pb_core = release & ((s['core'][:, None] - at).norm(dim=-1) < BIG_NEAR + c.core_r) & core_ok
        point = pb_foe.any(-1) | pb_core
        self._dodge(near & point[..., None], self.p['sp_damage'], self.p['sp_damage'])
        self._put((release & ~point)[..., None] & (slot == BIG), at, sd, BIG_SPEED, self.k('big_life', BIG_LIFE))
        alive = (s['flyt'] > 0.0001) & kai[..., None] & (slot <= BIG)
        big = slot == BIG
        p0, d = (s['fly'], s['flyd'])
        go = s['flyv'] * torch.minimum(s['flyt'], torch.full_like(s['flyt'], dt)) * alive
        reach = torch.where(big, BIG_R, BLAST_R)
        tf = sweep(p0[:, :, :, None], d[:, :, :, None], go[..., None], foe_pos[:, :, None], reach[:, None] + foe_r[:, :, None])
        tf = torch.where(alive[..., None], tf, INF)
        tc = torch.where(alive & core_ok[..., None], sweep(p0, d, go, s['core'][:, None, None], reach + c.core_r), INF)
        tw = torch.where(alive, self._wall_sweep(p0 + d * torch.where(big, BIG_WALL_AHEAD, 0.0)[:, None], d, go, torch.where(big, BIG_WALL_R, BLAST_R)), INF)
        first, who = torch.where(can[:, :, None], tf, INF).min(-1)
        stop = torch.minimum(torch.minimum(first, tc), tw)
        ends = alive & (stop < INF)
        hit_c = ends & (tc <= first) & (tc <= tw)
        hit_f = (ends & ~hit_c & (first <= tw))[..., None] & (torch.arange(T, device=self.device) == who[..., None])
        passed = (tf <= stop[..., None]) & alive[..., None]
        self._dodge((passed & ~big[:, None])[:, :, :BLAST_N].any(2), self.damage[..., 1], self.player_kb[..., 1])
        s['fly'] = torch.where(alive[..., None], p0 + d * torch.where(ends, stop, go)[..., None], p0)
        s['flyt'] = torch.where(alive, torch.where(ends, 0.0, (s['flyt'] - dt).clamp(min=0)), s['flyt'])
        s['flyt'] = torch.where(alive & (s['flyt'] <= 0.0001), 0.0, s['flyt'])
        boom = ends[..., BIG]
        e = s['fly'][:, :, BIG]
        rel = foe_pos - e[:, :, None]
        dist = rel.norm(dim=-1)
        area = boom[..., None] & (dist < BIG_AREA + foe_r)
        self._dodge(area, self.p['sp_damage'], self.p['sp_damage'])
        ex_foe = area & can
        rc = s['core'][:, None] - e
        dc = rc.norm(dim=-1)
        ex_core = boom & (dc < BIG_AREA + c.core_r) & core_ok
        fd = s['flyd'][:, :, BIG]
        away = torch.where((dist > 1)[..., None], rel / dist.clamp(min=1.0)[..., None], fd[:, :, None])
        core_away = torch.where((dc > 1)[..., None], rc / dc.clamp(min=1.0)[..., None], fd)
        s['run_t'] = (s['run_t'] - dt).clamp(min=0)
        s['run_n'] = torch.where(s['run_t'] > 0.0001, s['run_n'], 0.0)
        none = torch.zeros(n, P, dtype=torch.bool, device=self.device)
        core = torch.stack([hit_c[..., :BLAST_N].any(-1), none, ex_core | pb_core], -1)
        core_dir = torch.stack([aim, torch.zeros_like(aim), torch.where(pb_core[..., None], sd, core_away)], 2)
        foe = torch.stack([hit_f[:, :, :BLAST_N].any(2), none[..., None].expand(-1, -1, T), ex_foe | pb_foe], 2)
        foe_dir = torch.stack([aim[:, :, None].expand(-1, -1, T, -1), torch.zeros_like(rel), torch.where(pb_foe[..., None], sd[:, :, None], away)], 2)
        return dict(core=core, core_dir=core_dir, foe=foe, foe_dir=foe_dir)

    def x_brawling(self):
        return self.is_x & (self.s['x_brawl'] > 0.0001)

    def x_cast(self, onehot, special, cd0):
        s = self.s
        brawl = self.x_brawling()
        xs = onehot[..., 0] & brawl
        s['cd'] = torch.cat([torch.where(xs, cd0, s['cd'][..., 0])[..., None], s['cd'][..., 1:]], -1)
        s['x_cd'] = torch.where(xs, self.cooldown[..., 0] + self.p['late'][..., 0], s['x_cd'])
        s['act'] = torch.cat([torch.where(xs, XSTRIKE_ACTIVE, s['act'][..., 0])[..., None], s['act'][..., 1:]], -1)
        s['x_xs'] = torch.where(onehot[..., 0] & self.is_x, brawl, s['x_xs'])
        go = special & self.is_x
        s['x_brawl'] = torch.where(go, BRAWL_TIME, s['x_brawl'])
        s['x_cd'] = torch.where(go, (s['x_cd'] - BRAWL_CUT).clamp(min=0), s['x_cd'])

    def x_grow(self):
        base = self.grow if self.builds and hasattr(self, 'grow') else 1.0
        if self.has_era and (not self.builds):
            return (base + BRAWL_SIZE * self.x_brawling()) * self.era_scale()
        return base + BRAWL_SIZE * self.x_brawling()

    def x_body(self):
        p, x = (self.p, self.is_x)
        grow = self.x_grow()
        t = lambda k: self.tables[k][self.who]
        p['hit_r'] = torch.where(x, t('hit_r') * grow, p['hit_r'])
        p['walk_r'] = torch.where(x, t('walk_r') * grow, p['walk_r'])
        r0 = torch.where(self.s['x_xs'], XSTRIKE_R, t('radius')[..., 0]) * grow
        self.radius = p['radius'] = torch.cat([torch.where(x, r0, self.radius[..., 0])[..., None], self.radius[..., 1:]], -1)

    def x_tick(self, free, on, blocked):
        c, s, n, P, T = (self.c, self.s, self.n, self.P, self.T)
        x = self.is_x
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        cleave = on[..., 1] & free & x
        R = CLEAVE_R * self.x_grow()
        rel = foe_pos - s['pos'][:, :, None]
        dist = rel.norm(dim=-1)
        reached = cleave[..., None] & (dist < R[..., None] + foe_r) & ~s['hit_opp'][:, :, 1]
        self._dodge(reached, self.damage[..., 1], self.player_kb[..., 1])
        foe = reached & can
        sour = dist < CLEAVE_SWEET * R[..., None]
        aim = s['adir'][:, :, 1]
        away = torch.where((dist > 0.001)[..., None], rel / dist.clamp(min=0.001)[..., None], aim[:, :, None])
        rc = s['core'][:, None] - s['pos']
        dc = rc.norm(dim=-1)
        core = cleave & (dc < R + c.core_r) & ~s['hit_core'][..., 1] & ~blocked
        core_sour = dc < CLEAVE_SWEET * R
        core_away = torch.where((dc > 0.001)[..., None], rc / dc.clamp(min=0.001)[..., None], aim)
        s['x_brawl'] = (s['x_brawl'] - c.dt).clamp(min=0)
        s['x_cd'] = (s['x_cd'] - c.dt).clamp(min=0)
        none, z2 = (torch.zeros(n, P, dtype=torch.bool, device=self.device), torch.zeros_like(aim))
        noneT, zT = (none[..., None].expand(-1, -1, T), torch.zeros_like(rel))
        one, oneT = (torch.ones(n, P, device=self.device), torch.ones(n, P, T, device=self.device))
        return dict(core=torch.stack([core, none, none], -1), core_dir=torch.stack([core_away, z2, z2], 2), foe=torch.stack([foe, noneT, noneT], 2), foe_dir=torch.stack([away, zT, zT], 2), foe_mul=torch.stack([torch.where(sour, CLEAVE_SOUR, 1.0), oneT, oneT], 2), foe_light=torch.stack([sour, noneT, noneT], 2), core_mul=torch.stack([torch.where(core_sour, CLEAVE_SOUR_CORE, 1.0), one, one], -1), core_light=torch.stack([core_sour, none, none], -1))

    def luna_cast(self, onehot, special, reach):
        s, luna = (self.s, self.is_luna)
        jug = onehot[..., 2] & luna
        full = self.cooldown[..., 2] + self.windup[..., 2] + self.active_t[..., 2]
        s['cd'] = torch.cat([s['cd'][..., :2], torch.where(jug, full, s['cd'][..., 2])[..., None]], -1)
        self.jug_start(jug)
        go = (special & luna)[..., None] & (torch.arange(SLOTS, device=self.device) == ROCKET_SLOT)
        aim = s['sdir']
        if ROCKET_IN_ARENA:
            reach = torch.minimum(reach, self._wall_sweep(s['pos'], aim, reach, 0.0))
        self._put(go, s['pos'] + aim * reach[..., None], aim, 0.0, ROCKET_TIME)

    def luna_steer(self, move, dashing):
        s = self.s
        d = s['adir'][:, :, 2]
        want = move.norm(dim=-1)
        steer = dashing & self.is_luna & (want > 0.1)
        angle = torch.atan2(d[..., 0] * move[..., 1] - d[..., 1] * move[..., 0], (d * move).sum(-1))
        turn = angle.clamp(-JUG_TURN_RAD * self.c.dt, JUG_TURN_RAD * self.c.dt)
        co, si = (turn.cos(), turn.sin())
        new = torch.stack([d[..., 0] * co - d[..., 1] * si, d[..., 0] * si + d[..., 1] * co], -1)
        s['adir'] = torch.cat([s['adir'][:, :, :2], torch.where(steer[..., None], new, d)[:, :, None]], 2)

    def jugg_outer_wall(self, pos, hd):
        c = self.c
        across = torch.stack([-hd[..., 1], hd[..., 0]], -1)
        half = JUG_WALL_BOX[1]
        out = torch.zeros(pos.shape[:-1], dtype=torch.bool, device=pos.device)
        for a in (JUG_WALL_AHEAD - JUG_WALL_BOX[0], JUG_WALL_AHEAD + JUG_WALL_BOX[0]):
            for b in (-half, half):
                out = out | self._walls(pos + hd * a + across * b, 0.0, c.walk_x, c.walk_y, c.walk_diag)[2]
        return out

    def luna_end(self):
        s = self.s
        over = self.is_luna & (s['act'][..., 2] <= 0.0001)
        s['cd'] = torch.cat([s['cd'][..., :2], torch.where(over, torch.minimum(s['cd'][..., 2], self.cooldown[..., 2]), s['cd'][..., 2])[..., None]], -1)
        self.jug_judge(over)

    def jug_start(self, jug):
        s, z = (self.s, torch.zeros(self.n, self.P, device=self.device))
        if not hasattr(self, 'jug_on'):
            self.jug_on = self.jug_hit = self.jug_cut = torch.zeros(self.n, self.P, dtype=torch.bool, device=self.device)
            self.jug_x0, self.jug_core0, self.jug_frac0, self.jug_en0, self.jug_corex0 = (z, z, z, z, z)
        if not jug.any():
            return
        g = self.side[:, 0]
        put = lambda old, v: torch.where(jug, v, old)
        self.jug_x0 = put(self.jug_x0, s['pos'][..., 0] * g)
        self.jug_core0 = put(self.jug_core0, (s['core'][:, None] - s['pos']).norm(dim=-1))
        self.jug_frac0 = put(self.jug_frac0, s['stagger'] / self.p['stagger'])
        self.jug_en0 = put(self.jug_en0, self.jug_nearest())
        self.jug_corex0 = put(self.jug_corex0, s['core'][:, None, 0] * g)
        self.jug_on, self.jug_hit, self.jug_cut = (self.jug_on | jug, self.jug_hit & ~jug, self.jug_cut & ~jug)

    def jug_nearest(self):
        s = self.s
        d = (s['pos'][:, self.foes] - s['pos'][:, :, None]).norm(dim=-1)
        return torch.where(s['dead'][:, self.foes] <= 0, d, 1000000.0).min(-1).values

    def jug_judge(self, over):
        if not hasattr(self, 'jug_on'):
            return
        s = self.s
        ended = self.jug_on & over
        if not ended.any():
            return
        g = self.side[:, 0]
        cut = self.jug_cut | (s['stun'] > 0) | (s['dead'] > 0)
        judged = ended & ~self.jug_hit & ~cut
        x1, d1 = (s['pos'][..., 0] * g, (s['core'][:, None] - s['pos']).norm(dim=-1))
        reach = d1 <= JUG_REACH
        defend = (self.jug_corex0 < 0) & (self.jug_x0 - x1 >= JUG_BACK) & (x1 < self.jug_corex0)
        escape = (self.jug_frac0 <= JUG_LOW) & (self.jug_en0 <= JUG_FROM) & (self.jug_nearest() >= JUG_TO)
        move = self.jug_core0 - d1 >= JUG_MOVED
        nothing = judged & ~(reach | defend | escape | move)
        self.count['jugg_nopurpose'] = self.count.get('jugg_nopurpose', 0.0) + nothing.float()
        self.jug_on = self.jug_on & ~ended

    def luna_knocked(self, hit_v):
        s = self.s
        a = s['act'][..., 2]
        ends = hit_v & self.is_luna & (a > 0.0001) & (a <= self.active_t[..., 2] + 0.0001)
        s['act'] = torch.cat([s['act'][..., :2], torch.where(ends, 0.0, a)[..., None]], -1)
        if hasattr(self, 'jug_on'):
            self.jug_cut = self.jug_cut | ends

    def luna_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        luna, slot = (self.is_luna, torch.arange(SLOTS, device=self.device))
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core_ok = ~blocked
        none, noneT = (torch.zeros(n, P, dtype=torch.bool, device=self.device), torch.zeros(n, P, T, dtype=torch.bool, device=self.device))
        one, oneT = (torch.ones(n, P, device=self.device), torch.ones(n, P, T, device=self.device))
        life = self.k('missile_life', MISSILE_LIFE)
        release = (s['act'][..., 1] > 0.0001) & (s['act'][..., 1] <= dt + 0.0001) & free & luna
        aim = s['adir'][:, :, 1]
        self._put(release[..., None] & (slot == MISSILE_SLOT), s['pos'], aim, MISSILE_LOW, life)
        life = life[..., 0] if torch.is_tensor(life) else life
        m_alive = (s['flyt'][..., MISSILE_SLOT] > 0.0001) & luna
        age = life - s['flyt'][..., MISSILE_SLOT]
        tt = torch.minimum(s['flyt'][..., MISSILE_SLOT], torch.full_like(age, dt))
        slow = (MISSILE_LOW_T - age).clamp(min=0)
        slow = torch.minimum(slow, tt)
        low_go = MISSILE_LOW * slow
        go = (low_go + MISSILE_HIGH * (tt - slow)) * m_alive
        p0, d = (s['fly'][:, :, MISSILE_SLOT], s['flyd'][:, :, MISSILE_SLOT])
        reach = torch.where(m_alive[..., None], sweep(p0[:, :, None], d[:, :, None], go[..., None], foe_pos, MISSILE_R + foe_r), INF)
        tf = torch.where(can, reach, INF)
        tc = torch.where(m_alive & core_ok, sweep(p0, d, go, s['core'][:, None], MISSILE_R + c.core_r), INF)
        tw = torch.where(m_alive, self._wall_sweep(p0, d, go, MISSILE_R), INF)
        first, who = tf.min(-1)
        stop = torch.minimum(torch.minimum(first, tc), tw)
        ends = m_alive & (stop < INF)
        m_core = ends & (tc <= first) & (tc <= tw)
        m_foe = (ends & ~m_core & (first <= tw))[..., None] & (torch.arange(T, device=self.device) == who[..., None])
        self._dodge((reach <= stop[..., None]) & (reach < INF), self.damage[..., 1], self.player_kb[..., 1])
        m_low = stop < low_go
        s['fly'] = torch.cat([s['fly'][:, :, :MISSILE_SLOT], torch.where(m_alive[..., None], p0 + d * torch.where(ends, stop, go)[..., None], p0)[:, :, None], s['fly'][:, :, MISSILE_SLOT + 1:]], 2)
        mt = torch.where(m_alive, torch.where(ends, 0.0, (s['flyt'][..., MISSILE_SLOT] - dt).clamp(min=0)), s['flyt'][..., MISSILE_SLOT])
        mt = torch.where(m_alive & (mt <= 0.0001), 0.0, mt)
        s['flyv'] = torch.cat([s['flyv'][..., :MISSILE_SLOT], torch.where(m_alive & (age + tt > MISSILE_LOW_T - 1e-06), MISSILE_HIGH, s['flyv'][..., MISSILE_SLOT])[..., None], s['flyv'][..., MISSILE_SLOT + 1:]], -1)
        dash = on[..., 2] & free & luna
        hd = s['adir'][:, :, 2]
        across = torch.stack([-hd[..., 1], hd[..., 0]], -1)

        def gap(rel):
            al = (rel * hd[:, :, None]).sum(-1).clamp(0.0, JUG_BOX[0])
            sd = (rel * across[:, :, None]).sum(-1).clamp(-JUG_BOX[1], JUG_BOX[1])
            return (rel - hd[:, :, None] * al[..., None] - across[:, :, None] * sd[..., None]).norm(dim=-1)
        touch_f = dash[..., None] & (gap(foe_pos - s['pos'][:, :, None]) < foe_r)
        self._dodge(touch_f, self.damage[..., 2], self.player_kb[..., 2])
        touch_f = touch_f & can
        j_core = dash & core_ok & (gap((s['core'][:, None] - s['pos'])[:, :, None])[..., 0] < c.core_r)
        near = torch.where(touch_f, (foe_pos - s['pos'][:, :, None]).norm(dim=-1), INF)
        j_foe = touch_f & ~j_core[..., None] & (torch.arange(T, device=self.device) == near.argmin(-1)[..., None])
        from .arenas import distance
        dd, _ = distance((s['pos'] + hd * JUG_WALL_AHEAD)[:, :, None], self.arena.sol[s['map']][:, None])
        wall = dash & (dd.min(-1).values < JUG_WALL_R)
        if getattr(self, 'jugg_wall_stop', False):
            wall = wall | dash & self.jugg_outer_wall(s['pos'], hd)
        stop_dash = j_core | j_foe.any(-1) | wall
        if hasattr(self, 'jug_on'):
            self.jug_hit = self.jug_hit | (j_core | j_foe.any(-1))
        s['act'] = torch.cat([s['act'][..., :2], torch.where(stop_dash, 0.0, s['act'][..., 2])[..., None]], -1)
        r_alive = (s['flyt'][..., ROCKET_SLOT] > 0.0001) & luna
        boom = r_alive & (s['flyt'][..., ROCKET_SLOT] <= dt + 0.0001)
        e = s['fly'][:, :, ROCKET_SLOT]
        rel = foe_pos - e[:, :, None]
        dist = rel.norm(dim=-1)
        sweet = dist < ROCKET_SWEET + foe_r
        area = boom[..., None] & (dist < ROCKET_R + foe_r)
        self._dodge(area, self.p['sp_damage'], self.p['sp_damage'])
        r_foe = area & can
        rc = s['core'][:, None] - e
        dc = rc.norm(dim=-1)
        r_core = boom & (dc < ROCKET_R + c.core_r) & core_ok
        core_sweet = dc < ROCKET_SWEET + c.core_r
        fd = s['flyd'][:, :, ROCKET_SLOT]
        away = torch.where((dist > 0.001)[..., None], rel / dist.clamp(min=0.001)[..., None], fd[:, :, None])
        core_away = torch.where((dc > 0.001)[..., None], rc / dc.clamp(min=0.001)[..., None], fd)
        if r_core.any():
            own = torch.stack([-self.side[:, 0] * c.half_x, torch.zeros_like(self.side[:, 0])], -1)[None] - s['core'][:, None]
            home = (core_away * own).sum(-1) / own.norm(dim=-1).clamp(min=0.001) > ROCKET_HOME_COS
            self.count['rocket_home'] = self.count.get('rocket_home', 0.0) + (r_core & home).float()
        rt = torch.where(r_alive, (s['flyt'][..., ROCKET_SLOT] - dt).clamp(min=0), s['flyt'][..., ROCKET_SLOT])
        rt = torch.where(boom, 0.0, rt)
        s['flyt'] = torch.cat([s['flyt'][..., :MISSILE_SLOT], mt[..., None], rt[..., None], s['flyt'][..., ROCKET_SLOT + 1:]], -1)
        return dict(core=torch.stack([m_core, j_core, r_core], -1), core_dir=torch.stack([d, hd, core_away], 2), foe=torch.stack([m_foe, j_foe, r_foe], 2), foe_dir=torch.stack([d[:, :, None].expand(-1, -1, T, -1), hd[:, :, None].expand(-1, -1, T, -1), away], 2), foe_mul=torch.stack([torch.where(m_low, MISSILE_LOW_MUL, 1.0)[..., None].expand(-1, -1, T), oneT, torch.where(sweet, 1.0, ROCKET_SOUR)], 2), foe_light=torch.stack([m_low[..., None].expand(-1, -1, T), noneT, noneT], 2), core_mul=torch.stack([torch.where(m_low, MISSILE_LOW_CORE, 1.0), one, torch.where(core_sweet, 1.0, ROCKET_SOUR_CORE)], -1), core_light=torch.stack([m_low, none, none], -1))

    def whip_recast_open(self):
        s = self.s
        return self.is_rasmus & (s['w_t'] > 0.0001) & (WHIP_TIME - s['w_t'] >= WHIP_RECAST_AT - 0.0001) & ~s['w_used']

    def rasmus_cast(self, onehot, special, cd_prev):
        s = self.s
        press = onehot[..., 2] & self.is_rasmus
        again = press & self.whip_recast_open()
        first = press & ~again
        s['cd'] = torch.cat([s['cd'][..., :2], torch.where(again, cd_prev[..., 2], s['cd'][..., 2])[..., None]], -1)
        s['act'] = torch.cat([s['act'][..., :2], torch.where(again, RECAST_CHANNEL, s['act'][..., 2])[..., None]], -1)
        s['w_t'] = torch.where(first, WHIP_TIME, s['w_t'])
        s['w_used'] = torch.where(first, False, s['w_used'] | again)

    def rasmus_speed(self):
        haste, amp = (self.haste, self.km['run_amp']) if self.builds and hasattr(self, 'haste') else (0.0, 1.0)
        return soft_speed(self.tables['speed'][self.who] * (1 + haste + WHIP_HASTE * amp))

    def rasmus_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        r, slot = (self.is_rasmus, torch.arange(SLOTS, device=self.device))
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core_ok = ~blocked
        grow = self.grow if self.builds and hasattr(self, 'grow') else torch.ones(n, P, device=self.device)
        if self.has_era and (not self.builds):
            grow = grow * self.era_scale()
        none, noneT = (torch.zeros(n, P, dtype=torch.bool, device=self.device), torch.zeros(n, P, T, dtype=torch.bool, device=self.device))
        one, oneT = (torch.ones(n, P, device=self.device), torch.ones(n, P, T, device=self.device))
        hardly = lambda rel: rel.norm(dim=-1) > 0.001
        unit = lambda rel, fall: torch.where(hardly(rel)[..., None], rel / rel.norm(dim=-1, keepdim=True).clamp(min=0.001), fall)
        smack = on[..., 1] & free & r
        aim = s['adir'][:, :, 1]
        across = torch.stack([-aim[..., 1], aim[..., 0]], -1)

        def zone(rel, a, ac, g, tr):
            along, side = ((rel * a).sum(-1), (rel * ac).sum(-1))
            box_x = torch.minimum(along.clamp(min=0.0), SMACK_REACH * g)
            box_y = torch.maximum(torch.minimum(side, SMACK_HALF * g), -SMACK_HALF * g)
            in_box = ((along - box_x) ** 2 + (side - box_y) ** 2).sqrt() < tr
            sweet = ((along - SMACK_REACH * g) ** 2 + side ** 2).sqrt() < SMACK_SWEET_R * g + tr
            return (in_box | sweet, sweet)
        rel = foe_pos - s['pos'][:, :, None]
        touch, sweet = zone(rel, aim[:, :, None], across[:, :, None], grow[..., None], foe_r)
        reached = smack[..., None] & touch & ~s['hit_opp'][:, :, 1]
        self._dodge(reached, self.damage[..., 1], self.player_kb[..., 1])
        s_foe = reached & can
        rc = s['core'][:, None] - s['pos']
        c_touch, c_sweet = zone(rc, aim, across, grow, c.core_r)
        s_core = smack & c_touch & ~s['hit_core'][..., 1] & core_ok
        release = (s['act'][..., 2] > 0.0001) & (s['act'][..., 2] <= dt + 0.0001) & free & r
        s['rb_t'] = torch.where(release, RECAST_LIFE, s['rb_t'])
        burst = (s['rb_t'] > 0.0001) & r & (s['dead'] <= 0)
        dist = rel.norm(dim=-1)
        fall = s['adir'][:, :, 2]
        b_reach = burst[..., None] & (dist < RECAST_R * grow[..., None] + foe_r) & ~s['hit_opp'][:, :, 2]
        self._dodge(b_reach, self.damage[..., 2], self.player_kb[..., 2])
        b_foe = b_reach & can
        b_away = unit(rel, fall[:, :, None])
        b_core = burst & (rc.norm(dim=-1) < RECAST_R * grow + c.core_r) & ~s['hit_core'][..., 2] & core_ok
        s['rb_t'] = (s['rb_t'] - dt).clamp(min=0)
        launch = (s['sp'] > 0.0001) & (s['sp'] <= dt + 0.0001) & free & r
        sd = s['sdir']
        self._put(launch[..., None] & (slot == LASSO_SLOT), s['pos'] + sd * LASSO_AHEAD, sd, LASSO_SPEED, LASSO_LIFE)
        s['l_age'] = torch.where(launch, 0.0, s['l_age'])
        s['l_stop'] = s['l_stop'] & ~launch
        fl = lambda k: s[k][:, :, LASSO_SLOT]
        alive = (s['flyt'][..., LASSO_SLOT] > 0.0001) & r
        age = s['l_age'] + dt * alive
        form = alive & (age >= LASSO_FORM_T - 1e-06)
        v, p0, d = (s['flyv'][..., LASSO_SLOT], fl('fly'), fl('flyd'))
        decel = alive & form & (v > 0)
        slower = (v - v * LASSO_DECEL * dt).clamp(LASSO_MIN, LASSO_SPEED)
        v_move = torch.where(decel, slower, v) if LASSO_SPEED_FIRST else v
        go = v_move * torch.minimum(s['flyt'][..., LASSO_SLOT], torch.full_like(v, dt)) * alive

        def first_touch(centre, tr):
            k = centre.shape[2] if centre.dim() == 4 else None
            sh = (lambda x: x[:, :, None]) if k else lambda x: x
            hit = [sweep(sh(p0 + d * off), sh(d), sh(go), centre, LASSO_R + tr) for off in (0.0, LASSO_SPHERE, -LASSO_SPHERE)]
            side = [torch.where(sh(form), t_, INF) for t_ in hit[1:]]
            return torch.minimum(hit[0], torch.minimum(*side))
        reach = torch.where(alive[..., None], first_touch(foe_pos, foe_r), INF)
        tc = torch.where(alive & core_ok, first_touch(s['core'][:, None], c.core_r), INF)
        tw = torch.where(alive, self._wall_sweep(p0 + d * (form * LASSO_SPHERE)[..., None], d, go, LASSO_R), INF)
        first, who = torch.where(can, reach, INF).min(-1)
        stop = torch.minimum(torch.minimum(first, tc), tw)
        ends = alive & (stop < INF)
        l_core = ends & (tc <= first) & (tc <= tw)
        l_foe = (ends & ~l_core & (first <= tw))[..., None] & (torch.arange(T, device=self.device) == who[..., None])
        at_wall = ends & ~l_core & ~l_foe.any(-1)
        self._dodge((reach <= stop[..., None]) & (reach < INF), self.p['sp_damage'], self.p['sp_push'])
        moved = p0 + d * torch.where(ends, stop, go)[..., None]
        v_new = torch.where(decel, slower, v)
        settle = at_wall & torch.full_like(at_wall, LASSO_WALL_LINGERS)
        v_new = torch.where(settle, 0.0, v_new)
        flyt = torch.where(alive, (s['flyt'][..., LASSO_SLOT] - dt).clamp(min=0), s['flyt'][..., LASSO_SLOT])
        dies = ends & ~settle | alive & (flyt <= 0.0001)
        under = alive & ~dies & ~s['l_stop'] & (settle | decel & (v_new < LASSO_SLOW))
        flyt = torch.where(under, LASSO_LINGER, torch.where(dies, 0.0, flyt))
        put = lambda k, x: torch.cat([s[k][:, :, :LASSO_SLOT], x[:, :, None], s[k][:, :, LASSO_SLOT + 1:]], 2)
        s['fly'] = put('fly', torch.where(alive[..., None], moved, p0))
        s['flyv'] = torch.cat([s['flyv'][..., :LASSO_SLOT], torch.where(alive, v_new, v)[..., None], s['flyv'][..., LASSO_SLOT + 1:]], -1)
        s['flyt'] = torch.cat([s['flyt'][..., :LASSO_SLOT], flyt[..., None], s['flyt'][..., LASSO_SLOT + 1:]], -1)
        s['l_age'] = torch.where(alive, age, s['l_age'])
        s['l_stop'] = s['l_stop'] | under
        pull_foe = unit(s['pos'][:, :, None] - foe_pos, d[:, :, None])
        pull_core = unit(s['pos'] - s['core'][:, None], d)
        early = torch.where(form, 1.0, LASSO_EARLY)
        return dict(core=torch.stack([s_core, b_core, l_core], -1), core_dir=torch.stack([aim, unit(rc, fall), pull_core], 2), foe=torch.stack([s_foe, b_foe, l_foe], 2), foe_dir=torch.stack([aim[:, :, None].expand(-1, -1, T, -1), b_away, pull_foe], 2), foe_mul=torch.stack([torch.where(sweet, 1.0, SMACK_SOUR), oneT, early[..., None].expand(-1, -1, T)], 2), foe_light=torch.stack([~sweet, noneT, noneT], 2), core_mul=torch.stack([torch.where(c_sweet, 1.0, SMACK_SOUR_CORE), one, early], -1), core_light=torch.stack([~c_sweet, none, none], -1))

    def era_scale(self):
        s = self.s
        size = (1.0 + RAY_SIZE * (s['e_buff'] > 0.0001)) * torch.where(s['e_nerf'] > 0.0001, NERF_SIZE, 1.0)
        return size.sqrt()

    def era_power(self, power):
        s = self.s
        return (power + RAY_POWER * (s['e_buff'] > 0.0001)) * torch.where(s['e_nerf'] > 0.0001, NERF_POWER, 1.0)

    def era_stats(self):
        s, p = (self.s, self.p)
        aff = (s['e_buff'] > 0.0001) | (s['e_nerf'] > 0.0001)
        if self.builds:
            sig = (s['e_buff'] > 0.0001).float() + 2 * (s['e_nerf'] > 0.0001).float()
            if (sig != s['e_sig']).any():
                s['e_sig'] = sig
                self.apply_stats(heal=False)
            return
        if not aff.any() and (not self._era_dirty):
            return
        self._era_dirty = bool(aff.any())
        t = self.tables
        g = lambda k: t[k][self.who]
        power = self.era_power(g('power'))
        a1 = aff[..., None]
        p['core_kb'] = torch.where(a1, g('core_kb_base') + g('core_kb_ratio') * power[..., None], g('core_kb'))
        p['player_kb'] = torch.where(a1, g('player_kb_base') + g('player_kb_ratio') * power[..., None], g('player_kb'))
        p['damage'] = torch.where(a1, g('damage_base') + g('damage_ratio') * power[..., None], g('damage'))
        for k in ('sp_core', 'sp_damage', 'sp_push'):
            p[k] = torch.where(aff, g(k + '_base') + g(k + '_ratio') * power, g(k))
        for k in ('burst_kb', 'burst_damage'):
            p[k] = torch.where(aff, g(k + '_base') + g(k + '_ratio') * power, g(k))
        p['power'] = torch.where(aff, power, g('power'))
        self.core_kb, self.player_kb, self.damage = (p['core_kb'], p['player_kb'], p['damage'])
        cfg = self.c
        self.sp_jab = torch.where(aff, cfg.sp_jab[0] + cfg.sp_jab[1] * power, torch.full_like(power, cfg.sp_jab[0] + cfg.sp_jab[1] * cfg.power))
        self.sp_jab_core = torch.where(aff, cfg.sp_jab_core[0] + cfg.sp_jab_core[1] * power, torch.full_like(power, cfg.sp_jab_core[0] + cfg.sp_jab_core[1] * cfg.power))
        scale = self.era_scale()
        mine = ~self.is_x if self.has_x else torch.ones_like(aff)
        p['hit_r'] = torch.where(mine, g('hit_r') * scale, p['hit_r'])
        p['walk_r'] = torch.where(mine, g('walk_r') * scale, p['walk_r'])
        radius = g('radius')
        r0 = torch.where(mine, radius[..., 0] * scale, self.radius[..., 0])
        self.radius = p['radius'] = torch.cat([r0[..., None], self.radius[..., 1:]], -1)

    def era_speed(self, speed):
        s = self.s
        age = HASTE_TIME - s['th_t']
        amount = torch.zeros_like(age)
        for until, h in reversed(HASTE_STEPS):
            amount = torch.where(age < until - 0.0001, h, amount)
        on = s['th_t'] > 0.0001
        base, amp = (self.haste, self.km['run_amp']) if self.builds and hasattr(self, 'haste') else (0.0, 1.0)
        extra = 0.0
        if self.has_kai:
            extra = extra + torch.where(self.is_kai & (s['run_t'] > 0.0001), RUN_HASTE * s['run_n'] * amp, 0.0)
        if self.has_rasmus:
            extra = extra + torch.where(self.is_rasmus & (s['w_t'] > 0.0001), WHIP_HASTE * amp, 0.0)
        if self.has_octavia:
            extra = extra + torch.where(self.is_octavia & (s['o_stk'] > 0), self.octavia_haste(), 0.0)
        if self.has_drekar:
            extra = extra + torch.where(self.is_drekar & (s['d_cl'] > 0.0001), self.drekar_haste(), 0.0)
        boosted = soft_speed(self.tables['speed'][self.who] * (1 + base + extra + amount * s['th_amp']))
        speed = torch.where(on, boosted, speed)
        return torch.where(s['e_nerf'] > 0.0001, speed * NERF_SLOW, speed)

    def era_helped(self, count, slot):
        s, c = (self.s, self.c)
        alive = s['dead'] <= 0
        s['energy'] = torch.where(alive, (s['energy'] + count * c.energy_light).clamp(max=c.energy_max), s['energy'])
        if hasattr(self, 'count'):
            one = torch.zeros(4, device=self.device)
            one[slot] = 1.0
            self.count['help_slot'] = self.count.get('help_slot', 0.0) + count[..., None] * one
        if ERA_HELPED_ALLY_XP and self.levels:
            from .levels import XP
            got = torch.minimum(count, s['pvp'].floor())
            s['pvp'] = s['pvp'] - got
            s['xp'] = s['xp'] + XP['hit'] * got

    def era_orb_open(self):
        s = self.s
        return self.is_era & (s['e_orb'] == 1) & (s['e_age'] >= SWARM_RECAST - 0.0001) & ~s['e_shoot']

    def era_cast(self, onehot, special, prev):
        s = self.s
        era, P = (self.is_era, self.P)
        opened = self.era_orb_open()
        cast = onehot[..., 2] & era
        if cast.any():
            same = (self.tm[:, None] == self.tm[None, :])[None]
            gap = (s['pos'][:, None, :] - s['pos'][:, :, None]).norm(dim=-1)
            near = same & (gap < HASTE_RANGE + self.p['hit_r'][:, None, :]) & (s['dead'] <= 0)[:, None, :]
            got = cast[..., None] & near
            clear = (cast[..., None] & same).any(1)
            amp = self.km['run_amp'] if self.builds and hasattr(self, 'km') else torch.ones_like(s['th_t'])
            s['th_t'] = torch.where(got.any(1), HASTE_TIME, torch.where(clear, 0.0, s['th_t']))
            s['th_amp'] = torch.where(got.any(1), (got * amp[:, :, None]).amax(1), s['th_amp'])
            self.era_helped((got & ~torch.eye(P, dtype=torch.bool, device=self.device)).float().sum(-1), 2)
        sw = special & era
        again = sw & opened
        fresh = sw & ~again
        sp_cd, org = prev
        s['sp_cd'] = torch.where(again, sp_cd, torch.where(fresh, self.p['sp_cooldown'] + SWARM_LATE, s['sp_cd']))
        s['org'] = torch.where(again[..., None, None], org, s['org'])
        s['e_shoot'] = s['e_shoot'] | again
        slot = torch.arange(SLOTS, device=self.device) == SWARM_SLOT
        self._put(fresh[..., None] & slot, s['pos'], s['sdir'], 0.0, SWARM_AUTO)
        s['e_orb'] = torch.where(fresh, 1.0, s['e_orb'])
        s['e_age'] = torch.where(fresh, 0.0, s['e_age'])
        s['e_shoot'] = s['e_shoot'] & ~fresh
        s['e_run'], s['e_acc'] = (s['e_run'] & ~fresh, torch.where(fresh, 0.0, s['e_acc']))
        s['e_in'], s['e_seen'] = (s['e_in'] & ~fresh[..., None], s['e_seen'] & ~fresh[..., None])
        s['e_in_c'], s['e_seen_c'] = (s['e_in_c'] & ~fresh, s['e_seen_c'] & ~fresh)
        ray = onehot[..., 1] & era
        s['e_got'] = s['e_got'] & ~ray[..., None]

    def era_carry(self, fresh, was_new):
        s, n, P = (self.s, self.n, self.P)
        keep = (self.in_match & ~was_new)[:, None] & self.is_era & (s['e_orb'] > 0)
        shape = lambda x: keep.view(n, P, *[1] * (x.dim() - 2))
        for k in ('e_orb', 'e_age', 'e_alpha', 'e_full', 'e_shoot', 'e_run', 'e_acc', 'e_in', 'e_in_c', 'e_seen', 'e_seen_c'):
            fresh[k] = torch.where(shape(s[k]), s[k], fresh.get(k, torch.zeros_like(s[k])))
        for k in ('fly', 'flyd', 'flyv', 'flyt'):
            x = fresh.get(k, torch.zeros_like(s[k])).clone()
            x[:, :, SWARM_SLOT] = torch.where(shape(s[k][:, :, SWARM_SLOT]), s[k][:, :, SWARM_SLOT], x[:, :, SWARM_SLOT])
            fresh[k] = x

    def era_end(self):
        s, dt = (self.s, self.c.dt)
        s['e_core_slow'] = (s['e_core_slow'] - dt).clamp(min=0)
        s['e_core_slow'] = torch.where(s['e_core_new'], RAY_DEBUFF_TIME, s['e_core_slow'])
        s['e_core_new'] = torch.zeros_like(s['e_core_new'])

    def era_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        era, dev = (self.is_era, self.device)
        can_all = self._hittable()
        can = can_all[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core_ok = ~blocked
        eye = torch.eye(P, dtype=torch.bool, device=dev)
        none, noneT = (torch.zeros(n, P, dtype=torch.bool, device=dev), torch.zeros(n, P, T, dtype=torch.bool, device=dev))
        one, oneT = (torch.ones(n, P, device=dev), torch.ones(n, P, T, device=dev))
        for k in ('e_buff', 'e_nerf', 'th_t'):
            s[k] = (s[k] - dt).clamp(min=0)
        ray = on[..., 1] & free & era
        first = ray & (s['act'][..., 1] > self.active_t[..., 1] - dt + 0.0001)
        s['e_ray_at'] = torch.where(first[..., None], s['pos'], s['e_ray_at'])
        aim = s['adir'][:, :, 1]
        across = torch.stack([-aim[..., 1], aim[..., 0]], -1)
        at = s['e_ray_at']

        def gap(rel):
            along, side = ((rel * aim[:, :, None]).sum(-1), (rel * across[:, :, None]).sum(-1))
            return ((along - along.clamp(0.0, RAY_REACH)) ** 2 + (side - side.clamp(-RAY_HALF, RAY_HALF)) ** 2).sqrt()
        inside_all = ray[..., None] & (gap(s['pos'][:, None] - at[:, :, None]) < self.p['hit_r'][:, None, :])
        inside_foe = ray[..., None] & (gap(foe_pos - at[:, :, None]) < foe_r)
        inside_core = ray & (gap((s['core'][:, None] - at)[:, :, None])[..., 0] < c.core_r)
        if not ERA_RAY_HITS_INSIDE_AT_SPAWN:
            s['e_got'] = s['e_got'] | inside_all & first[..., None]
            ho, hc = (s['hit_opp'].clone(), s['hit_core'].clone())
            ho[:, :, 1] |= inside_foe & first[..., None]
            hc[..., 1] |= inside_core & first
            s['hit_opp'], s['hit_core'] = (ho, hc)
        allies = (self.tm[:, None] == self.tm[None, :])[None]
        boost = inside_all & allies & can_all[:, None, :] & ~s['e_got']
        s['e_got'] = s['e_got'] | boost
        s['e_buff'] = torch.where(boost.any(1), RAY_BUFF_TIME, s['e_buff'])
        self.era_helped((boost & ~eye).float().sum(-1), 1)
        reached = inside_foe & ~s['hit_opp'][:, :, 1]
        self._dodge(reached, self.damage[..., 1], self.player_kb[..., 1])
        r_foe = reached & can
        s['e_nerf'] = torch.where(self._victims(r_foe).any(-1), RAY_DEBUFF_TIME, s['e_nerf'])
        r_core = inside_core & ~s['hit_core'][..., 1] & core_ok
        s['e_core_new'] = s['e_core_new'] | r_core.any(-1)
        z2 = torch.zeros_like(aim)
        orb, slot = (s['e_orb'], torch.arange(SLOTS, device=dev) == SWARM_SLOT)
        if not ERA_ORB_SURVIVES_KO:
            orb = torch.where(s['dead'] > 0, 0.0, orb)
        charging, pressed = ((orb == 1) & era, s['e_shoot'])
        age = torch.where(charging, torch.where(pressed, s['e_age'], s['e_age'] + dt), s['e_age'])
        shoot = charging & (pressed | (age >= SWARM_AUTO - 0.0001))
        alpha = (age / SWARM_GROW).clamp(max=1.0)
        full = alpha >= 1.0 - 1e-06
        amp = self.k('swarm_amp', 0.0)
        amp = amp[..., 0] if torch.is_tensor(amp) else amp
        life = (SWARM_LIFE[0] + (SWARM_LIFE[1] - SWARM_LIFE[0]) * alpha) * (1 + amp)
        s['e_alpha'] = torch.where(shoot, alpha, s['e_alpha'])
        s['e_full'] = torch.where(shoot, full, s['e_full'])
        orb = torch.where(shoot, 2.0, orb)
        s['e_shoot'] = s['e_shoot'] & ~shoot
        self._put(shoot[..., None] & slot, s['fly'][:, :, SWARM_SLOT], s['flyd'][:, :, SWARM_SLOT], SWARM_SPEED, life[..., None])
        flying = (orb == 2) & era
        p0, d = (s['fly'][:, :, SWARM_SLOT], s['flyd'][:, :, SWARM_SLOT])
        left = s['flyt'][..., SWARM_SLOT]
        newp = p0 + d * (SWARM_SPEED * torch.minimum(left, torch.full_like(left, dt)) * flying)[..., None]
        R = SWARM_BASE_R * SWARM_MIN_SCALE * ERA_ORB_INITIAL_SIZE * (1 + (SWARM_MAX_MULT - 1) * s['e_alpha'])
        ov_f = flying[..., None] & ((foe_pos - newp[:, :, None]).norm(dim=-1) < R[..., None] + foe_r)
        ov_c = flying & ((s['core'][:, None] - newp).norm(dim=-1) < R + c.core_r)
        was_f, was_c = (s['e_in'], s['e_in_c'])
        if not ERA_ORB_HITS_INSIDE_AT_SHOT:
            was_f, was_c = (was_f | shoot[..., None] & ov_f, was_c | shoot & ov_c)
        begin_f, begin_c = (ov_f & ~was_f, ov_c & ~was_c)
        started = s['e_run']
        acc = torch.where(started, s['e_acc'] + dt, 0.0)
        tick = started & (acc >= SWARM_GAP - 0.0001)
        s['e_acc'] = torch.where(tick, acc - SWARM_GAP, acc)
        s['e_run'] = (started | begin_f.any(-1) | begin_c) & flying
        due_f, due_c = (flying[..., None] & (begin_f | tick[..., None] & ov_f), flying & (begin_c | tick & ov_c))
        self._dodge(due_f, self.p['sp_damage'], self.p['sp_damage'])
        o_foe, o_core = (due_f & can, due_c & core_ok)
        rep = torch.where(s['e_seen'], SWARM_REPEAT, 1.0)
        s['e_seen'] = (s['e_seen'] | o_foe) & flying[..., None]
        s['e_seen_c'] = (s['e_seen_c'] | o_core) & flying
        s['e_in'], s['e_in_c'] = (ov_f, ov_c)

        def turn(rel):
            dd = d[:, :, None] if rel.dim() == 4 else d
            ang = torch.atan2(dd[..., 0] * rel[..., 1] - dd[..., 1] * rel[..., 0], (dd * rel).sum(-1)).clamp(-SWARM_TURN, SWARM_TURN)
            co, si = (ang.cos(), ang.sin())
            return torch.stack([dd[..., 0] * co - dd[..., 1] * si, dd[..., 0] * si + dd[..., 1] * co], -1)
        o_dir, o_core_dir = (turn(foe_pos - newp[:, :, None]), turn(s['core'][:, None] - newp))
        under = ~s['e_full']
        flyt = torch.where(flying, (left - dt).clamp(min=0), left)
        charge_left = torch.where(charging & ~shoot, (SWARM_AUTO - age).clamp(min=0), flyt)
        done = era & (flying & (flyt <= 0.0001) | (orb == 0))
        s['fly'] = torch.cat([s['fly'][:, :, :SWARM_SLOT], torch.where(flying[..., None], newp, p0)[:, :, None], s['fly'][:, :, SWARM_SLOT + 1:]], 2)
        s['flyt'] = torch.cat([s['flyt'][..., :SWARM_SLOT], torch.where(era, torch.where(done, 0.0, charge_left), left)[..., None], s['flyt'][..., SWARM_SLOT + 1:]], -1)
        s['flyv'] = torch.cat([s['flyv'][..., :SWARM_SLOT], torch.where(era & (done | (orb == 1)), 0.0, s['flyv'][..., SWARM_SLOT])[..., None], s['flyv'][..., SWARM_SLOT + 1:]], -1)
        s['e_age'] = torch.where(charging, age, s['e_age'])
        s['e_orb'] = torch.where(done, 0.0, torch.where(era, orb, s['e_orb']))
        gone = done[..., None]
        s['e_in'], s['e_seen'] = (s['e_in'] & ~gone, s['e_seen'] & ~gone)
        s['e_in_c'], s['e_seen_c'], s['e_run'] = (s['e_in_c'] & ~done, s['e_seen_c'] & ~done, s['e_run'] & ~done)
        self.era_rep = torch.stack([oneT, oneT, rep], 2)
        return dict(core=torch.stack([r_core, none, o_core], -1), core_dir=torch.stack([aim, z2, o_core_dir], 2), foe=torch.stack([r_foe, noneT, o_foe], 2), foe_dir=torch.stack([aim[:, :, None].expand(-1, -1, T, -1), torch.zeros_like(o_dir), o_dir], 2), foe_mul=torch.stack([oneT, oneT, torch.where(under[..., None], SWARM_UNDER, 1.0).expand(-1, -1, T)], 2), foe_light=torch.stack([noneT, noneT, under[..., None].expand(-1, -1, T)], 2), core_mul=torch.stack([one, one, torch.where(under, SWARM_UNDER_CORE, 1.0)], -1), core_light=torch.stack([none, none, under], -1))

    @staticmethod
    def _signed(a, b):
        return torch.atan2(a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0], (a * b).sum(-1))

    @staticmethod
    def _rot(d, ang):
        co, si = (ang.cos(), ang.sin())
        return torch.stack([d[..., 0] * co - d[..., 1] * si, d[..., 0] * si + d[..., 1] * co], -1)

    def asher_own_half(self):
        own = torch.where(self.tm == 0, -1.0, 1.0)
        return self.s['pos'][..., 0] * own > 0

    def asher_buff_on(self):
        s = self.s
        return self.is_asher & (s['a_buff'] > 0.0001) & ~s['staggered']

    def asher_hurt(self, dmg):
        on = self.asher_buff_on() & (dmg < self.s['stagger'])
        self._a_on = on
        return torch.where(on, dmg * (1 - BUFF_DR), dmg)

    def asher_kbr(self):
        return BUFF_KBR * self._a_on

    def asher_speed(self, speed):
        ch = self.is_asher & (self.s['act'][..., 1] > self.active_t[..., 1] + 0.0001)
        return torch.where(ch, speed / BEAM_SLOW, speed)

    def asher_cast(self, onehot, special):
        s, a = (self.s, self.is_asher)
        own = self.asher_own_half()
        beam, dash = (onehot[..., 1] & a, onehot[..., 2] & a)
        cut = onehot & (torch.arange(3, device=self.device) == ASHER_BUFF_CD_SLOT) & (self.asher_buff_on() & own)[..., None]
        s['cd'] = torch.where(cut, s['cd'] * BUFF_CD, s['cd'])
        s['a_strong'] = torch.where(beam, own, s['a_strong'])
        s['a_bump'] = torch.where(beam[..., None], 0.0, s['a_bump'])
        s['a_in'], s['a_inc'] = (s['a_in'] & ~beam[..., None], s['a_inc'] & ~beam)
        s['a_bh'], s['a_bhc'] = (s['a_bh'] & ~beam[..., None], s['a_bhc'] & ~beam)
        aim = s['adir'][:, :, 1]
        self._put(beam[..., None] & (torch.arange(SLOTS, device=self.device) == SHIELD_SLOT), s['pos'] + aim * SHIELD_AHEAD, aim, 0.0, SHIELD_LIFE)
        s['a_buff'] = torch.where(dash, BUFF_TIME, s['a_buff'])
        s['a_core_t'] = torch.where(dash, 0.0, s['a_core_t'])
        s['a_lc'] = s['a_lc'] & ~(special & a)

    def asher_dashing(self):
        s = self.s
        return self.is_asher & (s['act'][..., 2] > 0.0001) & (s['act'][..., 2] <= self.active_t[..., 2] + 0.0001)

    def asher_strike_ok(self):
        s = self.s
        return self.asher_dashing() & ~(s['act'][..., :2] > 0.0001).any(-1) & (s['dead'] <= 0) & (s['stun'] <= 0) & (s['ec'] <= 0) & (s['sp'] <= 0) & (s['lock'] <= 0) & ~s['a_q']

    def asher_queue(self, ability, aim):
        s = self.s
        q = (ability == 1) & self.asher_strike_ok()
        s['a_q'] = s['a_q'] | q
        s['a_qdir'] = torch.where(q[..., None], aim, s['a_qdir'])
        return torch.where(q, 0, ability)

    def _ring(self, rel, d, r_in, r_out, half, tr, sx=1.0, sy=1.0):
        across = torch.stack([-d[..., 1], d[..., 0]], -1)
        al = (rel * d[:, :, None]).sum(-1) / sx
        sd = (rel * across[:, :, None]).sum(-1) / sy
        dist = (al ** 2 + sd ** 2).sqrt()
        ang = torch.atan2(sd.abs(), al)
        return (dist > r_in - tr) & (dist < r_out + tr) & (ang < half + torch.atan(tr / dist.clamp(min=1.0)))

    def _shield_hits(self):
        s = self.s
        d = s['flyd'][:, :, SHIELD_SLOT]
        alive = (s['flyt'][..., SHIELD_SLOT] > 0.0001) & self.is_asher & (s['dead'] <= 0)
        origin = s['pos'] + d * SHIELD_AHEAD
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        centre = origin + d * (SHIELD_CHAR_REL * SHIELD_SCALE)
        ins = alive[..., None] & self._ring(foe_pos - centre[:, :, None], d, RING_IN * SHIELD_SCALE, RING_OUT * SHIELD_SCALE, RING_HALF, foe_r)
        rel = foe_pos - s['pos'][:, :, None]
        bump = self._rot(d[:, :, None], (self._signed(d[:, :, None], rel) / 2).clamp(-BEAM_FAN, BEAM_FAN))
        return (ins, bump, alive, d, origin)

    def asher_push(self):
        s = self.s
        ins, bump, alive, _, _ = self._shield_hits()
        if not bool(alive.any()):
            return torch.zeros_like(s['pos'])
        can = self._hittable()[:, self.foes]
        dist = (s['pos'][:, self.foes] - s['pos'][:, :, None]).norm(dim=-1)
        force = PUSH_FAR + (PUSH_NEAR_V - PUSH_FAR) * (PUSH_NEAR / dist.clamp(min=1.0)).clamp(max=1.0)
        return self._victims((ins & can)[..., None] * bump * force[..., None]).sum(2)

    def asher_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        a, dev = (self.is_asher, self.device)
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core = s['core'][:, None]
        core_ok = ~blocked
        grow = self.grow if self.builds and hasattr(self, 'grow') else torch.ones(n, P, device=dev)
        if self.has_era and (not self.builds):
            grow = grow * self.era_scale()
        none, noneT = (torch.zeros(n, P, dtype=torch.bool, device=dev), torch.zeros(n, P, T, dtype=torch.bool, device=dev))
        one, oneT = (torch.ones(n, P, device=dev), torch.ones(n, P, T, device=dev))
        power = self.p['power']
        for k in ('a_mb', 'a_mbc', 'a_md', 'a_to', 'a_toc', 'a_buff'):
            s[k] = (s[k] - dt).clamp(min=0)
        pdir = s['adir'][:, :, 1]
        wedge = on[..., 1] & free & a
        apex = s['pos'] - pdir * BEAM_BEHIND
        R = BEAM_R * grow

        def zone(rel, tr):
            dist = rel.norm(dim=-1)
            ang = self._signed(pdir[:, :, None], rel).abs()
            slack = torch.atan(tr / dist.clamp(min=1.0))
            near = dist < R[..., None] + tr
            return (near & (ang < BEAM_HALF + slack), near & (ang < BEAM_SWEET_HALF + slack))
        w_f, sweet_f = zone(foe_pos - apex[:, :, None], foe_r)
        touch = wedge[..., None] & w_f & ~s['a_bh']
        self._dodge(touch, self.damage[..., 1], self.player_kb[..., 1])
        b_foe = touch & can
        s['a_bh'] = s['a_bh'] | b_foe
        w_c, sweet_c = zone((core - apex)[:, :, None], c.core_r)
        b_core = wedge & w_c[..., 0] & ~s['a_bhc'] & core_ok
        sweet_c = sweet_c[..., 0]
        s['a_bhc'] = s['a_bhc'] | b_core
        s['a_mb'], s['a_mbc'] = (torch.where(b_foe, BEAM_MARK, s['a_mb']), torch.where(b_core, BEAM_MARK, s['a_mbc']))
        fan = lambda rel: self._rot(pdir[:, :, None] if rel.dim() == 4 else pdir, (self._signed(pdir[:, :, None] if rel.dim() == 4 else pdir, rel) / 2).clamp(-BEAM_FAN, BEAM_FAN))
        beam_dir_f = torch.where(sweet_f[..., None], pdir[:, :, None], fan(foe_pos - s['pos'][:, :, None]))
        beam_dir_c = torch.where(sweet_c[..., None], pdir, fan(core - s['pos']))
        ins, bump, sh, sd, origin = self._shield_hits()
        ins_p = ins & can
        begin_p = ins_p & ~s['a_in']
        s['a_in'] = ins_p
        strong = s['a_strong']
        sx = torch.where(strong, CORE_RING_SCALE[1][0], CORE_RING_SCALE[0][0])[..., None]
        sy = torch.where(strong, CORE_RING_SCALE[1][1], CORE_RING_SCALE[0][1])[..., None]
        c_core = origin + sd * (SHIELD_CORE_REL * SHIELD_SCALE)
        ins_c = sh & core_ok & self._ring((core - c_core)[:, :, None], sd, RING_IN, RING_OUT, RING_HALF, c.core_r, sx, sy)[..., 0]
        begin_c = ins_c & ~s['a_inc']
        s['a_inc'] = ins_c
        by = s['a_by'].float()
        other = by.sum(1, keepdim=True) - by > 0
        first = begin_p.float().argmax(-1)
        picked = bump.gather(2, first[..., None, None].expand(-1, -1, 1, 2)).squeeze(2)
        s['a_bump'] = torch.where(begin_p.any(-1)[..., None], picked, s['a_bump'])
        hit_p_sh = begin_p & (s['a_to'] <= 0.0001) & (s['a_mb'] <= 0.0001) & (s['a_md'] <= 0.0001)
        hit_c_sh = (begin_c | ins_c & other) & (s['a_toc'] <= 0.0001) & (s['a_mbc'] <= 0.0001)
        if BARRIER_CORE_NO_DIRECTION == 'none':
            nodir = hit_c_sh & ~(s['a_bump'].norm(dim=-1) > 1e-06)
            hit_c_sh = hit_c_sh & ~nodir
        s['a_to'] = torch.where(hit_p_sh, SHIELD_TIMEOUT, s['a_to'])
        s['a_toc'] = torch.where(hit_c_sh, torch.where(strong, SHIELD_CORE_TIMEOUT[1], SHIELD_CORE_TIMEOUT[0]), s['a_toc'])
        broke = sh & ~strong & (begin_p.any(-1) | begin_c)
        left = s['flyt'][..., SHIELD_SLOT]
        left = torch.where(a & (left > 0), torch.where(sh & ~broke, (left - dt).clamp(min=0), 0.0), left)
        s['flyt'] = torch.cat([s['flyt'][..., :SHIELD_SLOT], left[..., None], s['flyt'][..., SHIELD_SLOT + 1:]], -1)
        s['fly'] = torch.cat([s['fly'][:, :, :SHIELD_SLOT], torch.where(sh[..., None], origin, s['fly'][:, :, SHIELD_SLOT])[:, :, None], s['fly'][:, :, SHIELD_SLOT + 1:]], 2)
        self._dodge(begin_p, self.damage[..., 1], self.player_kb[..., 1])
        bar_mul = ((SHIELD_DMG[0] + SHIELD_DMG[1] * power) / self.damage[..., 1].clamp(min=0.001))[..., None]
        bar_core_mul = (SHIELD_CORE[0] + SHIELD_CORE[1] * power) / self.core_kb[..., 1].clamp(min=0.001)
        mode = torch.zeros_like(sd) if BARRIER_CORE_NO_DIRECTION == 'zero' else sd
        sh_core_dir = torch.where((s['a_bump'].norm(dim=-1) > 1e-06)[..., None], s['a_bump'], mode)
        dash = on[..., 2] & free & a
        hd = s['adir'][:, :, 2]
        hacross = torch.stack([-hd[..., 1], hd[..., 0]], -1)
        g3 = grow[..., None]

        def gap(rel, k):
            lo, hi = ((DASH_BOX_AT - DASH_BOX_HALF * k) * g3, (DASH_BOX_AT + DASH_BOX_HALF * k) * g3)
            al = (rel * hd[:, :, None]).sum(-1).clamp(min=lo).clamp(max=hi)
            half = DASH_BOX_SIDE * k * g3
            sdv = torch.maximum(torch.minimum((rel * hacross[:, :, None]).sum(-1), half), -half)
            return (rel - hd[:, :, None] * al[..., None] - hacross[:, :, None] * sdv[..., None]).norm(dim=-1)
        rel_f, rel_c = (foe_pos - s['pos'][:, :, None], (core - s['pos'])[:, :, None])
        done_f, done_c = (s['hit_opp'][:, :, 2], s['hit_core'][..., 2])
        touch_f = dash[..., None] & (gap(rel_f, 1.0) < foe_r) & ~done_f
        self._dodge(touch_f, self.damage[..., 2], self.player_kb[..., 2])
        touch_c = dash & core_ok & (gap(rel_c, 1.0)[..., 0] < c.core_r) & ~done_c
        striking = s['act'][..., 0] > 0.0001
        t_core = s['a_core_t']
        pending = t_core > 0.0001
        fire = pending & (t_core <= dt + 0.0001) & ~done_c & core_ok & (s['dead'] <= 0)
        t_core = torch.where(pending & (s['dead'] <= 0), (t_core - dt).clamp(min=0), 0.0)
        s['a_core_t'] = torch.where(touch_c & ~striking & ~pending & ~fire, DASH_CORE_DELAY, t_core)
        core_direct = touch_c & striking | fire
        last = dash & (s['act'][..., 2] <= dt + 0.0001)
        ends = dash & ((touch_f & can).any(-1) | core_direct | last)
        ext = s['a_dash'] & ~dash & (s['dead'] <= 0)
        end_ev = ends | ext
        aoe_f = end_ev[..., None] & (gap(rel_f, DASH_AOE) < foe_r) & ~done_f & ~touch_f
        self._dodge(aoe_f, self.damage[..., 2], self.player_kb[..., 2])
        d_foe = (touch_f | aoe_f) & can
        d_core = core_direct | end_ev & core_ok & (gap(rel_c, DASH_AOE)[..., 0] < c.core_r) & ~done_c
        s['a_md'] = torch.where(d_foe, DASH_MARK, s['a_md'])
        s['act'] = torch.cat([s['act'][..., :2], torch.where(ends, 0.0, s['act'][..., 2])[..., None]], -1)
        s['a_dash'] = dash & ~ends
        go = end_ev & s['a_q'] & (s['stun'] <= 0) & (s['dead'] <= 0)
        cdv = self.cooldown[..., 0] + self.p['late'][..., 0]
        if ASHER_BUFF_CD_SLOT == 0:
            cdv = torch.where(self.asher_buff_on() & self.asher_own_half(), cdv * BUFF_CD, cdv)
        s['act'] = torch.cat([torch.where(go, self.windup[..., 0] + self.active_t[..., 0], s['act'][..., 0])[..., None], s['act'][..., 1:]], -1)
        s['cd'] = torch.cat([torch.where(go, cdv, s['cd'][..., 0])[..., None], s['cd'][..., 1:]], -1)
        s['adir'] = torch.cat([torch.where(go[..., None], s['a_qdir'], s['adir'][:, :, 0])[:, :, None], s['adir'][:, :, 1:]], 2)
        s['hit_core'] = torch.cat([s['hit_core'][..., :1] & ~go[..., None], s['hit_core'][..., 1:]], -1)
        s['hit_opp'] = torch.cat([s['hit_opp'][:, :, :1] & ~go[..., None, None], s['hit_opp'][:, :, 1:]], 2)
        s['a_q'] = s['a_q'] & ~end_ev & (s['dead'] <= 0)
        slot = torch.arange(SLOTS, device=dev)
        sp = s['sp']
        s['a_lc'] = s['a_lc'] | a & (sp > ARROW_DELAY_LEFT + 0.0001) & (s['stun'] > 0)
        launch = a & free & (sp <= ARROW_DELAY_LEFT + 0.0001) & (sp > ARROW_DELAY_LEFT - dt + 0.0001)
        if ASHER_STUN_CANCELS_LAUNCH:
            launch = launch & ~s['a_lc']
        sdir = s['sdir']
        self._put(launch[..., None] & (slot == ARROW_SLOT), s['pos'] + sdir * ARROW_AHEAD, sdir, ARROW_SPEED, ARROW_LIFE)
        lm = launch[..., None]
        s['a_bar'] = s['a_bar'] & ~launch
        s['a_n'] = torch.where(launch, 0.0, s['a_n'])
        s['a_seen'], s['a_inp'] = (s['a_seen'] & ~lm, s['a_inp'] & ~lm)
        s['a_seenc'], s['a_inpc'] = (s['a_seenc'] & ~launch, s['a_inpc'] & ~launch)
        s['a_ap'], s['a_ac'] = (torch.where(launch, 0.0, s['a_ap']), torch.where(launch, 0.0, s['a_ac']))
        left = s['flyt'][..., ARROW_SLOT]
        alive = (left > 0.0001) & a
        bar = s['a_bar']
        p0, d = (s['fly'][:, :, ARROW_SLOT], s['flyd'][:, :, ARROW_SLOT])
        v = s['flyv'][..., ARROW_SLOT]
        newp = p0 + d * (v * torch.minimum(left, torch.full_like(left, dt)) * alive)[..., None]
        across = torch.stack([-d[..., 1], d[..., 0]], -1)
        walled = torch.zeros_like(alive)
        if ARROW_STOPPED_BY_OUTER_WALLS:
            walled = alive & ~bar & self._arena_wall(newp, ARROW_WALL_R)
            alive = alive & ~walled

        def arrow_touch(rel, tr):
            lx, ly = ((rel * d[:, :, None]).sum(-1), (rel * across[:, :, None]).sum(-1))
            half = torch.where(bar, ARROW_BAR_HALF, ARROW_HALF)[..., None]
            back = torch.where(bar, ARROW_BAR_BACK, ARROW_BACK)[..., None]
            thick = torch.where(bar, ARROW_BAR_R, ARROW_R)[..., None]
            best = None
            for side in (-1.0, 1.0):
                bx, by_ = (-back, side * half)
                t = ((lx * bx + ly * by_) / (bx * bx + by_ * by_)).clamp(0.0, 1.0)
                g = ((lx - t * bx) ** 2 + (ly - t * by_) ** 2).sqrt()
                best = g if best is None else torch.minimum(best, g)
            return best < thick + tr
        reached = alive[..., None] & arrow_touch(foe_pos - newp[:, :, None], foe_r)
        self._dodge(reached, self.p['sp_damage'], self.p['sp_damage'])
        ins_f = reached & can
        ins_k = alive & core_ok & arrow_touch((core - newp)[:, :, None], c.core_r)[..., 0]
        begin_f, begin_k = (ins_f & ~s['a_inp'], ins_k & ~s['a_inpc'])
        turn = alive & ~bar & (ins_f.any(-1) | ins_k)
        acc_p, acc_c = (torch.where(alive & bar, s['a_ap'] + dt, s['a_ap']), torch.where(alive & bar, s['a_ac'] + dt, s['a_ac']))
        due_p, due_c = (alive & bar & (acc_p >= REPEAT_PLAYERS - 0.0001), alive & bar & (acc_c >= REPEAT_CORE - 0.0001))
        s['a_ap'], s['a_ac'] = (torch.where(due_p, acc_p - REPEAT_PLAYERS, acc_p), torch.where(due_c, acc_c - REPEAT_CORE, acc_c))
        redirect = alive & bar & other & ins_k
        hit_f = begin_f | due_p[..., None] & ins_f
        hit_k = begin_k | due_c & ins_k | redirect
        rep = torch.where(s['a_seen'], REPEAT_DAMAGE, 1.0)
        s['a_seen'], s['a_seenc'] = (s['a_seen'] | hit_f, s['a_seenc'] | hit_k)
        s['a_inp'], s['a_inpc'] = (ins_f, ins_k)
        both = torch.cat([hit_f, hit_k[..., None]], -1)
        count = s['a_n'][..., None] + both.float().cumsum(-1)
        null = both & (count > ARROW_CAP)
        s['a_n'] = s['a_n'] + both.float().sum(-1)
        null_f, null_k = (null[..., :T], null[..., T])
        null_mul_f = (ARROW_DMG[0] / (ARROW_DMG[0] + ARROW_DMG[1] * power))[..., None]
        null_mul_k = ARROW_CORE[0] / (ARROW_CORE[0] + ARROW_CORE[1] * power)
        left_pt, right_pt = (newp - across * ARROW_CHECK, newp + across * ARROW_CHECK)
        dirL, dirR = (self._rot(d, torch.full_like(d[..., 0], -ARROW_SPLIT)), self._rot(d, torch.full_like(d[..., 0], ARROW_SPLIT)))
        to_left = (foe_pos - left_pt[:, :, None]).norm(dim=-1) < (foe_pos - right_pt[:, :, None]).norm(dim=-1)
        arrow_dir_f = torch.where(to_left[..., None], dirL[:, :, None], dirR[:, :, None])
        core_left = (core - left_pt).norm(dim=-1) < (core - right_pt).norm(dim=-1)
        arrow_dir_k = torch.where(core_left[..., None], dirL, dirR)
        life = torch.where(alive, (left - dt).clamp(min=0), left)
        life = torch.where(turn, BAR_LIFE, life)
        speed = torch.where(turn, BAR_SPEED, v)
        life = torch.where(alive & ~turn & (life <= 0.0001), 0.0, life)
        life = torch.where(walled, 0.0, life)
        s['a_bar'] = (bar | turn) & (life > 0.0001)
        keep_seen = s['a_bar'][..., None]
        s['a_seen'], s['a_inp'] = (s['a_seen'] & keep_seen, s['a_inp'] & keep_seen)
        s['a_seenc'], s['a_inpc'] = (s['a_seenc'] & s['a_bar'], s['a_inpc'] & s['a_bar'])
        s['fly'] = torch.cat([s['fly'][:, :, :ARROW_SLOT], torch.where(alive[..., None], newp, p0)[:, :, None], s['fly'][:, :, ARROW_SLOT + 1:]], 2)
        s['flyt'] = torch.cat([s['flyt'][..., :ARROW_SLOT], life[..., None], s['flyt'][..., ARROW_SLOT + 1:]], -1)
        s['flyv'] = torch.cat([s['flyv'][..., :ARROW_SLOT], torch.where(a & (life > 0.0001), speed, 0.0)[..., None], s['flyv'][..., ARROW_SLOT + 1:]], -1)
        prim_foe, prim_core = (b_foe | hit_p_sh, b_core | hit_c_sh)
        hd_T = hd[:, :, None].expand(-1, -1, T, -1)
        pm_f = torch.where(b_foe, torch.where(sweet_f, 1.0, BEAM_SOUR), bar_mul.expand(-1, -1, T))
        pm_c = torch.where(b_core, torch.where(sweet_c, 1.0, BEAM_SOUR_CORE), bar_core_mul)
        self.asher_rep = torch.stack([oneT, oneT, rep], 2)
        self.asher_null = (null_f, null_k)
        return dict(core=torch.stack([prim_core, d_core, hit_k], -1), core_dir=torch.stack([torch.where(b_core[..., None], beam_dir_c, sh_core_dir), hd, arrow_dir_k], 2), foe=torch.stack([prim_foe, d_foe, hit_f], 2), foe_dir=torch.stack([torch.where(b_foe[..., None], beam_dir_f, bump), hd_T, arrow_dir_f], 2), foe_mul=torch.stack([pm_f, oneT, torch.where(null_f, null_mul_f, 1.0)], 2), foe_light=torch.stack([torch.where(b_foe, ~sweet_f, ~noneT), noneT, noneT], 2), core_mul=torch.stack([pm_c, one, torch.where(null_k, null_mul_k, 1.0)], -1), core_light=torch.stack([torch.where(b_core, ~sweet_c, ~none), none, none], -1))

    def octavia_haste(self):
        amp = self.km['run_amp'] if self.builds and hasattr(self, 'km') else 1.0
        return FLOW_HASTE * self.s['o_stk'] * amp

    def octavia_speed(self):
        haste = self.haste if self.builds and hasattr(self, 'haste') else 0.0
        return soft_speed(self.tables['speed'][self.who] * (1 + haste + self.octavia_haste()))

    def octavia_slowed(self, speed):
        return torch.where(self.s['o_slow'] > 0.0001, speed * BOOM_SLOW, speed)

    def octavia_cast(self, onehot, special):
        s, o = (self.s, self.is_octavia)
        fs = onehot[..., 2] & o
        s['o_fs'] = s['o_fs'] | fs
        s['o_rem'] = torch.where(fs, FLOW_TIME, s['o_rem'])
        s['o_stk'] = torch.where(fs, FLOW_STACKS, s['o_stk'])
        s['o_acc'] = torch.where(fs, 0.0, s['o_acc'])
        bd = special & o
        s['o_bd'] = s['o_bd'] | bd
        s['o_bd_t'] = torch.where(bd, 0.0, s['o_bd_t'])
        s['o_bd_n'] = torch.where(bd, 0.0, s['o_bd_n'])

    def octavia_knocks(self, strike_core, fly):
        n = fly['foe'][:, :, 0].float().sum(-1) + fly['foe'][:, :, 2].float().sum(-1)
        if FLOW_EXTENDS_ON == 'all':
            n = n + strike_core.float() + fly['core'][..., 0].float() + fly['core'][..., 2].float()
        self._o_hits = n * self.is_octavia

    def octavia_end(self):
        s, dt, o = (self.s, self.c.dt, self.is_octavia)
        s['o_slow'] = (s['o_slow'] - dt).clamp(min=0)
        hits = getattr(self, '_o_hits', None)
        hits = torch.zeros_like(s['o_rem']) if hits is None else hits
        was = s['o_fs'] & o
        on = was & (s['dead'] <= 0)
        s['o_rem'] = torch.where(on, s['o_rem'] + hits * FLOW_ADD, s['o_rem'])
        acc = torch.where(on, s['o_acc'] + dt, 0.0)
        tick = on & (acc >= FLOW_TICK - 0.0001)
        s['o_acc'] = torch.where(tick, acc - FLOW_TICK, acc)
        rem = torch.where(tick, torch.minimum(s['o_rem'] - FLOW_TICK, torch.full_like(acc, FLOW_TIME)), s['o_rem'])
        over = tick & (rem <= FLOW_END)
        s['o_stk'] = torch.where(tick & ~over, s['o_stk'] + FLOW_STEP, s['o_stk'])
        s['o_rem'] = rem
        off = was & (over | ~on)
        s['o_fs'] = s['o_fs'] & ~off
        s['o_stk'] = torch.where(off, 0.0, s['o_stk'])
        s['cd'] = torch.cat([s['cd'][..., :2], torch.where(was, self.cooldown[..., 2], s['cd'][..., 2])[..., None]], -1)
        self._o_hits = None

    def octavia_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        o, slot, dev = (self.is_octavia, torch.arange(SLOTS, device=self.device), self.device)
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core_ok = ~blocked
        none, noneT = (torch.zeros(n, P, dtype=torch.bool, device=dev), torch.zeros(n, P, T, dtype=torch.bool, device=dev))
        one, oneT = (torch.ones(n, P, device=dev), torch.ones(n, P, T, device=dev))
        unit = lambda rel, fall: torch.where((rel.norm(dim=-1) > 0.001)[..., None], rel / rel.norm(dim=-1, keepdim=True).clamp(min=0.001), fall)
        life = self.k('boom_life', BOOM_LIFE)
        release = (s['act'][..., 1] > 0.0001) & (s['act'][..., 1] <= dt + 0.0001) & free & o
        aim = s['adir'][:, :, 1]
        self._put(release[..., None] & (slot == BOOM_SLOT), s['pos'], aim, BOOM_SPEED, life)
        s['o_n'] = torch.where(release, 0.0, s['o_n'])
        s['o_seen'], s['o_seenc'] = (s['o_seen'] & ~release[..., None], s['o_seenc'] & ~release)
        alive = (s['flyt'][..., BOOM_SLOT] > 0.0001) & o
        p0, d = (s['fly'][:, :, BOOM_SLOT], s['flyd'][:, :, BOOM_SLOT])
        go = BOOM_SPEED * torch.minimum(s['flyt'][..., BOOM_SLOT], torch.full_like(s['o_n'], dt)) * alive
        tf = torch.where(alive[..., None], sweep(p0[:, :, None], d[:, :, None], go[..., None], foe_pos, BOOM_R + foe_r), INF)
        tc = torch.where(alive, sweep(p0, d, go, s['core'][:, None], BOOM_R + c.core_r), INF)
        new_f, new_c = ((tf < INF) & ~s['o_seen'], (tc < INF) & ~s['o_seenc'])
        self._dodge(new_f, self.damage[..., 1], self.player_kb[..., 1])
        hit_f, hit_c = (new_f & can, new_c & core_ok)
        s['o_seen'], s['o_seenc'] = (s['o_seen'] | new_f, s['o_seenc'] | new_c)
        ckey = torch.full_like(tc, -1.0) if BOOM_TIE_ORDER == 'core' else tc
        keys = torch.cat([torch.where(hit_c, ckey, INF)[..., None], torch.where(hit_f, tf, INF)], -1)
        rank = keys.argsort(-1).argsort(-1).float()
        got = torch.cat([hit_c[..., None], hit_f], -1)
        later = got & (s['o_n'][..., None] + rank >= 1)
        s['o_n'] = s['o_n'] + got.float().sum(-1)
        s['fly'] = torch.cat([s['fly'][:, :, :BOOM_SLOT], torch.where(alive[..., None], p0 + d * go[..., None], p0)[:, :, None], s['fly'][:, :, BOOM_SLOT + 1:]], 2)
        flyt = torch.where(alive, (s['flyt'][..., BOOM_SLOT] - dt).clamp(min=0), s['flyt'][..., BOOM_SLOT])
        s['flyt'] = torch.cat([s['flyt'][..., :BOOM_SLOT], flyt[..., None], s['flyt'][..., BOOM_SLOT + 1:]], -1)
        s['o_slow'] = torch.where(self._victims(hit_f).any(-1), BOOM_SLOW_TIME, s['o_slow'])
        rel = foe_pos - s['pos'][:, :, None]
        b_dir = torch.where(later[..., 1:, None], unit(rel, aim[:, :, None]), aim[:, :, None])
        c_dir = torch.where(later[..., 0, None], unit(s['core'][:, None] - s['pos'], aim), aim)
        alive_o = o & (s['dead'] <= 0)
        s['o_bd'] = s['o_bd'] & alive_o & (s['o_bd_n'] < BD_PULSES)
        started = s['o_bd']
        t_now = torch.where(started, s['o_bd_t'] + dt, s['o_bd_t'])
        due = started & (t_now >= BD_FIRST + BD_GAP * s['o_bd_n'] - 0.0001)
        s['o_bd_t'] = t_now
        s['o_bd_n'] = s['o_bd_n'] + due.float()
        s['o_pv_at'] = torch.where(due[..., None], s['pos'], s['o_pv_at'])
        s['o_pv_t'] = torch.where(due, BD_LIFE, s['o_pv_t'])
        s['o_pv_seen'], s['o_pv_seenc'] = (s['o_pv_seen'] & ~due[..., None], s['o_pv_seenc'] & ~due)
        s['o_bd'] = s['o_bd'] & (s['o_bd_n'] < BD_PULSES)
        vol = (s['o_pv_t'] > 0.0001) & alive_o
        grow = self.grow if BD_SIZE_SCALES and self.builds and hasattr(self, 'grow') else torch.ones(n, P, device=dev)
        if BD_SIZE_SCALES and self.has_era and (not self.builds):
            grow = grow * self.era_scale()
        at = s['o_pv_at']
        pd = foe_pos - at[:, :, None]
        p_new = vol[..., None] & (pd.norm(dim=-1) < BD_R * grow[..., None] + foe_r) & ~s['o_pv_seen']
        self._dodge(p_new, self.p['sp_damage'], self.p['sp_push'])
        p_foe = p_new & can
        pc = s['core'][:, None] - at
        p_core = vol & (pc.norm(dim=-1) < BD_R * grow + c.core_r) & ~s['o_pv_seenc'] & core_ok
        s['o_pv_seen'] = s['o_pv_seen'] | p_new
        s['o_pv_seenc'] = s['o_pv_seenc'] | vol & (pc.norm(dim=-1) < BD_R * grow + c.core_r)
        s['o_pv_t'] = (s['o_pv_t'] - dt).clamp(min=0)
        fall = s['sdir']
        p_dir, pc_dir = (unit(pd, fall[:, :, None]), unit(pc, fall))
        z2 = torch.zeros_like(aim)
        zT = torch.zeros_like(rel)
        return dict(core=torch.stack([hit_c, none, p_core], -1), core_dir=torch.stack([c_dir, z2, pc_dir], 2), foe=torch.stack([hit_f, noneT, p_foe], 2), foe_dir=torch.stack([b_dir, zT, p_dir], 2), foe_mul=torch.stack([torch.where(later[..., 1:], BOOM_LATER, 1.0), oneT, oneT], 2), foe_light=torch.stack([later[..., 1:], noneT, noneT], 2), core_mul=torch.stack([torch.where(later[..., 0], BOOM_LATER, 1.0), one, one], -1), core_light=torch.stack([later[..., 0], none, none], -1))

    def _drekar_shape(self):
        k = SHOTGUN_X_SCALE
        segs = [((ra[0], ra[1] * k), (fa[0], fa[1] * k), SHOT_LONG_R) for ra, fa in SHOT_LONG]
        segs += [((x, y * k), (x, y * k), SHOT_SMALL_R) for x, y in SHOT_SMALL]
        segs += [((0.0, 0.0), (0.0, 0.0), SHOT_BODY_R)]
        dev = self.device
        A = torch.tensor([x[0] for x in segs], device=dev)
        B = torch.tensor([x[1] for x in segs], device=dev)
        R = torch.tensor([x[2] for x in segs], device=dev)
        return (A, B, R)

    def _in_cone(self, rel, tr, aim, g):
        A, B, R = self._drekar_shape()
        side = torch.stack([-aim[..., 1], aim[..., 0]], -1)
        p = torch.stack([(rel * aim[:, :, None]).sum(-1) / g[..., None], (rel * side[:, :, None]).sum(-1)], -1)
        ab = B - A
        t = (((p[..., None, :] - A) * ab).sum(-1) / (ab * ab).sum(-1).clamp(min=1e-06)).clamp(0.0, 1.0)
        dist = (p[..., None, :] - (A + t[..., None] * ab)).norm(dim=-1)
        tr = tr[..., None] if torch.is_tensor(tr) else tr
        return (dist < R + tr).any(-1)

    def drekar_haste(self):
        amp = self.km['run_amp'] if self.builds and hasattr(self, 'km') else 1.0
        return CLOAK_HASTE * amp

    def drekar_speed(self):
        haste = self.haste if self.builds and hasattr(self, 'haste') else 0.0
        return soft_speed(self.tables['speed'][self.who] * (1 + haste + self.drekar_haste()))

    def drekar_slowed(self, speed):
        return torch.where(self.s['d_slow'] > 0.0001, speed * BOLT_SLOW, speed)

    def drekar_strike_mul(self):
        return 1 + AMP_CORE * (self.s['d_amp'] == 1)

    def drekar_max_charges(self):
        base = torch.full_like(self.s['d_used'], SHOT_MAX)
        return base + self.has('Primetime').float() if self.builds and DREKAR_PRIMETIME_CHARGE else base

    def drekar_masks(self, ready):
        s, d = (self.s, self.is_drekar)
        have = (s['d_used'] < self.drekar_max_charges() - 0.0001) | ~d
        shut = d & (s['act'][..., 1] > 0.0001)
        return torch.cat([ready[..., :1], ready[..., 1:2] & have[..., None], ready[..., 2:] & ~shut[..., None]], -1)

    def drekar_cd_seen(self, cd):
        s, d = (self.s, self.is_drekar)
        none = d & (s['d_used'] >= self.drekar_max_charges() - 0.0001)
        wait = torch.maximum(cd[..., 1], s['d_ct'] / SHOT_RECHARGE * self.cooldown[..., 1])
        return torch.cat([cd[..., :1], torch.where(none, wait, cd[..., 1])[..., None], cd[..., 2:]], -1)

    def drekar_cast(self, onehot, special, evade):
        s, d = (self.s, self.is_drekar)
        strike, shot, cloak, bolt = (onehot[..., 0] & d, onehot[..., 1] & d, onehot[..., 2] & d, special & d)
        brk = strike | shot | bolt | evade & d
        window = (s['d_cl'] > 0.0001) | (s['d_gr'] > 0.0001)
        arm = torch.where(strike, 1.0, torch.where(shot, 2.0, torch.where(bolt, 4.0, 0.0)))
        s['d_amp'] = torch.where(brk & window & (arm > 0), arm, s['d_amp'])
        s['d_gr'] = torch.where(brk & (s['d_cl'] > 0.0001), CLOAK_GRACE, s['d_gr'])
        s['d_cl'] = torch.where(brk, 0.0, torch.where(cloak, CLOAK_TIME, s['d_cl']))
        s['d_gr'] = torch.where(cloak, 0.0, s['d_gr'])
        full = s['d_used'] <= 0.0001
        s['d_ct'] = torch.where(shot & full, SHOT_RECHARGE, s['d_ct'])
        s['d_used'] = torch.where(shot, s['d_used'] + 1, s['d_used'])
        gap = torch.where(shot, SHOT_GAP, s['cd'][..., 1])
        s['cd'] = torch.cat([s['cd'][..., :1], gap[..., None], s['cd'][..., 2:]], -1)

    def drekar_end(self):
        s, dt, d = (self.s, self.c.dt, self.is_drekar)
        dead = s['dead'] > 0
        cl0 = s['d_cl']
        cl = (cl0 - dt).clamp(min=0)
        s['d_gr'] = torch.where((cl0 > 0.0001) & (cl <= 0.0001), CLOAK_GRACE, (s['d_gr'] - dt).clamp(min=0))
        s['d_cl'] = cl
        bullets = (s['flyt'][..., :SHOT_N] > 0.0001).any(-1)
        bolt = s['flyt'][..., BOLT_SLOT] > 0.0001
        amp = s['d_amp']
        over = (amp == 1) & (s['act'][..., 0] <= 0.0001) | (amp == 2) & (s['act'][..., 1] <= 0.0001) & ~bullets | (amp == 4) & (s['sp'] <= 0.0001) & ~bolt
        s['d_amp'] = torch.where(over | dead & d, 0.0, amp)
        s['d_cl'] = torch.where(dead & d, 0.0, s['d_cl'])
        s['d_gr'] = torch.where(dead & d, 0.0, s['d_gr'])
        used, ct = (s['d_used'], s['d_ct'])
        run = used > 0.0001
        ct = torch.where(run, ct - dt, ct)
        back = run & (ct <= 0.0001)
        used = torch.where(back, used - 1, used)
        s['d_ct'] = torch.where(back, torch.where(used > 0.0001, SHOT_RECHARGE, 0.0), ct)
        s['d_used'] = used
        s['d_dt'] = (s['d_dt'] - dt).clamp(min=0)
        gone = s['d_dt'] <= 0.0001
        s['d_don_f'] = s['d_don_f'] & ~gone[..., None]
        s['d_don_c'] = s['d_don_c'] & ~gone
        s['d_slow'] = torch.where(dead, 0.0, (s['d_slow'] - dt).clamp(min=0))
        b0 = s['d_burn']
        on = (b0 > 0.0001) & ~dead
        acc = torch.where(on, s['d_bacc'] + dt, 0.0)
        tick = on & (acc >= BURN_TICK - 0.0001)
        s['d_bacc'] = torch.where(tick, acc - BURN_TICK, acc)
        floor = 0.0 if DREKAR_BURN_STAGGERS else BURN_FLOOR
        s['stagger'] = torch.where(tick, (s['stagger'] - s['d_bdmg']).clamp(min=floor), s['stagger'])
        if DREKAR_BURN_STAGGERS:
            s['staggered'] = s['staggered'] | tick & (s['stagger'] <= 0)
        s['d_burn'] = torch.where(dead, 0.0, (b0 - dt).clamp(min=0))

    def _drekar_burn(self, new, left, slow_time, power):
        s = self.s
        T = self.T
        per = lambda x: self._victims(x[..., None].expand(-1, -1, T))
        got = self._victims(new)
        hit = got.any(-1)
        burn = (got * per(left)).amax(-1)
        slow = (got * per(slow_time)).amax(-1)
        dmg = (got * per(BURN_BASE + BURN_RATIO * power)).amax(-1)
        s['d_bacc'] = torch.where(hit & (s['d_burn'] <= 0.0001), 0.0, s['d_bacc'])
        s['d_burn'] = torch.where(hit, torch.maximum(s['d_burn'], burn), s['d_burn'])
        s['d_bdmg'] = torch.where(hit, torch.maximum(s['d_bdmg'], dmg), s['d_bdmg'])
        s['d_slow'] = torch.where(hit, torch.maximum(s['d_slow'], slow), s['d_slow'])

    def _drekar_first(self, c0, d, length, alive, foe_pos, foe_r, can, core_ok, radius):
        c = self.c
        tf = torch.where(alive[..., None], sweep(c0[:, :, None], d[:, :, None], length[..., None], foe_pos, radius + foe_r), INF)
        tc = torch.where(alive, sweep(c0, d, length, self.s['core'][:, None], radius + c.core_r), INF)
        keys = torch.cat([torch.where(core_ok, tc, INF)[..., None], torch.where(can, tf, INF)], -1)
        order = torch.arange(keys.shape[-1], device=self.device, dtype=keys.dtype) * 0.001
        keys = keys + (order if DREKAR_TIE_ORDER == 'core' else order.flip(-1))
        best, idx = keys.min(-1)
        one = torch.nn.functional.one_hot(idx, keys.shape[-1]).bool() & (best < INF)[..., None]
        return (tf, tc, one)

    def drekar_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        d, dev = (self.is_drekar, self.device)
        alive_d = d & (s['dead'] <= 0)
        slot = torch.arange(SLOTS, device=dev)
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core_ok = ~blocked
        none, noneT = (torch.zeros(n, P, dtype=torch.bool, device=dev), torch.zeros(n, P, T, dtype=torch.bool, device=dev))
        one, oneT = (torch.ones(n, P, device=dev), torch.ones(n, P, T, device=dev))
        z2, zT2 = (torch.zeros(n, P, 2, device=dev), torch.zeros(n, P, T, 2, device=dev))
        g = self.grow if self.builds and hasattr(self, 'grow') else one
        aim = s['adir'][:, :, 1]
        side = torch.stack([-aim[..., 1], aim[..., 0]], -1)
        p_amp = torch.where(s['d_amp'] == 2, 1 + AMP_PLAYER, 1.0)
        p_amp_c = torch.where(s['d_amp'] == 2, 1 + AMP_CORE, 1.0)
        b_amp = torch.where(s['d_amp'] == 4, 1 + AMP_PLAYER, 1.0)
        b_amp_c = torch.where(s['d_amp'] == 4, 1 + AMP_CORE, 1.0)
        left = s['act'][..., 1]
        fire = (left > SHOT_ROOT - SHOT_FIRE + 0.0001) & (left <= SHOT_ROOT - SHOT_FIRE + dt + 0.0001) & alive_d
        s['d_seen_f'], s['d_seen_c'] = (s['d_seen_f'] & ~fire[..., None], s['d_seen_c'] & ~fire)
        life = self.k('shot_life', SHOT_LIFE) if DREKAR_AMP_ON_SPAWNED else SHOT_LIFE
        k = SHOTGUN_X_SCALE
        for i in range(SHOT_N):
            ang = math.radians(SHOT_ANGLES[i])
            co, si = (math.cos(ang), math.sin(ang))
            dirv = torch.stack([aim[..., 0] * co - aim[..., 1] * si, aim[..., 0] * si + aim[..., 1] * co], -1)
            at = s['pos'] + aim * (SHOT_FWD[i] * g)[..., None] + side * (SHOT_LAT[i] * k)
            self._put(fire[..., None] & (slot == i), at, dirv, SHOT_SPEED, life)
        seen_f, seen_c = (s['d_seen_f'], s['d_seen_c'])
        hit_f, hit_c = (noneT.clone(), none.clone())
        dir_f, dir_c = (zT2.clone(), z2.clone())
        mul_f, mul_c = (oneT.clone(), one.clone())
        lt_f, lt_c = (noneT.clone(), none.clone())

        def bullets(spawn):
            nonlocal seen_f, seen_c, hit_f, hit_c, dir_f, dir_c, mul_f, mul_c, lt_f, lt_c
            for i in range(SHOT_N):
                alive = (s['flyt'][..., i] > 0.0001) & d
                if spawn:
                    alive = alive & fire
                    length = torch.zeros_like(one)
                else:
                    length = SHOT_SPEED * torch.minimum(s['flyt'][..., i], torch.full_like(one, dt)) * alive
                p0, dd = (s['fly'][:, :, i], s['flyd'][:, :, i])
                tf, tc, oh = self._drekar_first(p0 - dd * SHOT_BACK, dd, length, alive, foe_pos, foe_r, can, core_ok, SHOT_R)
                listed = torch.cat([seen_c[..., None], seen_f], -1)
                self._dodge((tf < INF) & ~seen_f & alive[..., None], self.damage[..., 1], self.player_kb[..., 1])
                new = oh & ~listed
                dead_bullet = oh.any(-1)
                push = dd if SHOT_PUSH_DIR == 'bullet' else aim
                hit_c, hit_f = (hit_c | new[..., 0], hit_f | new[..., 1:])
                dir_c = torch.where(new[..., 0, None], push, dir_c)
                dir_f = torch.where(new[..., 1:, None], push[:, :, None], dir_f)
                mul_f = torch.where(new[..., 1:], SHOT_MUL * p_amp[..., None], mul_f)
                mul_c = torch.where(new[..., 0], SHOT_CORE_MUL * p_amp_c, mul_c)
                lt_f, lt_c = (lt_f | new[..., 1:], lt_c | new[..., 0])
                seen_c, seen_f = (seen_c | new[..., 0], seen_f | new[..., 1:])
                if not spawn:
                    s['fly'] = torch.cat([s['fly'][:, :, :i], (p0 + dd * (length * ~dead_bullet)[..., None])[:, :, None], s['fly'][:, :, i + 1:]], 2)
                s['flyt'] = torch.cat([s['flyt'][..., :i], torch.where(dead_bullet, 0.0, s['flyt'][..., i])[..., None], s['flyt'][..., i + 1:]], -1)
        if SHOT_BULLETS_FIRST:
            bullets(True)
        rel_f, rel_c = (foe_pos - s['pos'][:, :, None], (s['core'][:, None] - s['pos'])[:, :, None])
        in_f = fire[..., None] & self._in_cone(rel_f, foe_r, aim, g)
        in_c = fire & self._in_cone(rel_c, c.core_r, aim, g)[..., 0]
        self._dodge(in_f & ~seen_f, self.damage[..., 1], self.player_kb[..., 1])
        v_f, v_c = (in_f & can & ~seen_f, in_c & core_ok & ~seen_c)
        hit_f, hit_c = (hit_f | v_f, hit_c | v_c)
        dir_f, dir_c = (torch.where(v_f[..., None], aim[:, :, None], dir_f), torch.where(v_c[..., None], aim, dir_c))
        mul_f, mul_c = (torch.where(v_f, p_amp[..., None], mul_f), torch.where(v_c, p_amp_c, mul_c))
        seen_f, seen_c = (seen_f | v_f, seen_c | v_c)
        bullets(False)
        for i in range(SHOT_N):
            alive = (s['flyt'][..., i] > 0.0001) & d
            s['flyt'] = torch.cat([s['flyt'][..., :i], torch.where(alive, (s['flyt'][..., i] - dt).clamp(min=0), s['flyt'][..., i])[..., None], s['flyt'][..., i + 1:]], -1)
        s['d_seen_f'], s['d_seen_c'] = (seen_f, seen_c)
        sp = s['sp']
        release = (sp > 0.0001) & (sp <= dt + 0.0001) & alive_d
        s['d_bs_f'], s['d_bs_c'] = (s['d_bs_f'] & ~release[..., None], s['d_bs_c'] & ~release)
        s['d_don_f'], s['d_don_c'] = (s['d_don_f'] & ~release[..., None], s['d_don_c'] & ~release)
        s['d_dt'] = torch.where(release, 0.0, s['d_dt'])
        blife = self.k('bolt_life', BOLT_LIFE) if DREKAR_AMP_ON_SPAWNED else BOLT_LIFE
        self._put(release[..., None] & (slot == BOLT_SLOT), s['pos'] + s['sdir'] * BOLT_AHEAD, s['sdir'], BOLT_SPEED, blife)
        alive = (s['flyt'][..., BOLT_SLOT] > 0.0001) & d
        p0, dd = (s['fly'][:, :, BOLT_SLOT], s['flyd'][:, :, BOLT_SLOT])
        go = BOLT_SPEED * torch.minimum(s['flyt'][..., BOLT_SLOT], torch.full_like(one, dt)) * alive
        tf, tc, oh = self._drekar_first(p0 - dd * BOLT_BACK, dd, go, alive, foe_pos, foe_r, can, core_ok, BOLT_R)
        self._dodge((tf < INF) & alive[..., None], self.p['sp_damage'], self.p['sp_push'])
        bh_c, bh_f = (oh[..., 0], oh[..., 1:])
        ended = oh.any(-1)
        s['fly'] = torch.cat([s['fly'][:, :, :BOLT_SLOT], (p0 + dd * (go * ~ended)[..., None])[:, :, None], s['fly'][:, :, BOLT_SLOT + 1:]], 2)
        flyt = torch.where(ended, 0.0, torch.where(alive, (s['flyt'][..., BOLT_SLOT] - dt).clamp(min=0), s['flyt'][..., BOLT_SLOT]))
        s['flyt'] = torch.cat([s['flyt'][..., :BOLT_SLOT], flyt[..., None], s['flyt'][..., BOLT_SLOT + 1:]], -1)
        s['d_bs_f'], s['d_bs_c'] = (s['d_bs_f'] | bh_f, s['d_bs_c'] | bh_c)
        carry_c = bh_c if BOLT_DISC_ON_CORE else none
        s['d_dt'] = torch.where(ended & (bh_f.any(-1) | carry_c), AREA_LIFE, s['d_dt'])
        s['d_don_f'], s['d_don_c'] = (s['d_don_f'] | bh_f, s['d_don_c'] | carry_c)
        power = self.p['power']
        self._drekar_burn(bh_f, s['d_dt'], torch.full_like(one, BOLT_SLOW_TIME), power)
        for _ in range(2):
            live = (s['d_dt'] > 0.0001) & d
            car_f = s['d_don_f'] & can & live[..., None]
            car_c = s['d_don_c'] & core_ok & live
            between = (foe_pos[:, :, :, None] - foe_pos[:, :, None, :]).norm(dim=-1)
            near = (car_f[..., None] & (between < AREA_R + foe_r[:, :, None, :])).any(2)
            near = near | car_c[..., None] & ((foe_pos - s['core'][:, None, None]).norm(dim=-1) < AREA_R + foe_r)
            new = near & ~s['d_bs_f'] & can & live[..., None]
            s['d_bs_f'], s['d_don_f'] = (s['d_bs_f'] | new, s['d_don_f'] | new)
            self._drekar_burn(new, s['d_dt'], s['d_dt'], power)
        sp_f, sp_c = (bh_f & can, bh_c & core_ok)
        sp_mul = torch.where(sp_f, b_amp[..., None], 1.0)
        sp_cmul = torch.where(sp_c, b_amp_c, 1.0)
        return dict(core=torch.stack([hit_c, none, sp_c], -1), core_dir=torch.stack([dir_c, z2, s['sdir']], 2), foe=torch.stack([hit_f, noneT, sp_f], 2), foe_dir=torch.stack([dir_f, zT2, s['sdir'][:, :, None].expand(-1, -1, T, -1)], 2), foe_mul=torch.stack([mul_f, oneT, sp_mul], 2), foe_light=torch.stack([lt_f, noneT, noneT], 2), core_mul=torch.stack([mul_c, one, sp_cmul], -1), core_light=torch.stack([lt_c, none, none], -1))

    def _kv(self, name, default):
        v = self.k(name, default)
        return v[..., 0] if torch.is_tensor(v) else torch.full((self.n, self.P), float(v), device=self.device)

    def _aimi_shape(self):
        segs = []
        for lat, fwd, yaw, hh in SWIPE_LONG:
            a = math.radians(abs(yaw))
            ax = (math.cos(a), math.copysign(math.sin(a), lat) if yaw != 0 else 0.0)
            reach = hh - SWIPE_R
            segs.append(((fwd - reach * ax[0], lat - reach * ax[1]), (fwd + reach * ax[0], lat + reach * ax[1]), SWIPE_R))
        for (f0, l0), (f1, l1) in SWIPE_ENDS:
            length = math.hypot(f1 - f0, l1 - l0)
            u = ((f1 - f0) / length, (l1 - l0) / length)
            segs.append(((f0 + SWIPE_R * u[0], l0 + SWIPE_R * u[1]), (f1 - SWIPE_R * u[0], l1 - SWIPE_R * u[1]), SWIPE_R))
        segs.append(((SWIPE_BODY_AT, 0.0), (SWIPE_BODY_AT, 0.0), SWIPE_BODY_R))
        dev = self.device
        A = torch.tensor([x[0] for x in segs], device=dev)
        B = torch.tensor([x[1] for x in segs], device=dev)
        R = torch.tensor([x[2] for x in segs], device=dev)
        return (A, B, R)

    def _in_wedge(self, rel, tr, aim, g):
        A, B, R = self._aimi_shape()
        side = torch.stack([-aim[..., 1], aim[..., 0]], -1)
        p = torch.stack([((rel * aim[:, :, None]).sum(-1) + SWIPE_BEHIND) / g[..., None], (rel * side[:, :, None]).sum(-1)], -1)
        ab = B - A
        t = (((p[..., None, :] - A) * ab).sum(-1) / (ab * ab).sum(-1).clamp(min=1e-06)).clamp(0.0, 1.0)
        dist = (p[..., None, :] - (A + t[..., None] * ab)).norm(dim=-1)
        tr = tr[..., None] if torch.is_tensor(tr) else tr
        return (dist < R + tr).any(-1)

    def _pop_radius(self, age, life):
        amp = life / POP_LIFE - 1.0
        frac = (age / life).clamp(0.0, 1.0)
        return POP_R * (POP_MIN_SCALE + (POP_MAX_SCALE + amp - POP_MIN_SCALE) * frac)

    def aimi_blink_max(self):
        return self._kv('aimi_blink_max', SWIPE_MAX) if AIMI_BLINK_RANGE_SCALES else torch.full((self.n, self.P), SWIPE_MAX, device=self.device)

    def aimi_recast_open(self):
        s = self.s
        f = s['flyt'][..., POP_SLOT]
        return self.is_aimi & (f > 0.0001) & (self._kv('pop_life', POP_LIFE) - f >= POP_RECAST_AT - 0.0001)

    def aimi_masks(self, ready):
        return torch.cat([ready[..., :1], (ready[..., 1] | self.aimi_recast_open())[..., None], ready[..., 2:]], -1)

    def aimi_loose(self, winding):
        if not AIMI_RECAST_IGNORES_STUN:
            return torch.zeros_like(winding)
        return self.aimi_recast_open() & (self.s['dead'] <= 0) & ~winding

    def aimi_cd_seen(self, cd):
        return torch.cat([cd[..., :1], torch.where(self.aimi_recast_open(), 0.0, cd[..., 1])[..., None], cd[..., 2:]], -1)

    def aimi_cast(self, onehot, special, prev):
        s, a, dev = (self.s, self.is_aimi, self.device)
        cd0, adir0, org0, act0 = prev
        press = onehot[..., 1] & a
        again = press & self.aimi_recast_open()
        first = press & ~again
        s['cd'] = torch.cat([s['cd'][..., :1], torch.where(again, cd0[..., 1], s['cd'][..., 1])[..., None], s['cd'][..., 2:]], -1)
        s['act'] = torch.cat([s['act'][..., :1], torch.where(again, act0[..., 1], s['act'][..., 1])[..., None], s['act'][..., 2:]], -1)
        s['adir'] = torch.cat([s['adir'][:, :, :1], torch.where(again[..., None], adir0[:, :, 1], s['adir'][:, :, 1])[:, :, None], s['adir'][:, :, 2:]], 2)
        s['org'] = torch.cat([s['org'][:, :, :1], torch.where(again[..., None], org0[:, :, 1], s['org'][:, :, 1])[:, :, None], s['org'][:, :, 2:]], 2)
        slot = torch.arange(SLOTS, device=dev)
        life = self._kv('pop_life', POP_LIFE)
        r = self._pop_radius(life - s['flyt'][..., POP_SLOT], life)
        s['ai_bt'] = torch.where(again, POP_BURST_LIFE, s['ai_bt'])
        s['ai_at'] = torch.where(again[..., None], s['fly'][:, :, POP_SLOT], s['ai_at'])
        s['ai_r'] = torch.where(again, r, s['ai_r'])
        s['ai_seen'], s['ai_seenc'] = (s['ai_seen'] & ~again[..., None], s['ai_seenc'] & ~again)
        s['flyt'][..., POP_SLOT] = torch.where(again, 0.0, s['flyt'][..., POP_SLOT])
        self._put(first[..., None] & (slot == POP_SLOT), s['pos'], s['adir'][:, :, 1], POP_SPEED, life[..., None])
        sent = special & a
        tl = self._kv('turret_life', TURRET_LIFE)[..., None] if AIMI_CREATION_TIME_SCALES_TURRET else TURRET_LIFE
        self._put(sent[..., None] & (slot == TURRET_SLOT), s['pos'] - s['sdir'] * CANNON_BEHIND, s['sdir'], 0.0, tl)
        s['ai_tn'] = torch.where(sent, 0.0, s['ai_tn'])

    @staticmethod
    def _box_touch(c0, d, length, tpos, tr, half_len, half_w):
        rel = tpos - c0
        u = (rel * d).sum(-1)
        v = (rel[..., 1] * d[..., 0] - rel[..., 0] * d[..., 1]).abs()
        over = (v - half_w).clamp(min=0)
        tr = tr if torch.is_tensor(tr) else torch.as_tensor(tr, dtype=u.dtype, device=u.device)
        reach = (tr * tr - over * over).clamp(min=0).sqrt()
        near = u - half_len - reach
        ok = (over < tr) & (u >= -half_len - reach) & (near <= length)
        return torch.where(ok, near.clamp(min=0), INF)

    def aimi_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        a, dev = (self.is_aimi, self.device)
        slot = torch.arange(SLOTS, device=dev)
        none, noneT = (torch.zeros(n, P, dtype=torch.bool, device=dev), torch.zeros(n, P, T, dtype=torch.bool, device=dev))
        one, oneT = (torch.ones(n, P, device=dev), torch.ones(n, P, T, device=dev))
        unit = lambda rel, fall: torch.where((rel.norm(dim=-1) > 0.001)[..., None], rel / rel.norm(dim=-1, keepdim=True).clamp(min=0.001), fall)
        full = lambda x: torch.full_like(one, x)
        g = self.grow if self.builds and hasattr(self, 'grow') else one
        if AIMI_KO_CLEARS:
            gone = (a & (s['dead'] > 0))[..., None]
            s['flyt'] = torch.where(gone & (slot <= TURRET_SLOT), 0.0, s['flyt'])
        blink = (s['act'][..., 2] > 0.0001) & (s['act'][..., 2] <= dt + 0.0001) & free & a
        aim = s['adir'][:, :, 2]
        to = s['pos'] + aim * s['far'][..., None]
        to = self._walls(to, self.p['walk_r'], c.walk_x, c.walk_y, c.walk_diag)[0]
        to = self.out_of_solids(to)
        s['pos'] = torch.where(blink[..., None], to, s['pos'])
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        core_ok = ~blocked
        rel_f, rel_c = (foe_pos - s['pos'][:, :, None], (s['core'][:, None] - s['pos'])[:, :, None])
        in_f = blink[..., None] & self._in_wedge(rel_f, foe_r, aim, g)
        in_c = blink & self._in_wedge(rel_c, c.core_r, aim, g)[..., 0]
        self._dodge(in_f, self.damage[..., 2], self.player_kb[..., 2])
        sw_f, sw_c = (in_f & can, in_c & core_ok)
        life = self._kv('pop_life', POP_LIFE)
        f0 = s['flyt'][..., POP_SLOT]
        live = (f0 > 0.0001) & a
        p0, d0 = (s['fly'][:, :, POP_SLOT], s['flyd'][:, :, POP_SLOT])
        step = POP_SPEED * torch.minimum(f0, full(dt)) * live
        if POP_BURSTS_ON_OUTER_WALL:
            tw = self._wall_sweep(p0, d0, step, POP_WALL_R)
            walled = live & (tw < INF)
            run = torch.where(walled, tw, step)
        else:
            walled, run = (none, step)
        f1 = torch.where(live, (f0 - dt).clamp(min=0), f0)
        expired = live & (f1 <= 0.0001)
        end = walled | expired
        age = torch.where(walled, life - f0 + run / POP_SPEED, life - f1)
        s['fly'][:, :, POP_SLOT] = torch.where(live[..., None], p0 + d0 * run[..., None], p0)
        s['flyt'][..., POP_SLOT] = torch.where(end, 0.0, f1)
        s['ai_bt'] = torch.where(end, POP_BURST_LIFE, s['ai_bt'])
        s['ai_at'] = torch.where(end[..., None], s['fly'][:, :, POP_SLOT], s['ai_at'])
        s['ai_r'] = torch.where(end, self._pop_radius(age, life), s['ai_r'])
        s['ai_seen'], s['ai_seenc'] = (s['ai_seen'] & ~end[..., None], s['ai_seenc'] & ~end)
        vol = (s['ai_bt'] > 0.0001) & a
        at, rb = (s['ai_at'], s['ai_r'])
        pd = foe_pos - at[:, :, None]
        p_new = vol[..., None] & (pd.norm(dim=-1) < rb[..., None] + foe_r) & ~s['ai_seen']
        self._dodge(p_new, self.damage[..., 1], self.player_kb[..., 1])
        pop_f = p_new & can
        pc = s['core'][:, None] - at
        p_in_c = vol & (pc.norm(dim=-1) < rb + c.core_r)
        pop_c = p_in_c & ~s['ai_seenc'] & core_ok
        s['ai_seen'], s['ai_seenc'] = (s['ai_seen'] | p_new, s['ai_seenc'] | p_in_c)
        s['ai_bt'] = (s['ai_bt'] - dt).clamp(min=0)
        fall = s['adir'][:, :, 1]
        p_dir, pc_dir = (unit(pd, fall[:, :, None]), unit(pc, fall))
        tlife = self._kv('turret_life', TURRET_LIFE) if AIMI_CREATION_TIME_SCALES_TURRET else full(TURRET_LIFE)
        t0 = s['flyt'][..., TURRET_SLOT]
        turret = (t0 > 0.0001) & a
        due = turret & (tlife - t0 >= s['ai_tn'] * CANNON_EVERY - 0.0001)
        pick = slot == (CANNON_SLOTS[0] + (s['ai_tn'] % len(CANNON_SLOTS)).long())[..., None]
        blife = self._kv('cannon_life', CANNON_LIFE)[..., None]
        self._put(due[..., None] & pick, s['fly'][:, :, TURRET_SLOT], s['flyd'][:, :, TURRET_SLOT], CANNON_SPEED, blife)
        s['ai_tn'] = s['ai_tn'] + due.float()
        s['flyt'][..., TURRET_SLOT] = torch.where(turret, torch.where(t0 - dt <= 0.0001, 0.0, t0 - dt), t0)
        hit_f, hit_c = (noneT.clone(), none.clone())
        for k in CANNON_SLOTS:
            alive = (s['flyt'][..., k] > 0.0001) & a
            q0, dd = (s['fly'][:, :, k], s['flyd'][:, :, k])
            length = CANNON_SPEED * torch.minimum(s['flyt'][..., k], full(dt)) * alive
            tf = torch.where(alive[..., None], self._box_touch(q0[:, :, None], dd[:, :, None], length[..., None], foe_pos, foe_r, CANNON_HALF_LEN, CANNON_HALF_W), INF)
            tc = torch.where(alive, self._box_touch(q0, dd, length, s['core'][:, None], c.core_r, CANNON_HALF_LEN, CANNON_HALF_W), INF)
            keys = torch.cat([torch.where(core_ok, tc, INF)[..., None], torch.where(can, tf, INF)], -1)
            order = torch.arange(keys.shape[-1], device=dev, dtype=keys.dtype) * 0.001
            keys = keys + (order if AIMI_TIE_ORDER == 'core' else order.flip(-1))
            best, idx = keys.min(-1)
            oh = torch.nn.functional.one_hot(idx, keys.shape[-1]).bool() & (best < INF)[..., None]
            self._dodge((tf < INF) & alive[..., None], self.p['sp_damage'], self.p['sp_push'])
            hit_c, hit_f = (hit_c | oh[..., 0], hit_f | oh[..., 1:])
            ended = oh.any(-1)
            if CANNON_STOPPED_BY_OUTER_WALLS:
                ended = ended | alive & (self._wall_sweep(q0, dd, length, CANNON_HALF_W) < INF)
            moved = q0 + dd * torch.where(ended, 0.0, length)[..., None]
            s['fly'][:, :, k] = torch.where(alive[..., None], moved, q0)
            left = s['flyt'][..., k] - dt
            s['flyt'][..., k] = torch.where(ended | alive & (left <= 0.0001), 0.0, torch.where(alive, left, s['flyt'][..., k]))
        sp_f, sp_c = (hit_f & can, hit_c & core_ok)
        sdir = s['sdir']
        return dict(core=torch.stack([pop_c, sw_c, sp_c], -1), core_dir=torch.stack([pc_dir, aim, sdir], 2), foe=torch.stack([pop_f, sw_f, sp_f], 2), foe_dir=torch.stack([p_dir, aim[:, :, None].expand(-1, -1, T, -1), sdir[:, :, None].expand(-1, -1, T, -1)], 2), foe_mul=torch.stack([oneT, oneT, oneT], 2), foe_light=torch.stack([noneT, noneT, noneT], 2), core_mul=torch.stack([one, one, one], -1), core_light=torch.stack([none, none, none], -1))

    def out_of_solids(self, pos):
        from .arenas import distance
        sol = self.arena.sol[self.s['map']][:, None]
        r = self.p['walk_r']
        for _ in range(2):
            d, nrm = distance(pos[:, :, None], sol)
            near, i = d.min(-1)
            n_ = nrm.gather(2, i[..., None, None].expand(-1, -1, 1, 2)).squeeze(2)
            pos = pos + n_ * (r - near).clamp(min=0)[..., None]
        return pos

    def _arena_wall(self, p, r):
        c = self.c
        x, y = p.abs().unbind(-1)
        return (x > c.half_x - r) | (y > c.half_y - r) | (x + y > c.diag - r * math.sqrt(2))

    def kit_tick(self, free, on, blocked):
        c, s, dt, n, P, T = (self.c, self.s, self.c.dt, self.n, self.P, self.T)
        zero2 = s['pos'].new_zeros(n, P, 3, 2)
        hit_core = torch.zeros(n, P, 3, dtype=torch.bool, device=self.device)
        hit_foe = torch.zeros(n, P, 3, T, dtype=torch.bool, device=self.device)
        foe_dir = s['pos'].new_zeros(n, P, 3, T, 2)
        core_dir = zero2
        can = self._hittable()[:, self.foes]
        foe_pos, foe_r = (s['pos'][:, self.foes], self.p['hit_r'][:, self.foes])
        release = (s['sp'] > 0.0001) & (s['sp'] <= dt + 0.0001) & free
        s['sp_opp'] = s['sp_opp'] & ~release[..., None]
        s['met'] = s['met'] & ~release[..., None]
        d = turned(s['sdir'], self.thorns())
        self._launch(release & self.is_estelle, slice(0, 7), s['pos'][:, :, None] + d * THORN_AHEAD, d, THORN_SPEED, self.k('thorn_life', THORN_LIFE))
        d = turned(s['sdir'], self.block_fan)
        self._launch(release & self.is_dubu, slice(1, 6), s['pos'][:, :, None] + (d - s['sdir'][:, :, None]) * BLOCK_BACK, d, BLOCK_SPEED, self.k('block_life', BLOCK_LIFE))
        warp = (s['act'][..., 2] > 0.0001) & (s['act'][..., 2] <= dt + 0.0001) & free & self.is_estelle
        to = s['pos'] + s['adir'][:, :, 2] * s['far'][..., None]
        to = self._walls(to, self.p['walk_r'], c.walk_x, c.walk_y, c.walk_diag)[0]
        to = self.out_of_solids(to)
        s['pos'] = torch.where(warp[..., None], to, s['pos'])
        gaps = torch.cat([(s['core'][:, None] - s['pos']).norm(dim=-1, keepdim=True), torch.where(can, (foe_pos - s['pos'][:, :, None]).norm(dim=-1), 1000000.0)], -1)
        close, which = gaps.min(-1)
        s['aim_at'] = torch.where(warp, which, s['aim_at'])
        seek = self.k('warp_seek', WARP_SEEK)
        seek = seek[..., 0] if torch.is_tensor(seek) else seek
        self._launch(warp & (close <= seek), slice(7, 8), s['pos'][:, :, None], s['adir'][:, :, 2:3], WARP_SPEED, 1.0)
        dubu, estelle = (self.is_dubu[..., None], self.is_estelle[..., None])
        slot = torch.arange(SLOTS, device=self.device)
        alive = s['flyt'] > 0.0001
        if self.has_kai:
            alive = alive & ~self.is_kai[..., None]
        if self.has_luna:
            alive = alive & ~self.is_luna[..., None]
        if self.has_rasmus:
            alive = alive & ~self.is_rasmus[..., None]
        if self.has_era:
            alive = alive & ~self.is_era[..., None]
        if self.has_asher:
            alive = alive & ~self.is_asher[..., None]
        if self.has_octavia:
            alive = alive & ~self.is_octavia[..., None]
        if self.has_drekar:
            alive = alive & ~self.is_drekar[..., None]
        if self.has_aimi:
            alive = alive & ~self.is_aimi[..., None]
        log, block = (alive & dubu & (slot == 0), alive & dubu & (slot > 0))
        thorn, shot = (alive & estelle & (slot < 7), alive & estelle & (slot == 7))
        age = self.k('log_life', LOG_LIFE) - s['flyt']
        rolls = log & (age >= LOG_WAIT - 0.0001)
        begins = rolls & (s['flyv'] == 0)
        s['flyv'] = torch.where(begins, LOG_SPEED, torch.where(rolls, (s['flyv'] * (1 - self.k('log_brake', LOG_BRAKE) * dt)).clamp(min=10.0), s['flyv']))
        everyone = torch.cat([s['core'][:, None, None].expand(-1, P, 1, -1), foe_pos], 2)
        target = everyone.gather(2, s['aim_at'][..., None, None].expand(-1, -1, 1, 2))
        way = target - s['fly']
        gap = way.norm(dim=-1)
        s['flyd'] = torch.where((shot & (gap > 1))[..., None], way / gap.clamp(min=1.0)[..., None], s['flyd'])
        step = torch.where(shot, torch.minimum(s['flyv'] * dt, gap), s['flyv'] * dt)
        s['fly'] = s['fly'] + s['flyd'] * (step * alive)[..., None]
        r = torch.where(log, LOG_R * self.k('log_size', 1.0), torch.where(block, BLOCK_R, torch.where(thorn, THORN_R, WARP_R)))
        across = torch.stack([-s['flyd'][..., 1], s['flyd'][..., 0]], -1)

        def near(rel):
            half = LOG_HALF * self.k('log_size', 1.0)
            half = half if rel.dim() == 4 or not torch.is_tensor(half) else half[..., None]
            side = (rel * (across if rel.dim() == 4 else across[:, :, :, None])).sum(-1).clamp(-half, half)
            wide = log if rel.dim() == 4 else log[..., None]
            return (rel - (across if rel.dim() == 4 else across[:, :, :, None]) * (side * wide)[..., None]).norm(dim=-1)
        touch_core = alive & (near(s['core'][:, None, None] - s['fly']) < r + c.core_r) & ~(shot & (s['aim_at'] != 0)[..., None])
        ahead = s['core'][:, None, None] - s['fly']
        front, beside = ((ahead * s['flyd']).sum(-1), (ahead * across).sum(-1).abs())
        touch_core = touch_core | block & (front > BLOCK_SEES[0] - c.core_r) & (front < BLOCK_SEES[1] + c.core_r) & (beside < BLOCK_SEES_HALF + c.core_r)
        mine = torch.arange(T, device=self.device) + 1 == s['aim_at'][..., None]
        touch_foe = alive[..., None] & (near(foe_pos[:, :, None] - s['fly'][:, :, :, None]) < r[..., None] + foe_r[:, :, None])
        touch_foe = touch_foe & ~(shot[..., None] & ~mine[:, :, None]) & ~(log & ~rolls)[..., None]
        for group, hurts, kb in ((log, self.damage[..., 1], self.player_kb[..., 1]), (shot, self.damage[..., 2], self.player_kb[..., 2]), (block | thorn, self.p['sp_damage'], self.p['sp_damage'] * ~self.p['sp_light'])):
            self._dodge((touch_foe & group[..., None]).any(2), hurts, kb)
        touch_foe = touch_foe & can[:, :, None]
        yank = log & (age < LOG_YANK - 0.0001)
        against = (s['cv'][:, None, None] * s['flyd']).sum(-1) < 0
        yanked = (touch_core & yank & against & ~blocked[..., None]).any(-1)
        touch_core = touch_core & ~yank
        leaving = block & ((self.k('block_life', BLOCK_LIFE) - s['flyt']) * BLOCK_SPEED < BLOCK_CLEAR - 1)
        touch_core, touch_foe = (touch_core & ~leaving, touch_foe & ~leaving[..., None])
        touch_foe = touch_foe & ~touch_core[..., None]
        touch_foe = touch_foe & (touch_foe.cumsum(-1) == 1)
        most_square = lambda x: x & (torch.where(x, front / ahead.norm(dim=-1).clamp(min=1.0), -2.0).argmax(-1, keepdim=True) == slot)
        b_core = touch_core & block & ~s['met']
        b_first = most_square(b_core) & ~s['sp_core'][..., None]
        later = b_core & ~b_first
        s['met'] = s['met'] | b_core
        b_foe = touch_foe & block[..., None] & ~s['sp_opp'][:, :, None]
        b_foe = b_foe & (b_foe.cumsum(2) == 1)
        touch_core = torch.where(block, b_core, touch_core)
        touch_foe = torch.where(block[..., None], b_foe, touch_foe)
        stops = torch.where(block, b_first | b_foe.any(-1), touch_core | touch_foe.any(-1))
        gone = alive & (stops | self._arena_wall(s['fly'], torch.where(log, LOG_R, torch.where(block, 40.0, 20.0))) & ~shot)
        s['flyt'] = torch.where(alive, (s['flyt'] - dt).clamp(min=0), s['flyt'])
        s['flyt'] = torch.where(later, s['flyt'] * BLOCK_SHORTER, s['flyt'])
        ended = gone | alive & (s['flyt'] <= 0.0001)
        s['flyt'] = torch.where(ended, 0.0, s['flyt'])
        built = (ended & block)[:, :, 1:6]
        s['pilt'] = torch.where(built, self.k('pillar_life', PILLAR_LIFE), (s['pilt'] - dt).clamp(min=0))
        s['pil'] = torch.where(built[..., None], s['fly'][:, :, 1:6], s['pil'])
        own = torch.arange(P, device=self.device).repeat_interleave(PILLARS) == torch.arange(P, device=self.device)[:, None]
        new, at = (built.flatten(1)[:, None] & ~own, s['pil'].flatten(1, 2)[:, None])
        d, i = torch.where(new, (s['pos'][:, :, None] - at).norm(dim=-1), 1000000.0).min(-1)
        shove = s['flyd'][:, :, 1:6].flatten(1, 2).gather(1, i[..., None].expand(-1, -1, 2)) * (self.p['walk_r'] + PILLAR_SHOVE)[..., None]
        s['pos'] = torch.where((d < PILLAR_R + self.p['walk_r'])[..., None], self._walls(s['pos'] + shove, self.p['walk_r'], c.walk_x, c.walk_y, c.walk_diag)[0], s['pos'])
        special = block | thorn
        for i, group in ((0, log), (1, shot), (2, special)):
            tc = touch_core & group
            if i == 2:
                tc = tc & ~(s['sp_core'][..., None] & estelle)
            rel = s['core'][:, None, None] - s['fly']
            aim = (rel * s['flyd']).sum(-1) / rel.norm(dim=-1).clamp(min=1.0)
            first = tc & (torch.where(tc, aim, -2.0).argmax(-1, keepdim=True) == slot)
            hit_core[..., i] = tc.any(-1) & ~blocked
            core_dir = core_dir.clone()
            core_dir[:, :, i] = (s['flyd'] * first[..., None]).sum(2)
            tf = touch_foe & group[..., None]
            if i == 2:
                tf = tf & ~s['sp_opp'][:, :, None]
                s['sp_opp'] = s['sp_opp'] | tf.any(2)
            first = tf & (tf.cumsum(2) == 1)
            hit_foe[:, :, i] = tf.any(2)
            foe_dir[:, :, i] = (s['flyd'][:, :, :, None] * first[..., None]).sum(2)
        leap = on[..., 2] & self.is_dubu
        bump = ((s['core'][:, None] - s['pos']).norm(dim=-1) < SLAM_TOUCH + c.core_r) | ((foe_pos - s['pos'][:, :, None]).norm(dim=-1) < SLAM_TOUCH + foe_r).logical_and(can).any(-1)
        slam = leap & (bump | (s['act'][..., 2] <= dt + 0.0001))
        s['act'] = torch.cat([s['act'][..., :2], torch.where(slam, 0.0, s['act'][..., 2])[..., None]], -1)
        s['lock'] = torch.where(slam, SLAM_LOCK + dt, s['lock'])
        slam_core = slam & ~blocked & ((s['core'][:, None] - s['pos']).norm(dim=-1) < SLAM_CORE_R + c.core_r)
        to_foe = foe_pos - s['pos'][:, :, None]
        dist = to_foe.norm(dim=-1)
        slam_foe = slam[..., None] & (dist < SLAM_R + foe_r)
        self._dodge(slam_foe, self.damage[..., 2], self.player_kb[..., 2])
        slam_foe = slam_foe & can
        if self.has_kai:
            k = self.kai_tick(free, blocked)
            hit_core, hit_foe = (hit_core | k['core'], hit_foe | k['foe'])
            core_dir = torch.where(k['core'][..., None], k['core_dir'], core_dir)
            foe_dir = torch.where(k['foe'][..., None], k['foe_dir'], foe_dir)
        out = dict(core=hit_core, core_dir=core_dir, foe=hit_foe, foe_dir=foe_dir, yank=yanked, slam_core=slam_core, slam_foe=slam_foe, slam_dir=to_foe / dist.clamp(min=1.0)[..., None])
        tiered = ([self.x_tick(free, on, blocked)] if self.has_x else []) + ([self.luna_tick(free, on, blocked)] if self.has_luna else []) + ([self.rasmus_tick(free, on, blocked)] if self.has_rasmus else []) + ([self.era_tick(free, on, blocked)] if self.has_era else []) + ([self.asher_tick(free, on, blocked)] if self.has_asher else []) + ([self.octavia_tick(free, on, blocked)] if self.has_octavia else []) + ([self.drekar_tick(free, on, blocked)] if self.has_drekar else []) + ([self.aimi_tick(free, on, blocked)] if self.has_aimi else [])
        if tiered:
            out.update(foe_mul=torch.ones_like(hit_foe, dtype=torch.float), foe_light=torch.zeros_like(hit_foe), core_mul=torch.ones_like(hit_core, dtype=torch.float), core_light=torch.zeros_like(hit_core))
            for k in tiered:
                for key in ('core', 'foe'):
                    got = k[key]
                    out[key] = out[key] | got
                    out[key + '_dir'] = torch.where(got[..., None], k[key + '_dir'], out[key + '_dir'])
                    out[key + '_mul'] = torch.where(got, k[key + '_mul'], out[key + '_mul'])
                    out[key + '_light'] = torch.where(got, k[key + '_light'], out[key + '_light'])
            if self.has_era:
                out['foe_rep'] = self.era_rep
            if self.has_asher:
                out['foe_rep'] = self.asher_rep if not self.has_era else out['foe_rep'] * self.asher_rep
        return out

    def pillars_stop_players(self, pos, knocked, dashing):
        c, s, reach = (self.c, self.s, PILLAR_R + self.p['walk_r'])
        pil, up = (s['pil'].flatten(1, 2)[:, None], s['pilt'].flatten(1)[:, None] > 0)
        own = torch.arange(self.P, device=self.device).repeat_interleave(PILLARS) == torch.arange(self.P, device=self.device)[:, None]
        for _ in range(2):
            rel = pos[:, :, None] - pil
            d = rel.norm(dim=-1)
            on_me = own & (d < (reach - 35)[..., None])
            d, i = torch.where(up & ~on_me, d, 1000000.0).min(-1)
            over = (d < reach) & ~dashing
            normal = rel.gather(2, i[..., None, None].expand(-1, -1, 1, 2)).squeeze(2) / d.clamp(min=1.0)[..., None]
            pos = torch.where(over[..., None], pos + normal * (reach - d)[..., None], pos)
            into = (s['kv'] * normal).sum(-1)
            bounce = over & knocked & (into < 0)
            s['kv'] = torch.where(bounce[..., None], (s['kv'] - 2 * into[..., None] * normal) * PILLAR_BOUNCE, s['kv'])
        return self._walls(pos, self.p['walk_r'], c.walk_x, c.walk_y, c.walk_diag)[0]

    def pillars_stop_core(self, moved, knocked):
        c, s, dt = (self.c, self.s, self.c.dt)
        cv0, walled0 = (s['cv'].clone(), self.count['walled'].clone())
        pil, up, flat = (s['pil'].flatten(1, 2), s['pilt'].flatten(1) > 0, lambda k: s[k].flatten(1))
        reach = PILLAR_CORE_R + c.core_r
        owner = torch.arange(self.P, device=self.device).repeat_interleave(PILLARS)
        was_in, inside_t, entry = (flat('pin_t') > 0, flat('pin_t'), s['pin_at'].flatten(1, 2))
        away = lambda: s['core'][:, None] - pil
        life = self.k('pillar_life', PILLAR_LIFE)
        life = life.expand(-1, -1, PILLARS).flatten(1) if torch.is_tensor(life) else life
        landed = up & (flat('pilt') >= life - 0.0001) & (away().norm(dim=-1) < reach)
        hit_in = knocked & was_in.any(1) & ~self.locked_core()
        k = torch.where(was_in, away().norm(dim=-1), 1000000.0).argmin(1)
        out = away().gather(1, k[:, None, None].expand(-1, 1, 2)).squeeze(1)
        out = out / out.norm(dim=-1, keepdim=True).clamp(min=1.0)
        side = torch.stack([-out[:, 1], out[:, 0]], -1)
        s['cv'] = torch.where(hit_in[:, None], s['cv'] - 2 * (s['cv'] * side).sum(-1, keepdim=True) * side, s['cv'])
        moved = torch.where(hit_in[:, None], s['core'] + s['cv'] * dt, moved)
        s['pin_since'] = torch.where(knocked, 0.0, s['pin_since'] + dt)
        for _ in range(3):
            rel = moved[:, None] - pil
            d, i = torch.where(up & ~was_in & ~landed, rel.norm(dim=-1), 1000000.0).min(-1)
            touch = d < reach
            normal = rel.gather(1, i[:, None, None].expand(-1, 1, 2)).squeeze(1) / d.clamp(min=1.0)[:, None]
            into = touch & ((s['cv'] * normal).sum(-1) < 0)
            self.count['walled'] = self.count['walled'] + torch.nn.functional.one_hot(owner[i], self.P) * into[:, None]
            s['cv'] = torch.where(into[:, None], self._bounce(s['cv'], normal), s['cv'])
            moved = torch.where(touch[:, None], moved + normal * (reach - d).clamp(min=0)[:, None], moved)
        inside = up & (was_in | landed) & ((moved[:, None] - pil).norm(dim=-1) < reach)
        entry = torch.where((inside & ~was_in)[..., None], s['core'][:, None], entry)
        inside_t = torch.where(inside, inside_t + dt, 0.0)
        stuck = (inside_t >= PILLAR_HOLD - 0.0001) & (s['pin_since'] >= PILLAR_HOLD - 0.0001)[:, None] & ~self.locked_core()[:, None]
        throw = stuck.any(1)
        k = torch.where(stuck, inside_t, -1.0).argmax(1)
        at = lambda x: x.gather(1, k[:, None, None].expand(-1, 1, 2)).squeeze(1)
        way = at(entry) - at(pil)
        way = torch.where(way.norm(dim=-1, keepdim=True) > 1, way, -self.side[owner[k]] * torch.tensor([-1.0, 0.0], device=self.device))
        speed = s['cv'].norm(dim=-1)
        speed = (torch.where(speed < 1, PILLAR_MIN, speed) * PILLAR_THROW).clamp(max=c.core_cap)
        s['cv'] = torch.where(throw[:, None], way / way.norm(dim=-1, keepdim=True).clamp(min=0.001) * speed[:, None], s['cv'])
        self.count['walled'] = self.count['walled'] + torch.nn.functional.one_hot(owner[k], self.P) * throw[:, None]
        s['pin_since'] = torch.where(throw, 0.0, s['pin_since'])
        s['pin_t'], s['pin_at'] = (inside_t.view(-1, self.P, PILLARS), entry.view(-1, self.P, PILLARS, 2))
        self.wall_purpose(cv0, s['cv'], self.count['walled'] - walled0)
        return moved

    def wall_purpose(self, cv0, cv1, rise):
        hit = rise > 0
        if not hit.any():
            return
        g = self.side[:, 0][None]
        a0, a1 = (cv0[:, :1] * g, cv1[:, :1] * g)
        home0, home1 = (a0 <= -WALL_FAST, a1 <= -WALL_FAST)
        save = hit & home0 & ~home1
        block = hit & (a0 >= WALL_FAST) & (a1 < WALL_FAST)
        turn = hit & ~home0 & home1
        helped = hit & (a0 < WALL_FAST) & (a1 >= WALL_FAST)
        s = self.s
        known, theirs = (s['c_by'] > 0, self.tm[(s['c_by'] - 1).clamp(min=0)][:, None] != self.tm[None])
        foe, mate = (known[:, None] & theirs, known[:, None] & ~theirs)
        save, helped = (save & foe & ~s['w_save'][:, None], helped & foe & ~s['w_save'][:, None])
        stop, block, turn = (hit & foe & ~s['w_stop'][:, None], block & mate & ~s['w_block'][:, None], turn & ~s['w_turn'][:, None])
        s['w_save'], s['w_stop'] = (s['w_save'] | (save | helped).any(1), s['w_stop'] | stop.any(1))
        s['w_block'], s['w_turn'] = (s['w_block'] | block.any(1), s['w_turn'] | turn.any(1))
        for k, v in (('wall_save', save), ('wall_block', block), ('wall_turn', turn), ('wall_help', helped), ('wall_stop', stop)):
            self.count[k] = self.count.get(k, 0.0) + v.float()

    def locked_core(self):
        return (self.s['control'] > 0).any(1) | (self.s['frozen'] > 0)
ID_DUBU, ID_ESTELLE, ID_JULIETTE, ID_KAI, ID_X, ID_LUNA, ID_RASMUS, ID_ERA, ID_ASHER, ID_OCTAVIA, ID_DREKAR, ID_AIMI = (IDS['Dubu'], IDS['Estelle'], IDS['Juliette'], IDS['Kai'], IDS['X'], IDS['Luna'], IDS['Rasmus'], IDS['Era'], IDS['Asher'], IDS['Octavia'], IDS['Drekar'], IDS['Aimi'])
