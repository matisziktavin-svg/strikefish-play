import torch
STRIKE, PRIMARY, SECONDARY, SPECIAL = range(4)
PROJECTILE = {'Dubu': (PRIMARY, SPECIAL), 'Estelle': (SECONDARY, SPECIAL), 'Juliette': (), 'Kai': (PRIMARY, SPECIAL), 'X': (), 'Luna': (PRIMARY, SPECIAL), 'Rasmus': (SPECIAL,), 'Era': (SPECIAL,), 'Asher': (SPECIAL,), 'Octavia': (PRIMARY,), 'Drekar': (PRIMARY, SPECIAL), 'Aimi': (PRIMARY, SPECIAL)}
CREATION = {'Dubu': (PRIMARY, SPECIAL), 'Estelle': (), 'Juliette': (), 'Kai': (), 'X': (), 'Luna': (), 'Rasmus': (), 'Era': (), 'Asher': (), 'Octavia': (), 'Drekar': (), 'Aimi': (SPECIAL,)}
MOVEMENT = {'Dubu': (SECONDARY,), 'Estelle': (SECONDARY,), 'Juliette': (SECONDARY,), 'Kai': (SECONDARY,), 'X': (SECONDARY,), 'Luna': (SECONDARY,), 'Rasmus': (SECONDARY,), 'Era': (SECONDARY,), 'Asher': (SECONDARY,), 'Octavia': (SECONDARY,), 'Drekar': (SECONDARY,), 'Aimi': (SECONDARY,)}
IMPACT = {'Juliette': (PRIMARY, SPECIAL), 'Dubu': (SECONDARY,), 'Estelle': (PRIMARY,), 'Kai': (), 'X': (PRIMARY,), 'Luna': (SPECIAL,), 'Rasmus': (), 'Era': (PRIMARY,), 'Asher': (), 'Octavia': (SPECIAL,), 'Drekar': (PRIMARY,), 'Aimi': (PRIMARY, SECONDARY)}
SPARK = ('Spark of Agility', 'Spark of Focus', 'Spark of Strength', 'Spark of Resilience', 'Spark of Leadership')

def _slots(slots, x):
    return {k: x for k in slots}
