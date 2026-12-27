from dataclasses import dataclass
import torch
from .config import Flags, GameConfig, Pair, Trio
C = GameConfig()
NEVER = -1000000.0

@dataclass(frozen=True)
class Striker:
    name: str
    power: float
    speed: float
    stagger: float
    hit_r: float
    walk_r: float
    cooldown: Trio
    core_kb: tuple[Pair, Pair, Pair]
    player_kb: tuple[Pair, Pair, Pair]
    damage: tuple[Pair, Pair, Pair]
    windup: Trio
    active: Trio
    start: Trio
    reach: Trio
    radius: Trio
    late: Trio
    dash_speed: float
    sp_cooldown: float
    sp_time: float
    sp_root: bool
    sp_core: Pair
    sp_damage: Pair
    sp_light: bool
    span: Trio
    light: Flags | None = None
    walk: Flags = (False, False, False)
    free: Flags = (False, False, False)
    box: Flags = (False, False, False)
    open: Flags = (False, False, False)
    sp_push: Pair | None = None
JULIETTE = Striker('Juliette', C.power, C.speed, C.stagger, C.player_r, C.walk_r, cooldown=C.cooldown, core_kb=C.core_kb, player_kb=C.player_kb, damage=C.damage, windup=C.windup, active=C.active, start=(0.0, 0.0, 0.0), reach=C.reach, radius=C.radius, late=(0.0, 0.4, 0.0), dash_speed=C.dash_speed, sp_cooldown=C.sp_cooldown, sp_time=C.sp_time, sp_root=False, sp_core=C.sp_kick_core, sp_damage=C.sp_kick, sp_light=False, span=(265.0, 500.0, 330.0))
DUBU = Striker('Dubu', 100.0, 435.0, 1500.0, 75.0, 65.0, cooldown=(0.9, 9.0, 17.0), core_kb=((1230, 1.25), (1320, 1.7), (0, 0)), player_kb=((150, 0.75), (170, 0.85), (220, 1.1)), damage=((75, 0.375), (170, 0.85), (220, 1.1)), windup=(0.0, 0.4, 0.125), active=(0.15, 0.0, 420 / 950), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(140.0, NEVER, NEVER), late=(0.0, 0.4, 0.0), dash_speed=950.0, sp_cooldown=40.0, sp_time=0.25, sp_root=True, sp_core=(1340, 1.8), sp_damage=(180, 0.9), sp_light=False, span=(700.0, 600.0, 480.0))
ESTELLE = Striker('Estelle', 110.0, 445.0, 1200.0, 55.0, 46.0, cooldown=(0.9, 10.0, 17.0), core_kb=((1230, 1.25), (1350, 1.85), (1260, 1.4)), player_kb=((150, 0.75), (185, 0.925), (140, 0.7)), damage=((75, 0.375), (185, 0.925), (140, 0.7)), windup=(0.0, 0.4, 0.3), active=(0.1, 0.1, 0.0), start=(0.0, 70.0, 0.0), reach=(0.0, 950.0, 0.0), radius=(125.0, 60.0, NEVER), late=(0.0, 0.5, 0.0), dash_speed=0.0, sp_cooldown=22.0, sp_time=0.15, sp_root=True, sp_core=(1240, 1.3), sp_damage=(130, 0.65), sp_light=True, span=(1010.0, 780.0, 890.0))
KAI = Striker('Kai', 90.0, 475.0, 1150.0, 55.0, 46.0, cooldown=(0.9, 12.0, 16.0), core_kb=((1230, 1.25), (700, 0.325), (0, 0)), player_kb=((150, 0.75), (60, 0.25), (0, 0)), damage=((75, 0.375), (60, 0.25), (0, 0)), windup=(0.0, 0.0, 0.0), active=(0.1, 0.5, 0.0), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(125.0, NEVER, NEVER), late=(0.0, 0.0, 0.0), dash_speed=0.0, sp_cooldown=23.0, sp_time=0.25, sp_root=True, sp_core=(1400, 2.1), sp_damage=(240, 1.2), sp_light=False, span=(747.0, 0.0, 1280.0), light=(True, True, False), walk=(False, True, False), free=(False, False, True))
X = Striker('X', 125.0, 440.0, 1400.0, 70.0, 60.0, cooldown=(0.9, 10.0, 15.0), core_kb=((1230, 1.25), (1360, 1.9), (1360, 1.9)), player_kb=((150, 0.75), (190, 0.95), (190, 0.95)), damage=((75, 0.375), (190, 0.95), (190, 0.95)), windup=(0.0, 0.6, 0.5), active=(0.15, 1 / 15, 0.25), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 140.0), radius=(132.5, NEVER, 85.0), late=(0.0, 0.6 + 1 / 15, 0.0), dash_speed=1600.0, sp_cooldown=37.5, sp_time=0.0, sp_root=False, sp_core=(0, 0), sp_damage=(0, 0), sp_light=False, span=(370.0, 610.0, 0.0), walk=(False, True, False), box=(False, False, True))
LUNA = Striker('Luna', 110.0, 460.0, 1200.0, 55.0, 46.0, cooldown=(0.9, 7.5, 15.0), core_kb=((1230, 1.25), (1390, 2.05), (1380, 2.0)), player_kb=((150, 0.75), (220, 1.1), (200, 0)), damage=((75, 0.375), (220, 1.1), (200, 0)), windup=(0.0, 0.15, 0.125), active=(0.1, 0.0, 1.5), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(125.0, NEVER, NEVER), late=(0.0, 0.15, 0.0), dash_speed=2300.0, sp_cooldown=30.0, sp_time=0.0, sp_root=False, sp_core=(1740, 2.45), sp_damage=(380, 1.9), sp_light=False, span=(1345.0, 3575.0, 1855.0), light=(True, False, False), walk=(False, False, True), open=(False, False, True))
RASMUS = Striker('Rasmus', 100.0, 450.0, 1300.0, 55.0, 46.0, cooldown=(0.9, 8.0, 16.0), core_kb=((1230, 1.25), (1350, 1.85), (1300, 1.6)), player_kb=((150, 0.75), (185, 0.925), (160, 0.8)), damage=((75, 0.375), (185, 0.925), (160, 0.8)), windup=(0.0, 0.35, 0.0), active=(0.1, 0.1, 0.0), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(125.0, NEVER, NEVER), late=(0.0, 0.0, 0.0), dash_speed=0.0, sp_cooldown=22.0, sp_time=0.15, sp_root=True, sp_core=(1395, 4.0), sp_damage=(230, 1.15), sp_light=False, span=(620.0, 292.5, 1027.0), light=(True, False, True), walk=(False, False, True), sp_push=(400, 2.0))
ERA = Striker('Era', 90.0, 460.0, 1300.0, 55.0, 46.0, cooldown=(0.9, 9.0, 18.0), core_kb=((1230, 1.25), (1280, 1.5), (0, 0)), player_kb=((150, 0.75), (150, 0.75), (0, 0)), damage=((75, 0.375), (150, 0.75), (0, 0)), windup=(0.0, 0.4, 0.0), active=(0.1, 0.1, 0.0), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(125.0, NEVER, NEVER), late=(0.0, 0.5, 0.0), dash_speed=0.0, sp_cooldown=20.0, sp_time=0.0, sp_root=False, sp_core=(832, 0.4875), sp_damage=(150, 0.75), sp_light=False, span=(755.0, 755.0, 1708.0), light=(True, True, False))
ASHER = Striker('Asher', 120.0, 440.0, 1400.0, 70.0, 60.0, cooldown=(0.9, 9.5, 16.0), core_kb=((1230, 1.25), (1330, 1.75), (1260, 1.4)), player_kb=((150, 0.75), (175, 0.875), (140, 0.7)), damage=((75, 0.375), (175, 0.875), (140, 0.7)), windup=(0.0, 0.5, 0.125), active=(0.15, 0.05, 400 / 1150), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(132.5, NEVER, NEVER), late=(0.0, 0.0, 0.0), dash_speed=1150.0, sp_cooldown=40.0, sp_time=0.4, sp_root=True, sp_core=(793, 0.39), sp_damage=(100, 0.5), sp_light=False, span=(370.0, 565.0, 850.0), light=(True, False, False), walk=(False, True, False))
OCTAVIA = Striker('Octavia', 75.0, 475.0, 1100.0, 55.0, 46.0, cooldown=(0.9, 7.5, 17.0), core_kb=((1230, 1.25), (1300, 1.6), (0, 0)), player_kb=((150, 0.75), (160, 0.8), (0, 0)), damage=((75, 0.375), (160, 0.8), (0, 0)), windup=(0.0, 0.35, 0.0), active=(0.1, 0.0, 0.0), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(125.0, NEVER, NEVER), late=(0.0, 0.0, 0.0), dash_speed=0.0, sp_cooldown=35.0, sp_time=0.0, sp_root=False, sp_core=(900, 3.4), sp_damage=(60, 0.3), sp_light=False, span=(685.0, 0.0, 292.5), light=(True, False, False), walk=(False, True, False), open=(False, True, False), free=(False, False, True), sp_push=(140, 0.7))
DREKAR = Striker('Drekar', 95.0, 460.0, 1300.0, 55.0, 46.0, cooldown=(0.9, 1.0, 12.0), core_kb=((1230, 1.25), (1320, 1.7), (0, 0)), player_kb=((150, 0.75), (170, 0.85), (0, 0)), damage=((75, 0.375), (170, 0.85), (0, 0)), windup=(0.0, 0.35, 0.0), active=(0.1, 0.0, 0.0), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(125.0, NEVER, NEVER), late=(0.0, 0.0, 0.0), dash_speed=0.0, sp_cooldown=35.0, sp_time=0.25, sp_root=True, sp_core=(1400, 2.1), sp_damage=(60, 0.3), sp_light=False, span=(595.0, 0.0, 995.0), light=(True, False, False), free=(False, False, True), sp_push=(140, 0.7))
AIMI = Striker('Aimi', 100.0, 450.0, 1200.0, 55.0, 46.0, cooldown=(0.9, 8.0, 13.0), core_kb=((1230, 1.25), (1300, 1.6), (1280, 1.75)), player_kb=((150, 0.75), (160, 0.8), (185, 0.925)), damage=((75, 0.375), (160, 0.8), (185, 0.925)), windup=(0.0, 0.0, 0.5), active=(0.1, 0.0, 0.0), start=(0.0, 0.0, 0.0), reach=(0.0, 0.0, 0.0), radius=(125.0, NEVER, NEVER), late=(0.0, 0.2, 0.0), dash_speed=0.0, sp_cooldown=35.0, sp_time=0.25, sp_root=False, sp_core=(800, 0.8), sp_damage=(115, 0.575), sp_light=False, span=(1135.0, 912.0, 1347.0), light=(True, False, False))
STRIKERS = [JULIETTE, DUBU, ESTELLE, KAI, X, LUNA, RASMUS, ERA, ASHER, OCTAVIA, DREKAR, AIMI]
IDS = {s.name: i for i, s in enumerate(STRIKERS)}
FROSTFIRE = (IDS['Dubu'], IDS['Estelle'], IDS['Juliette'])
BATCH1 = ('Juliette', 'Dubu', 'Estelle', 'Kai', 'X', 'Luna')
BATCH2 = ('Rasmus', 'Era', 'Asher', 'Octavia')
BATCH3 = ('Drekar', 'Aimi')
_ALL = 'GMB'
PLAYABLE = {'Juliette': 'B', 'Estelle': _ALL, 'Dubu': _ALL, 'Kai': _ALL, 'Era': 'GM', 'X': 'B', 'Atlas': 'GM', 'Rune': 'GM', 'Drekar': _ALL, 'Asher': 'GB', 'Juno': _ALL, 'Luna': _ALL, 'Aimi': _ALL, 'Zentaro': 'B', 'Finii': 'G', 'Vyce': 'GM', 'Octavia': 'M', 'Mako': 'G', 'Rasmus': _ALL, 'Nao': 'M', 'Kazan': 'GB'}

