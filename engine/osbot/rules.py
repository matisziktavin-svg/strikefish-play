import torch
from .build import POOL, G
OIA_SPEED, OIA_LOSS, OIA_MAX = (0.01, 0.01, 90)
DEADEYE, DEADEYE_RANGE = (0.325, 525.0)
ORB_ORBS = 5
ORB_SHARE = 0.5
R = {name: POOL.index(name) for name in ('Glass Cannon', 'Berserker', 'Omega Infused Accelerator', "Knife's Edge", 'Prize Fighter', 'Stacks On Stacks', 'Fight or Flight', 'Reptile Remedy', 'Egoist', 'Fire Up!', 'Stinger', 'Tempo Swing', 'Recovery Drone', 'Orb Ponderer', 'Demolitionist', 'Hotshot', 'Heavy Impact', 'Deadeye', 'Team Player', 'Adrenaline Rush', 'Catalyst', 'Inner Focus', 'Orb Dancer', 'Orb Replicator', 'One-Two Punch', 'Perfect Form', 'Rampage', 'Stagger Swagger', 'Unstoppable', 'Twin Drive', 'Primetime', 'Extra Special', 'Quick Strike', 'Orb Enjoyer', 'Steam Train', 'Tactician', 'Heavy Handed', 'Quick Reflexes')}
KEYS = ('gc_t', 'oia_t', 'pf', 'pf_live', 'sos', 'fof_t', 'rr_t', 'ego_t', 'ego_full', 'team_haste_t', 'burn_t', 'burn_rate', 'drone_used', 'orbs_n', 'touch_t', 'tp_t', 'drain_t', 'drain_rate', 'sip_t', 'sip_rate', 'soles_t', 'side_x', 'boots', 'boots_t', 'kicks_t', 'home_x', 'home_y', 'adr_t', 'ifocus', 'dance_t', 'rdance_t', 'rdance_v', 'hit1_t', 'ramp', 'shield', 'shield_ln', 'calm_t', 'chg1', 'chg2', 'chgt1', 'chgt2', 'cs_t', 'cs_burst_t', 'cs_burst_v', 'st_n', 'st_fail', 'recall_t', 'recall_x', 'recall_y', 'ss_ammo', 'ss_t', 'ms_t', 'ms_x', 'ms_y', 'ms_dx', 'ms_dy', 'ms_land', 'ms_own')