AWAKENINGS = {'Rapid Fire': lambda who, sparks: dict(cd={PRIMARY: -0.33}), 'Spark of Agility': lambda who, sparks: dict(haste=0.01 + 0.05 * sparks), 'Spark of Focus': lambda who, sparks: dict(cdr=4.0 + 12.0 * sparks), 'Spark of Strength': lambda who, sparks: dict(power=4.0 + 20.0 * sparks), 'Bulk Up': lambda who, sparks: dict(stagger=350.0, power_per_100_stagger=1.75), 'Peak Performance': lambda who, sparks: dict(stagger=350.0, haste_per_100_stagger=0.006), 'Specialized Training': lambda who, sparks: dict(amp={SPECIAL: 0.4}, amp_core={SPECIAL: 0.08}), 'Missile Propulsion': lambda who, sparks: dict(amp=_slots(PROJECTILE[who], 0.2), amp_core=_slots(PROJECTILE[who], 0.04), range=_slots(PROJECTILE[who], 0.7)), 'Siege Machine': lambda who, sparks: dict(range=_slots(PROJECTILE[who], 0.3), amp=_slots(CREATION[who], 0.15), amp_core=_slots(CREATION[who], 0.03), creation_time=0.3), 'Timeless Creator': lambda who, sparks: dict(creation_time=0.7, creation_size=0.35), 'Aerials': lambda who, sparks: dict(range=_slots(PROJECTILE[who], 0.4), move_range=_slots(MOVEMENT[who], 0.8)), 'Chronoboost': lambda who, sparks: dict(move_range=_slots(MOVEMENT[who], 0.7), buff_time=0.225), 'Explosive Entrance': lambda who, sparks: dict(move_range=_slots(MOVEMENT[who], 0.7), amp=_slots(IMPACT[who], 0.125), amp_core=_slots(IMPACT[who], 0.025)), 'Built Different': lambda who, sparks: dict(size=0.3, amp=_slots(IMPACT[who], 0.05), amp_core=_slots(IMPACT[who], 0.01)), 'Might of the Colossus': lambda who, sparks: dict(size=0.15, power_per_size=0.65), 'Hotshot': lambda who, sparks: dict(amp_core={PRIMARY: 0.13, SECONDARY: 0.13, SPECIAL: 0.13}), 'Reptile Remedy': lambda who, sparks: dict(stagger=400.0), 'Glass Cannon': lambda who, sparks: dict(), 'Berserker': lambda who, sparks: dict(), 'Omega Infused Accelerator': lambda who, sparks: dict(), "Knife's Edge": lambda who, sparks: dict(), 'Prize Fighter': lambda who, sparks: dict(), 'Stacks On Stacks': lambda who, sparks: dict(), 'Fight or Flight': lambda who, sparks: dict(), 'Egoist': lambda who, sparks: dict(), 'Fire Up!': lambda who, sparks: dict(), 'Stinger': lambda who, sparks: dict(), 'Tempo Swing': lambda who, sparks: dict(), 'Recovery Drone': lambda who, sparks: dict(size=0.25), 'Orb Ponderer': lambda who, sparks: dict(), 'Demolitionist': lambda who, sparks: dict(size=0.25), 'Heavy Impact': lambda who, sparks: dict(amp=_slots(IMPACT[who], 0.2), amp_core=_slots(IMPACT[who], 0.04)), 'Deadeye': lambda who, sparks: dict(), 'Team Player': lambda who, sparks: dict(), 'Big Fish': lambda who, sparks: dict(size=0.275, stagger=175.0), 'Spark of Resilience': lambda who, sparks: dict(stagger=100.0 + 350.0 * sparks), 'Reverberation': lambda who, sparks: dict(stagger=350.0, cdr_per_100_stagger=1.25), 'Monumentalist': lambda who, sparks: dict(creation_size=1.0, amp=_slots(CREATION[who], 0.2), amp_core=_slots(CREATION[who], 0.04)), 'Cast To Last': lambda who, sparks: dict(buff_time=0.5, creation_time=0.4), 'Super Surge': lambda who, sparks: dict(move_range=_slots(MOVEMENT[who], 0.75), amp=_slots(MOVEMENT[who], 0.3), amp_core=_slots(MOVEMENT[who], 0.06)), 'Among Titans': lambda who, sparks: dict(size=-0.3, haste=0.15), 'Spark of Leadership': lambda who, sparks: dict(cdr=4.0, stagger=125.0, power=6.0, haste=0.01), 'Quick Strike': lambda who, sparks: dict(cd={STRIKE: -0.2}), 'Extra Special': lambda who, sparks: dict(cd={SPECIAL: -0.3}), 'Adrenaline Rush': lambda who, sparks: dict(cd_flat=1.0), 'Catalyst': lambda who, sparks: dict(energy_gain=0.15), 'Inner Focus': lambda who, sparks: dict(), 'Orb Dancer': lambda who, sparks: dict(), 'Orb Replicator': lambda who, sparks: dict(), 'One-Two Punch': lambda who, sparks: dict(), 'Perfect Form': lambda who, sparks: dict(), 'Rampage': lambda who, sparks: dict(), 'Stagger Swagger': lambda who, sparks: dict(), 'Unstoppable': lambda who, sparks: dict(), 'Creator of Durable Things': lambda who, sparks: dict(creation_time=0.75, amp=_slots(CREATION[who], 0.05), amp_core=_slots(CREATION[who], 0.025)), 'Orb Smasher': lambda who, sparks: dict(), 'Orb Enjoyer': lambda who, sparks: dict(), 'Steam Train': lambda who, sparks: dict(), 'Tactician': lambda who, sparks: dict(cdr=12.0), 'Heavy Handed': lambda who, sparks: dict(amp_core={STRIKE: 0.05}), 'Quick Reflexes': lambda who, sparks: dict(haste=0.05), 'Twin Drive': lambda who, sparks: dict(cd={SECONDARY: -0.02}), 'Primetime': lambda who, sparks: dict(amp={PRIMARY: -0.05}, amp_core={PRIMARY: -0.01})}
ALLY = {'Among Titans': dict(size=0.15)}
LEADERSHIP_SHARE = 0.3
ACTIVE_FILES = ('Extra Special', 'Twin Drive', 'Primetime', 'Rapid Fire', 'Deadeye', 'Missile Propulsion', 'Aerials', 'Explosive Entrance', 'Chronoboost', 'Cast To Last', 'Siege Machine', 'Monumentalist', 'Rampage', 'Hotshot', 'Unstoppable', 'Team Player', 'Adrenaline Rush', 'Stacks On Stacks', 'One-Two Punch', 'Prize Fighter', 'Catalyst', 'Spark of Focus', 'Spark of Resilience', 'Spark of Strength', 'Spark of Agility', 'Super Surge', 'Timeless Creator', 'Stagger Swagger', 'Big Fish', 'Built Different', 'Perfect Form', 'Fight or Flight', "Knife's Edge", 'Egoist')
BENCHED = ('Berserker', 'Bulk Up', 'Demolitionist', 'Fire Up!', 'Glass Cannon', 'Heavy Impact', 'Might of the Colossus', 'Omega Infused Accelerator', 'Orb Ponderer', 'Peak Performance', 'Recovery Drone', 'Reptile Remedy', 'Specialized Training', 'Stinger', 'Tempo Swing')
OTHER = ('Among Titans', 'Inner Focus', 'Orb Dancer', 'Orb Replicator', 'Quick Strike', 'Reverberation', 'Spark of Leadership')
FILES_ONLY = ('Creator of Durable Things', 'Orb Smasher', 'Orb Enjoyer', 'Steam Train', 'Tactician', 'Heavy Handed', 'Quick Reflexes')
LIVE = ('Aerials', 'Berserker', 'Built Different', 'Bulk Up', 'Chronoboost', 'Deadeye', 'Demolitionist', 'Egoist', 'Explosive Entrance', 'Fight or Flight', 'Fire Up!', 'Glass Cannon', 'Heavy Impact', 'Hotshot', "Knife's Edge", 'Might of the Colossus', 'Missile Propulsion', 'Omega Infused Accelerator', 'Orb Ponderer', 'Peak Performance', 'Prize Fighter', 'Rapid Fire', 'Recovery Drone', 'Reptile Remedy', 'Siege Machine', 'Spark of Agility', 'Spark of Focus', 'Spark of Strength', 'Specialized Training', 'Stacks On Stacks', 'Stinger', 'Team Player', 'Tempo Swing', 'Timeless Creator')
FORMER = ('Adrenaline Rush', 'Among Titans', 'Big Fish', 'Cast To Last', 'Catalyst', 'Extra Special', 'Inner Focus', 'Monumentalist', 'Orb Dancer', 'Orb Replicator', 'One-Two Punch', 'Perfect Form', 'Primetime', 'Quick Strike', 'Rampage', 'Reverberation', 'Spark of Leadership', 'Spark of Resilience', 'Stagger Swagger', 'Super Surge', 'Twin Drive', 'Unstoppable')
POOL = LIVE + FORMER + FILES_ONLY
assert set(LIVE + FORMER) == set(ACTIVE_FILES + BENCHED + OTHER) and len(set(POOL)) == len(POOL)
ROTATIONS = {'2026-12-06': ('Adrenaline Rush', 'Berserker', 'Big Fish', 'Built Different', 'Bulk Up', 'Chronoboost', 'Deadeye', 'Demolitionist', 'Explosive Entrance', 'Glass Cannon', 'Heavy Handed', 'Heavy Impact', 'Hotshot', 'Inner Focus', 'Might of the Colossus', 'Missile Propulsion', 'Monumentalist', 'Omega Infused Accelerator', 'One-Two Punch', 'Orb Replicator', 'Perfect Form', 'Quick Reflexes', 'Reverberation', 'Siege Machine', 'Spark of Agility', 'Spark of Focus', 'Spark of Resilience', 'Spark of Strength', 'Specialized Training', 'Stacks On Stacks', 'Stinger', 'Super Surge', 'Tempo Swing', 'Timeless Creator')}
ACTIVE = ROTATIONS['2026-12-06']
assert len(ACTIVE) == len(set(ACTIVE)) == 34 and set(ACTIVE) <= set(POOL)
ROTATION = POOL
USELESS = {'Juliette': ('Missile Propulsion', 'Siege Machine', 'Timeless Creator', 'Deadeye', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'Estelle': ('Timeless Creator', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'Dubu': ('Orb Smasher',), 'Kai': ('Timeless Creator', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'X': ('Missile Propulsion', 'Siege Machine', 'Timeless Creator', 'Deadeye', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'Luna': ('Timeless Creator', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'Rasmus': ('Timeless Creator', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'Era': ('Timeless Creator', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'Asher': ('Timeless Creator', 'Monumentalist', 'Cast To Last', 'Creator of Durable Things', 'Orb Smasher'), 'Octavia': ('Timeless Creator', 'Monumentalist', 'Creator of Durable Things', 'Orb Smasher'), 'Drekar': ('Timeless Creator', 'Monumentalist', 'Creator of Durable Things', 'Orb Smasher'), 'Aimi': ('Timeless Creator', 'Cast To Last', 'Orb Smasher')}

def soft_speed(total):
    return torch.minimum(total, torch.full_like(total, 750.0)) + (total - 750).clamp(0, 150) * 0.5 + (total - 900).clamp(min=0) * 0.25

def useless_mask(device='cpu'):
    from .strikers import STRIKERS
    m = torch.zeros(len(STRIKERS), len(POOL), dtype=torch.bool, device=device)
    for i, s in enumerate(STRIKERS):
        for a in USELESS.get(s.name, ()):
            m[i, POOL.index(a)] = True
    return m

def prefer_useful(options, useless):
    good = options & ~useless
    return torch.where(good.any(-1, keepdim=True), good, options)
GEAR_FORWARD = ('Siphoning Wand', 'Pummelers', 'Magnetized Soles', 'Vicious Vambrace', 'Slick Kicks')
GEAR_GOALIE = ('Momentum Boots', 'Powerhouse Pauldrons', 'Eject Button', 'Strike Shot')
GEAR = GEAR_FORWARD + GEAR_GOALIE
G = {name: i for i, name in enumerate(GEAR)}
GEAR_STATIC = {'Pummelers': lambda who: dict(kb_player={PRIMARY: 0.1, SECONDARY: 0.1, SPECIAL: 0.0 if who == 'Estelle' else 0.1})}
BUILT = tuple((i for i, a in enumerate(POOL) if a in AWAKENINGS))

def exclusion_matrix(device='cpu'):
    from .exclusions import EXCLUDES
    m = torch.zeros(len(POOL), len(POOL), dtype=torch.bool, device=device)
    for a, bs in EXCLUDES.items():
        for b in bs:
            m[POOL.index(a), POOL.index(b)] = True
    return m

def active_mask(device='cpu'):
    m = torch.zeros(len(POOL), dtype=torch.bool, device=device)
    m[[POOL.index(a) for a in ACTIVE]] = True
    return m

def second_offer(order, device='cpu'):
    ex = exclusion_matrix(device)
    first = order[:, 0]
    ok = ~ex[first[:, None], order]
    ok[:, 0] = False
    pos = ok.int().argmax(-1)
    pos = torch.where(ok.any(-1), pos, torch.ones_like(pos))
    order = order.clone()
    row = torch.arange(len(order), device=order.device)
    second = order[row, pos].clone()
    order[row, pos] = order[:, 1].clone()
    order[:, 1] = second
    return order
assert all((a in POOL for a in AWAKENINGS))

class Build:

    def build_state(self):
        z = lambda *k: torch.zeros(self.n, self.P, *k, device=self.device)
        self.held = torch.zeros(self.n, self.P, len(POOL), dtype=torch.bool, device=self.device)
        self.mods = dict(power=z(), haste=z(), cdr=z(), stagger=z(), size=z(), amp=z(4), amp_core=z(4), cd=z(4), range=z(4), move_range=z(4), creation_time=z(), creation_size=z(), haste_effects=z(), buff_time=z(), power_per_100_stagger=z(), haste_per_100_stagger=z(), cdr_per_100_stagger=z(), power_per_size=z(), kb_player=z(4), cd_flat=z(), energy_gain=z())
        self.stack = 0.0
        self.syn_stack = 0.0
        self.active_only = False
        self.gear = torch.full((self.n, self.P), -1, dtype=torch.long, device=self.device)
        self.dmg_taken = torch.ones(self.n, self.P, device=self.device)

    def offer_mask(self):
        built = torch.zeros(len(POOL), dtype=torch.bool, device=self.device)
        built[list(BUILT)] = True
        return built & active_mask(self.device) if self.active_only else built

    def draw_match(self, n):
        dev, P, N, gen = (self.device, self.P, len(POOL), self.gen)
        u = torch.rand(n, device=dev, generator=gen)
        sets = torch.where(u < 0.45, 1, torch.where(u < 0.8, 2, 3))
        built = self.offer_mask()
        luck = torch.rand(n, N, device=dev, generator=gen).masked_fill(~built, -1.0)
        order = second_offer(luck.argsort(-1, descending=True), dev)
        pair = order[:, :2]
        bad = useless_mask(dev)[self.who[:n]]
        choose = torch.randint(0, 2, (n, P), device=dev, generator=gen)
        pair_bad = bad.gather(2, pair[:, None].expand(-1, P, -1))
        choose = torch.where(pair_bad.gather(2, choose[..., None])[..., 0] & ~pair_bad.gather(2, 1 - choose[..., None])[..., 0], 1 - choose, choose)
        held = torch.zeros(n, P, N, dtype=torch.bool, device=dev)
        held.scatter_(2, pair.gather(1, choose)[..., None], True)
        for k in (1, 2):
            pool = order[:, 2 + 8 * (k - 1):2 + 8 * k]
            rank = torch.rand(n, P, device=dev, generator=gen).argsort(-1)
            taken = torch.zeros(n, 8, dtype=torch.bool, device=dev)
            got = torch.zeros(n, P, dtype=torch.long, device=dev)
            for r in range(P):
                who = rank[:, r]
                worthless = bad.gather(1, who[:, None, None].expand(-1, 1, N))[:, 0].gather(1, pool)
                open_ = prefer_useful(~taken, worthless)
                want = torch.rand(n, 8, device=dev, generator=gen).masked_fill(~open_, -1.0).argmax(-1)
                got.scatter_(1, who[:, None], want[:, None])
                taken.scatter_(1, want[:, None], True)
            new = pool.gather(1, got)
            add = (sets > k)[:, None]
            held = held | torch.nn.functional.one_hot(new, N).bool() & add[..., None]
        if self.stack > 0:
            held = self.stack_builds(held)
        if self.syn_stack > 0:
            held = self.syn_builds(held)
        start = torch.tensor([0, 3, 6], device=dev)[sets - 1]
        span = torch.tensor([5, 5, 5], device=dev)[sets - 1]
        rounds = start + (torch.rand(n, device=dev, generator=gen) * span).floor()
        return (held, rounds[:, None].float())

    def stack_builds(self, held):
        from .draft import EXPLORE_W, FAM
        n, P, N = held.shape
        dev, gen = (held.device, self.gen)
        go = torch.rand(n, P, device=dev, generator=gen) < self.stack
        if not go.any():
            return held
        k = torch.randint(2, 5, (n, P), device=dev, generator=gen)
        fam = torch.multinomial(EXPLORE_W.to(dev), n * P, replacement=True, generator=gen).view(n, P)
        members = FAM.to(dev).bool()[fam] & self.offer_mask() & ~useless_mask(dev)[self.who[:n]]
        luck = torch.rand(n, P, N, device=dev, generator=gen).masked_fill(~members, -1.0)
        rank = luck.argsort(-1, descending=True).argsort(-1)
        stacked = (rank < k[..., None]) & members
        go = go & (stacked.sum(-1) >= 2)
        return torch.where(go[..., None], stacked, held)

    def syn_builds(self, held):
        from .synergy import CONV_IDX, NC, SRC
        n, P, N = held.shape
        dev, gen = (held.device, self.gen)
        go = torch.rand(n, P, device=dev, generator=gen) < self.syn_stack
        if not go.any():
            return held
        c = torch.randint(NC, (n, P), device=dev, generator=gen)
        conv = torch.nn.functional.one_hot(CONV_IDX.to(dev)[c], N).bool()
        usable = self.offer_mask() & ~useless_mask(dev)[self.who[:n]]
        srcs = (SRC.to(dev) > 0)[c] & usable & ~conv
        k = torch.randint(1, 4, (n, P), device=dev, generator=gen)
        luck = torch.rand(n, P, N, device=dev, generator=gen).masked_fill(~srcs, -1.0)
        rank = luck.argsort(-1, descending=True).argsort(-1)
        stacked = (rank < k[..., None]) & srcs | conv
        go = go & (conv & usable).any(-1) & (stacked.sum(-1) >= 2)
        return torch.where(go[..., None], stacked, held)

    def draw_held(self, n):
        lo, hi = self.build_size
        k = torch.randint(lo, hi + 1, (n, self.P, 1), device=self.device, generator=self.gen)
        luck = torch.rand(n, self.P, len(POOL), device=self.device, generator=self.gen)
        built = self.offer_mask()
        luck = luck + useless_mask(self.device)[self.who[:n]].float()
        rank = luck.masked_fill(~built, 3.0).argsort(-1).argsort(-1)
        return rank < k

    def draw_gear(self, n):
        u = torch.rand(n, self.P, device=self.device, generator=self.gen)
        goalie = torch.arange(self.P, device=self.device) % self.T == 0
        return torch.where(goalie, len(GEAR_FORWARD) + (u * len(GEAR_GOALIE)).long(), (u * len(GEAR_FORWARD)).long())

    def set_builds(self, held, gear=None):
        from .strikers import STRIKERS
        held = held.to(self.device)
        if 'orbs_n' in self.s:
            new = (held & ~self.held)[..., [POOL.index('Orb Ponderer'), POOL.index('Orb Dancer')]].any(-1)
            self.s['orbs_n'] = torch.where(new, 0.0, self.s['orbs_n'])
        self.held = held
        if gear is not None:
            self.gear = gear.to(self.device)
        for v in self.mods.values():
            v.zero_()
        sparks = held[..., [POOL.index(x) for x in SPARK]].sum(-1).float()
        names = [s.name for s in STRIKERS]
        for a, name in enumerate(POOL):
            has = held[..., a]
            if name not in AWAKENINGS or not has.any():
                continue
            for k, who in enumerate(names):
                mine = has & (self.who == k)
                if not mine.any():
                    continue
                for n_sp in sparks[mine].unique().tolist():
                    sel = mine & (sparks == n_sp)
                    for key, val in AWAKENINGS[name](who, n_sp).items():
                        if isinstance(val, dict):
                            for slot, x in val.items():
                                self.mods[key][..., slot] += sel * x
                        else:
                            self.mods[key] += sel * val
        T = self.T
        team = lambda x: x.view(*x.shape[:-1], 2, T).sum(-1, keepdim=True).expand(*x.shape[:-1], 2, T).reshape(x.shape)
        for name, gift in ALLY.items():
            has = held[..., POOL.index(name)].float()
            for key, val in gift.items():
                self.mods[key] += (team(has) - has) * val
        lead = held[..., POOL.index('Spark of Leadership')]
        if lead.any():
            for k, who in enumerate(names):
                for sp in SPARK:
                    sel = held[..., POOL.index(sp)] & lead & (self.who == k)
                    if not sel.any():
                        continue
                    for n_sp in sparks[sel].unique().tolist():
                        s2 = (sel & (sparks == n_sp)).float()
                        share = (team(s2) - s2) * LEADERSHIP_SHARE
                        for key, val in AWAKENINGS[sp](who, n_sp).items():
                            if not isinstance(val, dict):
                                self.mods[key] += share * val
        for name, f in GEAR_STATIC.items():
            for k, who in enumerate(names):
                sel = (self.gear == G[name]) & (self.who == k)
                if sel.any():
                    for key, val in f(who).items():
                        for slot, x in val.items():
                            self.mods[key][..., slot] += sel * x

    def apply_stats(self, heal=True):
        t, m, p = (self.tables, self.mods, self.p)
        g = lambda k: t[k][self.who]
        level_bonus = 0.0
        if self.levels:
            from .levels import TOP, level
            level_bonus = self.lvl_bonus * (level(self.s['xp']) - 1) / (TOP - 1)
        dyn = getattr(self, 'dyn', None) or dict(power=0.0, haste=0.0, cdr=0.0, stagger_share=0.0)
        stagger = (self.base_stagger + level_bonus) * (1 + dyn['stagger_share']) + m['stagger'] - dyn.get('stagger_flat', 0.0)
        if 'stagger_flat' in dyn:
            stagger = stagger.clamp(min=1.0)
        size = m['size'] + dyn.get('size', 0.0) + dyn.get('size_extra', 0.0)
        sized = size
        if getattr(self, 'has_x', False):
            from .kits import BRAWL_SIZE
            sized = size + BRAWL_SIZE * self.x_brawling()
        power = g('power') + m['power'] + dyn['power'] + m['power_per_100_stagger'] * stagger / 100 + m['power_per_size'] * sized * 100
        if getattr(self, 'has_era', False):
            power = self.era_power(power)
        haste = m['haste'] + dyn['haste'] + m['haste_per_100_stagger'] * stagger / 100
        amp, amp_core = (1 + m['amp'] + dyn.get('amp', 0.0), 1 + m['amp_core'] + dyn.get('amp_core', 0.0))
        unit = g('core_kb_base') + g('core_kb_ratio') * power[..., None]
        self.strike_core_unit = unit[..., 0]
        p['core_kb'] = unit * amp_core[..., :3]
        p['player_kb'] = (g('player_kb_base') + g('player_kb_ratio') * power[..., None]) * (amp[..., :3] + m['kb_player'][..., :3])
        p['damage'] = (g('damage_base') + g('damage_ratio') * power[..., None]) * amp[..., :3]
        p['sp_core'] = (g('sp_core_base') + g('sp_core_ratio') * power) * amp_core[..., 3]
        p['sp_damage'] = (g('sp_damage_base') + g('sp_damage_ratio') * power) * amp[..., 3]
        p['sp_push'] = (g('sp_push_base') + g('sp_push_ratio') * power) * amp[..., 3]
        p['burst_kb'] = g('burst_kb_base') + g('burst_kb_ratio') * power
        p['burst_damage'] = g('burst_damage_base') + g('burst_damage_ratio') * power
        total = g('speed') * (1 + haste)
        p['speed'] = soft_speed(total)
        self.haste = haste
        rate = 1 / (1 + (m['cdr'] + dyn['cdr'] + m['cdr_per_100_stagger'] * stagger / 100) / 100)
        flat = torch.stack([torch.zeros_like(m['cd_flat']), m['cd_flat'], m['cd_flat']], -1)
        p['cooldown'] = (g('cooldown') * (1 + m['cd'][..., :3]) * rate[..., None] - flat).clamp(min=0.5)
        p['sp_cooldown'] = (g('sp_cooldown') * (1 + m['cd'][..., 3]) * rate - m['cd_flat']).clamp(min=0.5)
        p['power'] = power
        if heal:
            self.s['stagger'] = self.s['stagger'] + (stagger - p['stagger']).clamp(min=0)
        p['stagger'] = stagger
        self.s['stagger'] = torch.minimum(self.s['stagger'], stagger)
        self.core_kb, self.player_kb, self.damage, self.cooldown = (p['core_kb'], p['player_kb'], p['damage'], p['cooldown'])
        from .kits import MISSILE_LOW_T, BIG_LIFE, BOLT_LIFE, BOOM_LIFE, BLAST_LIFE, CANNON_LIFE, POP_LIFE, SHOT_LIFE, SWIPE_MAX, TURRET_LIFE, BLOCK_LIFE, LOG_BRAKE, LOG_LIFE, PILLAR_LIFE, THORN_LIFE, WARP_MAX, WARP_SEEK
        from .strikers import STRIKERS
        rng, mrng, ct, cs = (m['range'], m['move_range'], m['creation_time'], m['creation_size'])
        if 'eject_range' in dyn:
            mrng = torch.cat([mrng[..., :SECONDARY], (mrng[..., SECONDARY] + dyn['eject_range'])[..., None], mrng[..., SECONDARY + 1:]], -1)
            self.p['cooldown'] = torch.cat([self.p['cooldown'][..., :SECONDARY], (self.p['cooldown'][..., SECONDARY] * (1 + dyn['eject_cd']))[..., None], self.p['cooldown'][..., SECONDARY + 1:]], -1)
            self.cooldown = self.p['cooldown']
        if torch.is_tensor(dyn.get('proj_range', 0.0)):
            proj = torch.zeros_like(rng)
            for k, name in enumerate((x.name for x in STRIKERS)):
                for slot in PROJECTILE[name]:
                    proj[..., slot] = torch.where(self.who == k, dyn['proj_range'], proj[..., slot])
            rng = rng + proj
        self.km = dict(log_brake=LOG_BRAKE / (1 + rng[..., PRIMARY]), log_life=LOG_LIFE * (1 + ct), log_size=(1 + cs).sqrt(), block_life=BLOCK_LIFE * (1 + rng[..., SPECIAL]), thorn_life=THORN_LIFE * (1 + rng[..., SPECIAL]), pillar_life=PILLAR_LIFE * (1 + ct), warp_max=WARP_MAX * (1 + mrng[..., SECONDARY]), warp_seek=WARP_SEEK * (1 + rng[..., SECONDARY]), blast_life=BLAST_LIFE * (1 + rng[..., PRIMARY]), big_life=BIG_LIFE * (1 + rng[..., SPECIAL]), run_amp=1 + mrng[..., SECONDARY], bolt_life=BOLT_LIFE * (1 + rng[..., SPECIAL]), shot_life=SHOT_LIFE * (1 + rng[..., PRIMARY]), pop_life=POP_LIFE * (1 + rng[..., PRIMARY]), cannon_life=CANNON_LIFE * (1 + rng[..., SPECIAL]), turret_life=TURRET_LIFE * (1 + ct), aimi_blink_max=SWIPE_MAX * (1 + mrng[..., SECONDARY]), boom_life=BOOM_LIFE * (1 + rng[..., PRIMARY]), swarm_amp=rng[..., SPECIAL], missile_life=MISSILE_LOW_T + (1245 * (1 + rng[..., PRIMARY]) - 140) / 2600)
        p['dash_speed'] = g('dash_speed') * (1 + mrng[..., SECONDARY])
        p['active'] = self.active_t = g('active').clone()
        if getattr(self, 'has_luna', False):
            p['dash_speed'] = torch.where(self.is_luna, g('dash_speed'), p['dash_speed'])
            p['active'][..., 2] = torch.where(self.is_luna, p['active'][..., 2] * (1 + mrng[..., SECONDARY]), p['active'][..., 2])
        grow = self.grow = 1 + size
        if getattr(self, 'has_era', False):
            grow = self.grow = grow * self.era_scale()
        p['hit_r'], p['walk_r'] = (g('hit_r') * grow, g('walk_r') * grow)
        radius = g('radius').clone()
        radius[..., 0] = radius[..., 0] * grow
        radius[..., 1] = torch.where(self.is_juliette, radius[..., 1] * grow, radius[..., 1])
        p['radius'] = self.radius = radius
        if getattr(self, 'has_x', False):
            self.x_body()
        c = self.c
        self.sp_jab = (c.sp_jab[0] + c.sp_jab[1] * power) * amp[..., 3]
        self.sp_jab_core = (c.sp_jab_core[0] + c.sp_jab_core[1] * power) * amp_core[..., 3]