def pool_ids(pool):
    if not pool:
        return list(range(len(STRIKERS)))
    return sorted({pool_entry(x)[0] for x in pool})

def pool_entry(x):
    if isinstance(x, str):
        name, _, roles = x.partition(':')
        i = IDS[name]
        allowed = PLAYABLE[STRIKERS[i].name]
        return (i, ''.join((r for r in allowed if r in roles.upper())) if roles else allowed)
    i = int(x)
    return (i, PLAYABLE[STRIKERS[i].name])

def lineups(pool):
    ids = pool_ids(pool)
    roles = {i: PLAYABLE[STRIKERS[i].name] for i in ids}
    for x in pool or []:
        i, r = pool_entry(x)
        roles[i] = r
    ok = lambda i, r: 'GMB'[r] in roles[i]
    out = [(g, m, b) for g in ids if ok(g, 0) for m in ids if ok(m, 1) and m != g for b in ids if ok(b, 2) and b not in (g, m)]
    if not out:
        raise ValueError(f'no line-up (goalie, midfield, brawler) can be made from {[STRIKERS[i].name for i in ids]}')
    return torch.tensor(out, dtype=torch.long)

def table(device):
    t = lambda f: torch.tensor([f(s) for s in STRIKERS], device=device, dtype=torch.float32)
    pw = lambda pairs, s: [a + b * s.power for a, b in pairs]
    out = {k: t(lambda s: getattr(s, k)) for k in ('speed', 'stagger', 'hit_r', 'walk_r', 'cooldown', 'windup', 'active', 'start', 'reach', 'radius', 'late', 'dash_speed', 'sp_cooldown', 'sp_time', 'span')}
    out.update({k: t(lambda s: pw(getattr(s, k), s)) for k in ('core_kb', 'player_kb', 'damage')})
    out.update({k: t(lambda s: getattr(s, k)[0] + getattr(s, k)[1] * s.power) for k in ('sp_core', 'sp_damage')})
    push = lambda s: s.sp_damage if s.sp_push is None else s.sp_push
    out['sp_push'] = t(lambda s: push(s)[0] + push(s)[1] * s.power)
    out.update(burst_kb=t(lambda s: C.burst_kb[0] + C.burst_kb[1] * s.power), burst_damage=t(lambda s: C.burst_damage[0] + C.burst_damage[1] * s.power))
    out['power'] = t(lambda s: s.power)
    for k in ('core_kb', 'player_kb', 'damage'):
        out[k + '_base'] = t(lambda s: [a for a, b in getattr(s, k)])
        out[k + '_ratio'] = t(lambda s: [b for a, b in getattr(s, k)])
    for k in ('sp_core', 'sp_damage'):
        out[k + '_base'], out[k + '_ratio'] = (t(lambda s: getattr(s, k)[0]), t(lambda s: getattr(s, k)[1]))
    out['sp_push_base'], out['sp_push_ratio'] = (t(lambda s: push(s)[0]), t(lambda s: push(s)[1]))
    for k, pair in (('burst_kb', C.burst_kb), ('burst_damage', C.burst_damage)):
        out[k + '_base'], out[k + '_ratio'] = (t(lambda s: pair[0]), t(lambda s: pair[1]))
    out.update({k: t(lambda s: getattr(s, k)) > 0 for k in ('sp_root', 'sp_light', 'walk', 'free', 'box', 'open')})
    out['light'] = t(lambda s: C.light if s.light is None else s.light) > 0
    out['own_light'] = t(lambda s: s.light is not None) > 0
    return out