class Rules:

    def rules_state(self):
        z = lambda: torch.zeros(self.n, self.P, device=self.device)
        self.s.update({k: z() for k in KEYS})
        zs = lambda *k: torch.zeros(self.n, self.P, *k, device=self.device)
        self.s['hot_done'], self.s['hi_done'] = (zs(3).bool(), zs(3).bool())
        self.s['hi_seen'] = zs(3, self.T + 1).bool()
        self.s['hi_help'] = zs(3)
        self.s['fdir'], self.s['st_dir'] = (zs(2), zs(2))
        self.s['otp_t'] = zs(self.T + 1)
        self.dyn = dict(power=z(), haste=z(), cdr=z(), stagger_share=z(), eject_range=z(), eject_cd=z(), amp=torch.zeros(self.n, self.P, 4, device=self.device), amp_core=torch.zeros(self.n, self.P, 4, device=self.device))
        if self.c.oia_files:
            self.s['oia_unit'], self.dyn['stagger_flat'] = (z(), z())

    def has(self, name):
        return self.held[..., R[name]]

    def rules_round_start(self, mask):
        s, m = (self.s, mask[:, None])
        for k in ('oia_t', 'fof_t', 'rr_t', 'ego_t', 'team_haste_t'):
            s[k] = torch.where(m, 0.0, s[k])
        if 'oia_unit' in s:
            s['oia_unit'] = torch.where(m, 0.0, s['oia_unit'])
            self.dyn['stagger_flat'] = torch.where(m, 0.0, self.dyn['stagger_flat'])
        s['energy'] = torch.where(m & self.has('Fire Up!'), (s['energy'] + 5).clamp(max=self.c.energy_max), s['energy'])
        s['home_x'] = torch.where(m, s['pos'][..., 0], s['home_x'])
        s['home_y'] = torch.where(m, s['pos'][..., 1], s['home_y'])
        s['pf'] = torch.where(m & (s['pf_live'] == 0), 1.0, s['pf'])
        s['pf_live'] = torch.where(m, 1.0, s['pf_live'])
        s['sp_cd'] = torch.where(m & self.has('Extra Special'), 0.0, s['sp_cd'])
        s['shield'] = torch.where(m & self.has('Unstoppable'), 1.0, s['shield'])
        s['chg1'] = torch.where(m & self.has('Primetime'), 1.0, s['chg1'])
        s['chg2'] = torch.where(m & self.has('Twin Drive'), 1.0, s['chg2'])
        s['ss_ammo'] = torch.where(m & self.gear_is('Strike Shot'), 1.0, s['ss_ammo'])
        s['ss_t'] = torch.where(m, 0.0, s['ss_t'])
        s['recall_t'] = torch.where(m, 0.0, s['recall_t'])
        s['ms_t'] = torch.where(m, 0.0, s['ms_t'])

    def rules_set_start(self, rows):
        self.s['pf'][rows] = 1.0
        self.s['pf_live'][rows] = 1.0
        self.s['sos'][rows] = 0.0
        self.s['drone_used'][rows] = 0.0
        self.s['ifocus'][rows] = 0.0
        self.s['ramp'][rows] = 0.0

    def gear_is(self, name):
        return self.gear == G[name]

    def on_hurt(self, hit, light, damage=None):
        s = self.s
        by = self._victims(hit)
        foes = self.foes.expand(self.n, -1, -1)
        att = lambda x: x.gather(1, foes.flatten(1)).view_as(by)
        sting = (by & att(self.has('Stinger'))).any(-1)
        share = 0.03 if light else 0.09
        s['burn_t'] = torch.where(sting, 4.0, s['burn_t'])
        s['burn_rate'] = torch.where(sting, self.p['stagger'] * share / 4.0, s['burn_rate'])
        tempo = self.has('Tempo Swing')
        heal = self.p['stagger'] * (0.0333 if light else 0.1)
        n_hits = hit.float().sum(-1) * tempo
        s['stagger'] = torch.minimum(s['stagger'] + n_hits * heal, self.p['stagger'])
        back = (by.float() * att(heal * tempo)).sum(-1) * 0.5
        s['stagger'] = (s['stagger'] - back).clamp(min=0)
        s['staggered'] = s['staggered'] | (back > 0) & (s['stagger'] <= 0)
        wand = self.gear_is('Siphoning Wand')
        sip = (by & att(wand)).any(-1)
        drain = self.p['stagger'] * (0.02 if light else 0.06) / 2.5
        s['drain_t'] = torch.where(sip, 2.5, s['drain_t'])
        s['drain_rate'] = torch.where(sip, drain, s['drain_rate'])
        heal_rate = 1.25 * (hit.float() * drain[:, self.foes].expand(self.n, -1, -1)).sum(-1) * wand
        s['sip_t'] = torch.where(heal_rate > 0, 2.5, s['sip_t'])
        s['sip_rate'] = torch.where(heal_rate > 0, heal_rate, s['sip_rate'])
        if damage is not None:
            vamp = self.gear_is('Vicious Vambrace')
            dealt = (hit.float() * (damage if damage.dim() == 3 else damage[..., None])).sum(-1) * vamp
            s['stagger'] = torch.minimum(s['stagger'] + 0.45 * dealt, self.p['stagger'])

    def punch_amp(self, hit):
        s = self.s
        mine = self.has('One-Two Punch')[..., None]
        marked = s['otp_t'][..., 1:] > 0
        s['otp_t'][..., 1:] = torch.where(hit & mine & ~marked, 2.0, s['otp_t'][..., 1:])
        return 1 + 0.26 * (hit & mine & marked)

    def deadeye(self, slot):
        one = torch.ones(self.n, self.P, self.T, device=self.device)
        if not self.builds or slot not in (1, 3) or (not self.kits):
            return one
        who = self.is_dubu | self.is_estelle | self.is_kai | self.is_luna if slot == 1 else self.is_estelle | self.is_kai | self.is_luna
        from .kits import OCTAVIA_DEADEYE
        if OCTAVIA_DEADEYE and self.has_octavia:
            who = who | self.is_octavia
        if self.has_aimi:
            from .kits import AIMI_DEADEYE
            if AIMI_DEADEYE:
                who = who | self.is_aimi
        if slot == 3 and self.has_drekar:
            from .kits import DREKAR_DEADEYE
            if DREKAR_DEADEYE:
                who = who | self.is_drekar
        on = self.has('Deadeye') & who
        if not on.any():
            return one
        return one + DEADEYE * (self._far_from(self.s['pos'][:, self.foes], slot) & on[..., None])

    def _far_from(self, at, slot):
        s = self.s
        extra = at.dim() - 3
        me = s['pos'].view(self.n, self.P, *[1] * extra, 2)
        org = s['org'][:, :, slot].view(self.n, self.P, *[1] * extra, 2)
        return ((at - me).norm(dim=-1) > DEADEYE_RANGE) | ((at - org).norm(dim=-1) > DEADEYE_RANGE)

    def unstoppable(self, hit_v):
        s = self.s
        up = self.has('Unstoppable') & hit_v
        s['calm_t'] = torch.where(up, 0.0, s['calm_t'])
        fresh = up & (s['shield'] > 0)
        s['shield_ln'] = torch.where(fresh, 0.01, s['shield_ln'])
        s['shield'] = torch.where(fresh, 0.0, s['shield'])
        return up & (fresh | (s['shield_ln'] > 0))

    @staticmethod
    def team_player_aim(to, aim):
        dist = to.norm(dim=-1).clamp(min=1.0)
        along = (to * aim).sum(-1)
        cosine = along / dist
        across = (to[..., 0] * aim[..., 1] - to[..., 1] * aim[..., 0]).abs()
        return (cosine >= 0.96126) | (along > 0) & (across <= 300.0)

    def team_player_push(self):
        s = self.s
        aim = s['adir'][:, :, 0]
        to = s['pos'][:, self.view[:, 1:self.T]] - s['pos'][:, :, None]
        at_mate = (self.team_player_aim(to, aim[:, :, None]) & (s['dead'][:, self.view[:, 1:self.T]] <= 0)).any(-1)
        out = torch.zeros(self.n, self.P, 4, device=self.device)
        unit = getattr(self, 'strike_core_unit', None)
        if unit is not None:
            out[..., 0] = 0.2 * unit * (at_mate & self.has('Team Player'))
        return out

    def own_half(self):
        return self.s['pos'][..., 0] * self.side[:, 0] < 0

    def recall_open(self):
        s = self.s
        open_ = s['recall_t'] > 0
        if self.c.eject_after_dash and self.has_luna:
            open_ = open_ & ~(self.is_luna & (s['act'][..., 2] > 0.0001))
        return open_

    def eject_before_cast(self, ability):
        s = self.s
        back = (ability == 3) & self.recall_open()
        if back.any():
            home = torch.stack([s['recall_x'], s['recall_y']], -1)
            s['pos'] = torch.where(back[..., None], home, s['pos'])
            s['kv'] = torch.where(back[..., None], 0.0, s['kv'])
            s['kt'] = torch.where(back, 0.0, s['kt'])
            s['recall_t'] = torch.where(back, 0.0, s['recall_t'])
            self.count['recalls'] = self.count.get('recalls', 0.0) + back.float()
        return torch.where(back, 0, ability)

    def eject_after_cast(self, ability):
        s = self.s
        opened = (ability == 3) & self.gear_is('Eject Button') & self.own_half()
        s['recall_t'] = torch.where(opened, 3.25, s['recall_t'])
        s['recall_x'] = torch.where(opened, s['pos'][..., 0], s['recall_x'])
        s['recall_y'] = torch.where(opened, s['pos'][..., 1], s['recall_y'])

    def strike_missile(self, ability, aim, step_s):
        s, c = (self.s, self.c)
        gear = self.gear_is('Strike Shot')
        s['ss_t'] = torch.where(gear & (s['ss_ammo'] == 0), (s['ss_t'] - step_s).clamp(min=0), s['ss_t'])
        s['ss_ammo'] = torch.where(gear & (s['ss_ammo'] == 0) & (s['ss_t'] <= 0), 1.0, s['ss_ammo'])
        fire = (ability == 1) & gear & (s['ss_ammo'] > 0) & self.own_half() & (s['dead'] <= 0)
        s['ms_land'], s['ms_own'] = (torch.where(fire, 0.0, s['ms_land']), torch.where(fire, 0.0, s['ms_own']))
        s['ms_own'] = torch.maximum(s['ms_own'], (self.count['strike_hit'] > 0).float())
        if fire.any():
            start = s['pos'] + aim * self.p['hit_r'][..., None]
            s['ms_x'] = torch.where(fire, start[..., 0], s['ms_x'])
            s['ms_y'] = torch.where(fire, start[..., 1], s['ms_y'])
            s['ms_dx'] = torch.where(fire, aim[..., 0], s['ms_dx'])
            s['ms_dy'] = torch.where(fire, aim[..., 1], s['ms_dy'])
            s['ms_t'] = torch.where(fire, 0.315 * 1.35, s['ms_t'])
            s['ss_ammo'] = torch.where(fire, 0.0, s['ss_ammo'])
            s['ss_t'] = torch.where(fire, 9.0, s['ss_t'])
            self.count['missiles'] = self.count.get('missiles', 0.0) + fire.float()
        live = s['ms_t'] > 0
        if not live.any():
            return self._missile_paid()
        p0 = torch.stack([s['ms_x'], s['ms_y']], -1)
        d = torch.stack([s['ms_dx'], s['ms_dy']], -1)
        span = (2000.0 * torch.minimum(s['ms_t'], torch.full_like(s['ms_t'], step_s)))[..., None]

        def along(q, r):
            rel = q - p0
            t = (rel * d).sum(-1).clamp(min=0)
            t = torch.minimum(t, span.squeeze(-1))
            close = (rel - d * t[..., None]).norm(dim=-1)
            return ((close <= r) & live, t)
        foes = s['pos'][:, self.foes]
        rel = foes - p0[:, :, None]
        t_f = (rel * d[:, :, None]).sum(-1).clamp(min=0).clamp(max=span)
        close_f = (rel - d[:, :, None] * t_f[..., None]).norm(dim=-1)
        foe_up = (s['dead'] <= 0)[:, self.foes]
        hit_f = (close_f <= 70 + self.p['hit_r'][:, self.foes]) & foe_up & live[..., None]
        hit_c, t_c = along(s['core'][:, None], 70 + c.core_r)
        t_f = torch.where(hit_f, t_f, 1000000000.0)
        first_f = t_f.amin(-1)
        core_first = hit_c & (t_c <= first_f)
        foe_first = hit_f & (t_f <= torch.where(hit_c, t_c, 1000000000.0)[..., None]) & (t_f <= first_f[..., None])
        foe_first = foe_first & (foe_first.cumsum(-1) == 1)
        power = self.p['power']
        if foe_first.any():
            self._hurt(foe_first, power, d[:, :, None] * power[..., None, None] * foe_first[..., None], c.regen_wait, False)
        blocked = ((s['control'] > 0).any(1) | (s['frozen'] > 0))[:, None]
        core_first = core_first & ~blocked
        core_first = core_first & (core_first.cumsum(1) == 1)
        self.count['missile_core'] = core_first.float()
        if core_first.any():
            kb = (2.5 * power).clamp(max=c.core_cap)
            speed = s['cv'].norm(dim=-1)[:, None]
            cosine = (d * s['cv'][:, None]).sum(-1) / speed.clamp(min=1.0)
            strength = torch.where((cosine >= c.redirect_cos) & (speed >= 5), torch.maximum(kb, speed) + c.redirect_bonus * torch.minimum(kb, speed), kb)
            push = (d * (strength * core_first)[..., None]).sum(1)
            s['cv'] = torch.where(core_first.any(1)[:, None], push.clamp(-c.core_cap, c.core_cap), s['cv'])
            s['idle'] = torch.where(core_first.any(1), 0.0, s['idle'])
        self.core_moved(core_first)
        done = foe_first.any(-1) | core_first
        s['ms_land'] = torch.maximum(s['ms_land'], done.float())
        moved = p0 + d * span
        s['ms_x'], s['ms_y'] = (moved[..., 0], moved[..., 1])
        s['ms_t'] = torch.where(done, 0.0, (s['ms_t'] - step_s).clamp(min=0))
        return self._missile_paid()

    def _missile_paid(self):
        s = self.s
        over = (s['ms_land'] > 0) & (s['act'][..., 0] <= 0.0001)
        s['ms_land'] = torch.where(over, 0.0, s['ms_land'])
        return (over & (s['ms_own'] <= 0)).float()

    def drone_save(self, ko, pos):
        s = self.s
        saved = ko & self.has('Recovery Drone') & (s['drone_used'] == 0)
        if saved.any():
            s['drone_used'] = torch.where(saved, 1.0, s['drone_used'])
            s['kt'] = torch.where(saved, 0.0, s['kt'])
            s['kv'] = torch.where(saved[..., None], 0.0, s['kv'])
            home = torch.stack([s['home_x'], s['home_y']], -1)
            pos = torch.where(saved[..., None], home, pos)
        return (ko & ~saved, pos)

    def cut_cooldowns(self, who, seconds):
        s = self.s
        s['cd'] = torch.cat([s['cd'][..., :1], torch.where(who[..., None], (s['cd'][..., 1:] - seconds).clamp(min=0), s['cd'][..., 1:])], -1)
        s['sp_cd'] = torch.where(who, (s['sp_cd'] - seconds).clamp(min=0), s['sp_cd'])

    def hit_counts(self, info):
        z = torch.zeros(self.n, self.P, device=self.device)
        thorn = info.get('foe_thorn', z)
        normal = info['foe_hit'] - thorn + info.get('core_n', info['touches'])
        return (normal, info.get('foe_light', z) + info.get('core_l', z))

    def rules_step(self, before, info, step_s):
        s, c, d = (self.s, self.c, self.dyn)
        alive = s['dead'] <= 0
        hit_taken = (s['stagger'] < before['stagger'] - 0.001) | (s['kt'] > before['kt'] + 0.001)
        hits = info['foe_hit'] + info['touches']
        dealt = hits > 0
        ko = info['kos'] > 0
        takedowns = info['ko_by']
        s['gc_t'] = torch.where(hit_taken | ~alive, 0.0, s['gc_t'] + step_s)
        gc = (s['gc_t'] / 2.5).floor().clamp(max=6) * self.has('Glass Cannon')
        s['oia_t'] = torch.where(~alive | ko, 0.0, s['oia_t'] + step_s)
        oia = s['oia_t'].floor().clamp(max=OIA_MAX) * self.has('Omega Infused Accelerator')
        pf = (s['pf'] + takedowns - ko.float()).clamp(0, 3)
        s['pf'] = torch.where(self.has('Prize Fighter'), pf, s['pf'])
        help_slot = info.get('help_slot', None)
        help_slot = torch.zeros(self.n, self.P, 4, device=self.device) if help_slot is None or not torch.is_tensor(help_slot) else help_slot
        helps = help_slot.sum(-1)
        normal, light = self.hit_counts(info)
        sos = torch.where(ko, 0.0, (s['sos'] + 6 * normal + 2 * (light + helps)).clamp(max=150))
        s['sos'] = torch.where(self.has('Stacks On Stacks'), sos, s['sos'])
        s['fof_t'] = torch.where((dealt | hit_taken | (helps > 0)) & self.has('Fight or Flight'), 1.5, (s['fof_t'] - step_s).clamp(min=0))
        newly = s['staggered'] & ~before['staggered']
        foe_newly = (newly.float()[:, self.foes].sum(-1) > 0) & dealt
        refresh = self.has('Fight or Flight') & (newly | foe_newly)
        s['cd'] = torch.cat([s['cd'][..., :2], torch.where(refresh, 0.0, s['cd'][..., 2])[..., None]], -1)
        s['rr_t'] = torch.where((info['strike_hit'] > 0) & self.has('Reptile Remedy'), 4.0, (s['rr_t'] - step_s).clamp(min=0))
        heal = (self.p['stagger'] - s['stagger']).clamp(min=0) * 0.05 * step_s * (s['rr_t'] > 0)
        s['stagger'] = s['stagger'] + heal
        refund = 16.0 * (info['burst_cast'] > 0) + 8.0 * (info.get('evade_cast', 0.0) > 0)
        s['energy'] = torch.where(self.has('Egoist'), (s['energy'] + refund).clamp(max=c.energy_max), s['energy'])
        full = s['energy'] >= c.energy_max - 0.001
        s['ego_t'] = torch.where(full & (s['ego_full'] == 0) & self.has('Egoist'), 6.0, (s['ego_t'] - step_s).clamp(min=0))
        s['ego_t'] = torch.where(full, s['ego_t'], 0.0)
        s['ego_full'] = full.float()
        ego = torch.where(s['ego_t'] > 0, 0.6, torch.where(full, 0.08, 0.0)) * self.has('Egoist')
        burst = (info['burst_cast'] > 0) & self.has('Fire Up!')
        team_burst = burst.view(self.n, 2, self.T).any(-1)[:, self.tm]
        s['team_haste_t'] = torch.where(team_burst, 5.0, (s['team_haste_t'] - step_s).clamp(min=0))
        mates_burst = burst.float().view(self.n, 2, self.T).sum(-1, keepdim=True).expand(-1, -1, self.T).reshape(self.n, self.P) - burst.float()
        s['energy'] = torch.where(s['dead'] <= 0, (s['energy'] + 18.75 * mates_burst).clamp(max=c.energy_max), s['energy'])
        burning = s['burn_t'] > 0
        s['stagger'] = torch.where(burning & alive, (s['stagger'] - s['burn_rate'] * step_s).clamp(min=0), s['stagger'])
        s['staggered'] = s['staggered'] | burning & (s['stagger'] <= 0)
        s['burn_t'] = (s['burn_t'] - step_s).clamp(min=0)
        got = info['orbs'] > 0
        s['orbs_n'] = torch.where(ko, 0.0, s['orbs_n'] + info['orbs'])
        cut = torch.where(s['orbs_n'] >= ORB_ORBS, 0.7, 0.825)
        ponder = got & self.has('Orb Ponderer')
        s['cd'] = torch.cat([s['cd'][..., :1], torch.where(ponder[..., None], s['cd'][..., 1:] * cut[..., None], s['cd'][..., 1:])], -1)
        s['sp_cd'] = torch.where(ponder, s['sp_cd'] * cut, s['sp_cd'])
        s['touch_t'] = torch.where(info['touches'] > 0, 0.0, s['touch_t'] + step_s)
        fell = (before['standing'] - (s['barrier'] & (s['fall'] <= 0)).float()).clamp(min=0)
        attackers = fell.flip(1)[:, self.tm] > 0
        demo = attackers & (s['touch_t'] < 3) & self.has('Demolitionist')
        self.cut_cooldowns(demo, 3.0)
        core_slot = info.get('core_slot', torch.zeros(self.n, self.P, 4, device=self.device))
        foe_slot = info.get('foe_slot', torch.zeros(self.n, self.P, 4, device=self.device))
        full_cd = torch.cat([self.p['cooldown'][..., 1:], self.p['sp_cooldown'][..., None]], -1)
        foe_by = info.get('foe_by', torch.zeros(self.n, self.P, 4, self.T, device=self.device))
        hot = (core_slot[..., 1:] > 0) & ~s['hot_done']
        s['hot_done'] = s['hot_done'] | hot
        s['hi_seen'] = s['hi_seen'] | torch.cat([(core_slot[..., 1:] > 0)[..., None], foe_by[..., 1:, :] > 0], -1)
        s['hi_help'] = s['hi_help'] + help_slot[..., 1:]
        heavy = (s['hi_seen'].sum(-1) + s['hi_help'] >= 2) & ~s['hi_done']
        s['hi_done'] = s['hi_done'] | heavy
        back = torch.where(hot, (0.325 * full_cd).clamp(max=3.25), 0.0) * self.has('Hotshot')[..., None]
        back = back + torch.where(heavy, (0.3 * full_cd).clamp(max=3.0), 0.0) * self.has('Heavy Impact')[..., None]
        s['cd'] = torch.cat([s['cd'][..., :1], (s['cd'][..., 1:] - back[..., :2]).clamp(min=0)], -1)
        s['sp_cd'] = (s['sp_cd'] - back[..., 2]).clamp(min=0)
        core_heal = (0.1 * info.get('core_n', info['touches']) + 0.0333 * info.get('core_l', torch.zeros_like(alive.float()))) * self.p['stagger']
        s['stagger'] = torch.where(self.has('Tempo Swing') & alive, torch.minimum(s['stagger'] + core_heal, self.p['stagger']), s['stagger'])
        far = torch.zeros(self.n, self.P, 4, device=self.device)
        if self.kits:
            core = s['core'][:, None].expand(-1, self.P, -1)
            far[..., 1] = (self._far_from(core, 1) & (self.is_dubu | self.is_estelle | self.is_kai | self.is_luna)).float()
            far[..., 3] = (self._far_from(core, 3) & (self.is_estelle | self.is_kai | self.is_luna)).float()
        dead = far * self.has('Deadeye')[..., None]
        aim = s['adir'][:, :, 0]
        to = s['pos'][:, self.view[:, 1:self.T]] - s['pos'][:, :, None]
        at_mate = self.team_player_aim(to, aim[:, :, None]) & (s['dead'][:, self.view[:, 1:self.T]] <= 0)
        tp = self.has('Team Player')
        struck = (info['strike_hit'] > 0) & tp
        gift = (at_mate & struck[..., None]).float()
        given = torch.zeros_like(s['tp_t']).scatter_add(1, self.view[:, 1:self.T].expand(self.n, -1, -1).flatten(1), gift.flatten(1)) > 0
        used = (info['strike_hit'] > 0) & (s['tp_t'] > 0)
        s['tp_t'] = torch.where(given, 1.5, torch.where(used, 0.0, (s['tp_t'] - step_s).clamp(min=0)))
        d['amp'] = torch.zeros_like(dead)
        d['amp_core'] = DEADEYE * 0.2 * dead
        d['amp_core'][..., 0] = 0.225 * (s['tp_t'] > 0)
        drained = s['drain_t'] > 0
        s['stagger'] = torch.where(drained & alive, (s['stagger'] - s['drain_rate'] * step_s).clamp(min=0), s['stagger'])
        s['staggered'] = s['staggered'] | drained & (s['stagger'] <= 0)
        s['drain_t'] = (s['drain_t'] - step_s).clamp(min=0)
        s['stagger'] = torch.where(s['sip_t'] > 0, torch.minimum(s['stagger'] + s['sip_rate'] * step_s, self.p['stagger']), s['stagger'])
        s['sip_t'] = (s['sip_t'] - step_s).clamp(min=0)
        own_half = s['pos'][..., 0] * self.side[:, 0] < 0
        x_side = torch.sign(s['pos'][..., 0])
        crossed = (x_side != s['side_x']) & (s['side_x'] != 0) & alive
        s['side_x'] = x_side
        s['soles_t'] = torch.where(crossed & self.gear_is('Magnetized Soles'), 2.0, (s['soles_t'] - step_s).clamp(min=0))
        s['kicks_t'] = torch.where((info['strike_hit'] > 0) & self.gear_is('Slick Kicks'), 1.25, (s['kicks_t'] - step_s).clamp(min=0))
        s['boots_t'] = s['boots_t'] + step_s
        tick = (s['boots_t'] >= 1) & own_half
        s['boots'] = torch.where(tick, (s['boots'] + 1).clamp(max=10), s['boots'])
        s['boots_t'] = torch.where(s['boots_t'] >= 1, 0.0, s['boots_t'])
        up = alive.view(self.n, 2, self.T).sum(-1)
        advantage = (up > up.flip(1))[:, self.tm]
        pauldrons = self.gear_is('Powerhouse Pauldrons') & own_half
        self.dmg_taken = torch.where(pauldrons, 0.8, 1.0)
        d['size'] = 0.3 * pauldrons
        gear_haste = 0.25 * (s['soles_t'] > 0) + 0.3 * (s['kicks_t'] > 0) + 0.3 * (advantage & self.gear_is('Pummelers')) + (0.05 + 0.01 * s['boots']) * self.gear_is('Momentum Boots')
        gear_power = 25.0 * pauldrons
        strike_shot = self.gear_is('Strike Shot') & own_half
        has = self.has
        rush = (takedowns > 0) & has('Adrenaline Rush')
        s['adr_t'] = torch.where(rush, 8.0, (s['adr_t'] - step_s).clamp(min=0))
        self.cut_cooldowns(rush, 10.0)
        light_taken = hit_taken & (s['kt'] <= before['kt'] + 0.001)
        s['energy'] = torch.where(hit_taken & has('Catalyst'), (s['energy'] + torch.where(light_taken, 1.2, 3.6)).clamp(max=c.energy_max), s['energy'])
        focus = torch.where(ko, 0.0, (s['ifocus'] + 6 * normal + 2 * (light + helps)).clamp(max=100))
        s['ifocus'] = torch.where(has('Inner Focus'), focus, s['ifocus'])
        focus_cdr = 0.15 * s['ifocus'] * (1 + (s['ifocus'] >= 100)) * has('Inner Focus')
        s['dance_t'] = torch.where(got & has('Orb Dancer'), 4.5, (s['dance_t'] - step_s).clamp(min=0))
        amount = torch.where(s['orbs_n'] >= ORB_ORBS, 0.55, 0.3)
        dance = amount * (s['dance_t'] > 0)
        collect = got & has('Orb Replicator')
        mates = ~torch.eye(self.T, dtype=torch.bool, device=self.device)
        best_ally = lambda x: (x.view(self.n, 2, 1, self.T) * mates).amax(-1).view(self.n, self.P)
        offer = best_ally(ORB_SHARE * amount * (collect & has('Orb Dancer')))
        s['rdance_v'] = torch.where(offer > 0, offer, s['rdance_v'])
        s['rdance_t'] = torch.where(offer > 0, 4.5, (s['rdance_t'] - step_s).clamp(min=0))
        dance = dance + s['rdance_v'] * (s['rdance_t'] > 0)
        share = best_ally(ORB_SHARE * (1 - cut) * (collect & has('Orb Ponderer')))
        s['cd'] = torch.cat([s['cd'][..., :1], s['cd'][..., 1:] * (1 - share[..., None])], -1)
        s['sp_cd'] = s['sp_cd'] * (1 - share)
        rep = (info['orbs'] * has('Orb Replicator')).view(self.n, 2, self.T)
        given = (rep.sum(-1, keepdim=True) - rep).view(self.n, self.P)
        miss = (1 - s['stagger'] / self.p['stagger']).clamp(0, 1)
        orb_heal = (c.orb_heal[0] + (c.orb_heal[1] - c.orb_heal[0]) * miss) * self.p['stagger']
        s['stagger'] = torch.where(alive, torch.minimum(s['stagger'] + ORB_SHARE * given * orb_heal, self.p['stagger']), s['stagger'])
        s['energy'] = torch.where(alive, (s['energy'] + ORB_SHARE * given * c.orb_energy).clamp(max=c.energy_max), s['energy'])
        core_hit = info.get('core_n', info['touches']) + info.get('core_l', 0.0) > 0
        s['otp_t'] = (s['otp_t'] - step_s).clamp(min=0)
        punch_core = (s['otp_t'][..., 0] > 0) & has('One-Two Punch')
        s['otp_t'][..., 0] = torch.where(core_hit & has('One-Two Punch') & (s['otp_t'][..., 0] <= 0), 2.0, s['otp_t'][..., 0])
        slot_hit = core_slot + foe_slot > 0
        xs = info['x_special_hit'] > 0 if 'x_special_hit' in info else None
        if xs is not None:
            slot_hit = torch.cat([slot_hit[..., :1] & ~xs[..., None], slot_hit[..., 1:3], slot_hit[..., 3:] | xs[..., None]], -1)
        if slot_hit.any():
            pf_on = has('Perfect Form')[..., None]
            full4 = torch.cat([self.p['cooldown'], self.p['sp_cooldown'][..., None]], -1)
            other = slot_hit.any(-1, keepdim=True) & ~slot_hit
            lite = torch.zeros_like(slot_hit)
            lite[..., 3] = (info.get('sp_light', 0.0) > 0) & (info.get('sp_heavy', 0.0) == 0)
            if xs is not None:
                lite[..., 3] = lite[..., 3] & ~xs
            if self.pf_light and 'slot_norm' in info:
                lite[..., :3] = info['slot_norm'] <= 0
            only_light = ~(slot_hit & ~lite).any(-1, keepdim=True)
            tier = torch.where(only_light, (0.045 * full4).clamp(max=0.45), (0.135 * full4).clamp(max=1.35))
            cut4 = torch.where(other & pf_on, tier, 0.0)
            cut4[..., 0] = 0.0
            s['cd'] = (s['cd'] - cut4[..., :3]).clamp(min=0)
            s['sp_cd'] = (s['sp_cd'] - cut4[..., 3]).clamp(min=0)
        if (helps > 0).any():
            full4 = torch.cat([self.p['cooldown'], self.p['sp_cooldown'][..., None]], -1)
            per = (0.045 * full4).clamp(max=0.45)
            others = helps[..., None] - help_slot
            cut4 = others * per * has('Perfect Form')[..., None]
            cut4[..., 0] = 0.0
            s['cd'] = (s['cd'] - cut4[..., :3]).clamp(min=0)
            s['sp_cd'] = (s['sp_cd'] - cut4[..., 3]).clamp(min=0)
        broke = attackers & (s['touch_t'] < 3)
        s['ramp'] = torch.where(ko, 0.0, s['ramp'] + broke.float() * has('Rampage'))
        low = (s['staggered'] | (s['stagger'] <= 0.5 * self.p['stagger'])) & has('Stagger Swagger')
        s['stagger'] = torch.where(low & alive & (s['regen_t'] <= 0), torch.minimum(s['stagger'] + 150.0 * step_s, self.p['stagger']), s['stagger'])
        swagger = torch.where(low, 0.15, 0.075) * has('Stagger Swagger')
        s['shield_ln'] = (s['shield_ln'] - step_s).clamp(min=0)
        s['calm_t'] = torch.where(hit_taken, 0.0, s['calm_t'] + step_s)
        s['shield'] = torch.where(has('Unstoppable') & (s['shield_ln'] <= 0) & (s['calm_t'] >= 6.5), 1.0, s['shield'])
        for slot, name, key, recast in ((1, 'Primetime', '1', 1.5), (2, 'Twin Drive', '2', 1.5)):
            mine, chg, tm = (has(name), s['chg' + key], s['chgt' + key])
            if slot == 1 and self.has_drekar:
                mine = mine & ~self.is_drekar
            cd0, full = (before.get('cd', s['cd'])[..., slot], self.p['cooldown'][..., slot])
            cast = mine & (s['cd'][..., slot] > cd0 + 0.05)
            tm_new = (tm - step_s).clamp(min=0)
            done = mine & (tm > 0) & (tm_new <= 0)
            spare = done & (cd0 <= 0)
            chg = torch.where(spare, 1.0, chg)
            tm = torch.where(done, torch.where(spare, 0.0, full), tm_new)
            spend, wait = (cast & (chg > 0), cast & (chg == 0))
            tm = torch.where((spend | wait) & (tm <= 0), full, tm)
            col = torch.where(spend, torch.minimum(s['cd'][..., slot], torch.full_like(full, recast)), torch.where(wait & (tm < s['cd'][..., slot]), tm, s['cd'][..., slot]))
            s['cd'] = torch.cat([s['cd'][..., :slot], col[..., None], s['cd'][..., slot + 1:]], -1)
            chg = torch.where(spend, 0.0, chg)
            s['chg' + key] = torch.where(mine & (chg == 0) & (tm <= 0) & ~cast, 1.0, chg)
            s['chgt' + key] = tm
        missing = (1 - s['stagger'] / self.p['stagger']).clamp(0, 1)
        bz = torch.where(s['staggered'], 2.0, missing) * self.has('Berserker')
        eject = (self.gear_is('Eject Button') & self.own_half()).float()
        edge = (self.edge_gap() < 400) * self.has("Knife's Edge")
        d['power'] = 5 * gc + 23 * s['pf'] * self.has('Prize Fighter') + 50 * bz + 30 * edge
        d['cdr'] = 30 * bz + focus_cdr
        d['eject_range'] = 0.5 * eject
        d['eject_cd'] = -0.15 * eject
        d['power'] = d['power'] + gear_power
        d['proj_range'] = 0.35 * strike_shot
        opp = self.tm[:, None] != self.tm[None, :]
        enemy_struck = ((info['strike_hit'] > 0)[:, None, :] & opp[None]).any(-1)
        counter = (info['strike_hit'] > 0) & (s['cs_t'] > 0)
        self.cut_cooldowns(counter & has('Tactician'), 3.0)
        cburst = counter & (has('Heavy Handed') | has('Quick Reflexes'))
        s['cs_burst_v'] = torch.where(cburst, 0.75, s['cs_burst_v'])
        s['cs_burst_t'] = torch.where(cburst, torch.where(has('Heavy Handed'), 1.5, 0.75), (s['cs_burst_t'] - step_s).clamp(min=0))
        s['cs_t'] = torch.where(enemy_struck, 0.35, (s['cs_t'] - step_s).clamp(min=0))
        armed = (s['cs_t'] > 0) & has('Heavy Handed')
        train = has('Steam Train')
        fd, sd = (s['fdir'], s['st_dir'])
        norm = fd.norm(dim=-1) * sd.norm(dim=-1)
        same = (norm < 1e-06) | ((fd * sd).sum(-1) >= 0.92388 * norm)
        s['st_fail'] = torch.where(same, 0.0, s['st_fail'] + step_s / 0.05)
        lost = (s['st_fail'] >= 6) | ko
        s['st_dir'] = torch.where((lost | (sd.norm(dim=-1) < 1e-06))[..., None], fd, sd)
        s['st_n'] = torch.where(lost, 0.0, (s['st_n'] + step_s / 0.05).clamp(max=200))
        s['st_fail'] = torch.where(lost, 0.0, s['st_fail'])
        steam = (0.05 + 0.00375 * s['st_n']) * train
        enj = got & has('Orb Enjoyer')
        extra = torch.where(s['orbs_n'] >= ORB_ORBS, 0.2, 0.1) * c.energy_max
        s['energy'] = torch.where(enj, (s['energy'] + extra).clamp(max=c.energy_max), s['energy'])
        gift = best_ally(ORB_SHARE * extra * (enj & has('Orb Replicator')))
        s['energy'] = torch.where(gift > 0, (s['energy'] + gift).clamp(max=c.energy_max), s['energy'])
        d['haste'] = 0.03 * gc + OIA_SPEED * oia + 0.3 * edge + 0.175 * (s['fof_t'] > 0) + ego + 0.4 * (s['team_haste_t'] > 0) + 0.1 * bz + 0.00075 * s['sos'] * (1 + (s['sos'] >= 150)) * self.has('Stacks On Stacks') + gear_haste + 0.4 * (s['adr_t'] > 0) + dance + swagger + steam + s['cs_burst_v'] * (s['cs_burst_t'] > 0)
        d['size_extra'] = (0.075 + 0.075 * s['ramp']) * has('Rampage')
        d['amp_core'] = d['amp_core'] + 0.13 * punch_core[..., None]
        d['amp_core'][..., 0] = d['amp_core'][..., 0] + 0.25 * armed
        if 'oia_unit' in s:
            s['oia_unit'] = torch.where(self.has('Omega Infused Accelerator') & (s['oia_unit'] <= 0), OIA_LOSS * self.p['stagger'], s['oia_unit'])
            flat = s['oia_unit'] * oia
            s['stagger'] = (s['stagger'] - (flat - d['stagger_flat']).clamp(min=0)).clamp(min=0)
            d['stagger_flat'] = flat
            d['stagger_share'] = torch.zeros_like(oia)
        else:
            d['stagger_share'] = -OIA_LOSS * oia
