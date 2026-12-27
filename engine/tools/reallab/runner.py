import argparse
import json
import math
import os
import random
from pathlib import Path
import torch
from osbot import env as E
from osbot.env import Env
from osbot.model import load_policy
from osbot.strikers import FROSTFIRE, STRIKERS
from . import gameclock as time
from . import human as H
from . import lab, reflex
from .probe_util import TRACES
MATCHES = Path(os.environ.get('OSBOT_DATA', TRACES.parent / 'matches'))
REAL_SLOT = {1: 1, 2: 3, 3: 2, 4: 5, 5: 4}
SIM_SLOT = {v: k for k, v in REAL_SLOT.items()}
GAME_NAME = {'Juliette': 'FlexibleBrawler', 'Dubu': 'StalwartProtector', 'Estelle': 'TempoSniper', 'Kai': 'SpeedySkirmisher', 'X': 'HulkingBeast', 'Luna': 'ChaoticRocketeer'}
STEP = 0.1
DASH_MIN_SPEED = 1200.0
PRESS_BUFFER = float(os.environ.get('OSBOT_PRESS_BUFFER', '0'))

def limit_turn(heading, want, max_deg):
    hx, hy = heading
    n = math.hypot(hx, hy)
    if n < 1e-09:
        return list(want)
    hx, hy = (hx / n, hy / n)
    if math.hypot(want[0], want[1]) < 1e-09:
        return [hx, hy]
    ang = math.atan2(hx * want[1] - hy * want[0], hx * want[0] + hy * want[1])
    cap = math.radians(max_deg)
    ang = max(-cap, min(cap, ang))
    return [hx * math.cos(ang) - hy * math.sin(ang), hx * math.sin(ang) + hy * math.cos(ang)]
CAST_DIST = 300.0
JUGG_AIM_HOLD = True
JUGG_HOLD_MAX = 0.6
JUGG_SLOT = 2

def unit(v):
    n = math.hypot(float(v[0]), float(v[1]))
    return [float(v[0]) / n, float(v[1]) / n] if n > 1e-09 else None

def g2s(v):
    return [float(v[1]), float(v[0])]
s2g = g2s
CLOCK_CAP = 40.0
GATE_HOLD = True
GATE_SETTLE = 1.5
OIA_MIRROR = True
OIA_READ = True
OIA_ROUND_RESET = True
TRN_ROUND_RESET = False
TRN_RESET_PART1 = True
DYN_READ = dict(haste=True, power=True, cdr=True, size=True, stagger=False)
DYN_CDR_UNIT = 1.0
DYN_SIZE_BASE = 1.0
DYN_TOL = dict(haste=0.005, power=0.5, cdr=0.5, size=0.005, stagger=1.0)
DYN_HOLDERS = dict(haste=('Glass Cannon', "Knife's Edge", 'Fight or Flight', 'Egoist', 'Fire Up!', 'Berserker', 'Stacks On Stacks', 'Adrenaline Rush', 'Orb Dancer', 'Orb Replicator', 'Stagger Swagger', 'Steam Train', 'Heavy Handed', 'Quick Reflexes', 'Omega Infused Accelerator', 'Magnetized Soles', 'Slick Kicks', 'Pummelers', 'Momentum Boots'), power=('Glass Cannon', 'Prize Fighter', 'Berserker', "Knife's Edge", 'Powerhouse Pauldrons'), cdr=('Berserker', 'Inner Focus'), size=('Rampage', 'Powerhouse Pauldrons'), stagger=None)
DYN_TEAM = dict(haste=('Fire Up!', 'Orb Replicator'))
SIM_EYES = os.environ.get('OSBOT_LAB_EXACT') != '1'

def look(env, last, now):
    if last is None or now - last > 3 * E.LOOK_TIME:
        env.seen = env._read()
        env.speed = torch.zeros_like(env.seen)
        return
    env._look()
    passed = max(now - last, 0.02)
    if abs(passed - E.LOOK_TIME) > 0.2 * E.LOOK_TIME:
        env.speed = env.speed * (E.LOOK_TIME / passed)

class Runner:

    def __init__(self, bot, sample=True, team=False, lvl=2, stage=1, match=False, pool=None, human=None):
        from osbot.arenas import NAMES
        self.team, self.lvl, self.match = (team, lvl, match and team)
        if team:
            from osbot.team import TeamEnv
            from osbot.team_model import load_team
            self.env = TeamEnv(1, 'cpu', strikers=FROSTFIRE)
            pool = [n for n in pool or [] if str(n).partition(':')[0] in GAME_NAME]
            if pool:
                try:
                    self.env.use_pool(pool, share=1.0, seed=time.time_ns() % 2 ** 31)
                except ValueError:
                    pass
            if human:
                H.seat(self.env, *human, anywhere=True)
            self.net = load_team(bot, 'cpu')
            self.env.hazard_obs = self.net.reads_hazards()
            self.env.delay[:] = 0
        else:
            self.env = Env(1, 'cpu')
            self.net = load_policy(bot, 'cpu')
        self.sim = self.env.sim
        if CLOCK_CAP is not None and (not self.sim.c.time_obs_game):
            self.env.clock_cap = CLOCK_CAP
        self.sim.only('kickoff')
        self.sim.use_maps([NAMES.index(lab.MAP_NAMES[stage])])
        if self.match:
            self.env.play_matches(True, builds=True)
        self.draw_kickoff()
        if self.match:
            self.sim.new_match[:] = False
        T = self.env.team
        self.keys = [f'blue{i}' for i in range(T)] + [f'pink{i}' for i in range(T)] if team else ['blue', 'pink']
        self.names = [STRIKERS[int(k)].name for k in self.sim.who[0]] if team else ['Juliette'] * 2
        self.human = f'blue{H.SEATS[human[1]]}' if human and team else None
        self.sample = sample
        self.act, self.sp = (torch.zeros(1, len(self.keys), 3), torch.zeros(1, len(self.keys)))
        self.real_v, self.last_steer, self.jug_hold, self.want = ({}, 0.0, {}, {})
        self.t0 = self.last_touch = time.time()
        self.last_cv = None
        self.last_look = None
        self.burst_t, self.ctrl = ([-9.0] * len(self.keys), [0.0] * len(self.keys))
        self.energy_t, self.evade_end = ([-9.0] * len(self.keys), [0.0] * len(self.keys))
        self.held, self.held_log = (None, [])
        self.brawl = [0.0] * len(self.keys)
        self.charges = {}
        self.p_strike, self.strike_ok = (None, None)
        self.oia_from, self.oia_seen = ({}, {})
        self.dyn_seen, self.dyn_log, self.run_t = ({}, {}, [0.0] * len(self.keys))
        self.init_respawn()

    def init_respawn(self):
        self.dead_since = {}
        self.ko_done = []
        self.alive_snap = {}
        self.ko_start = []
        self.back = []
        self.respawn_log = []
        self.xp_log = []
        self.gone_since, self.gone_keys = (None, [])
        self.gone_done = []
        self.gone_logged = False
        self.game_respawn = None

    def dead_clock(self, key, is_dead, now):
        if not is_dead:
            t0 = self.dead_since.pop(key, None)
            if t0 is not None:
                self.ko_done.append((key, now - t0))
                self.back.append(key)
            return 0.0
        t0 = self.dead_since.setdefault(key, now)
        return max(0.05, self.sim.c.respawn - (now - t0))

    def down(self, now=None):
        now = now or time.time()
        total, out = (self.sim.c.respawn, [])
        for k, t0 in self.dead_since.items():
            if k in self.keys:
                i = self.keys.index(k)
                out.append((0 if i < len(self.keys) // 2 else 1, self.names[i], max(0.0, total - (now - t0)), total))
        return sorted(out, key=lambda d: (d[0], d[2]))

    def patience(self, now=None):
        now = now or time.time()
        return self.gone_since is not None and now - self.gone_since < self.sim.c.respawn + 6.0

    @staticmethod
    def silence(order):
        return [0.0, 0.0, 0, order[3], order[4], 0.0]

    def set_respawn(self):
        t = float(self.sim.c.respawn)
        got = lab.lua(''.join((f"do local b = LABX.bots['{k}']; if b and b.controller:IsValid() then\n                pcall(function() b.controller.RespawnTimeSeconds = {t} end) end end\n                " for k in self.keys)) + 'local out = {}; for k, b in pairs(LABX.bots) do pcall(function() out[#out + 1] = tostring(b.controller.RespawnTimeSeconds) end) end; ' + "return table.concat(out, ',')")
        self.game_respawn = str(got)
        return self.game_respawn

    def draw_kickoff(self):
        self.sim.reset(torch.ones(1, dtype=torch.bool))
        if self.team and (not self.match):
            from osbot.levels import FIRST, STEP as LSTEP
            self.sim.levels = True
            self.sim.s['xp'][:] = 0.0 if self.lvl <= 1 else FIRST + LSTEP * (self.lvl - 2)
            self.sim.apply_levels()
        self.kick = [s2g(p) for p in self.sim.s['pos'][0].tolist()]
        self.core0 = s2g(self.sim.s['core'][0].tolist())

    def setup(self):
        lab.lua("LABX.pupStop(); LABX.removeBots(); return LABX.ensureCore(LABX.ctx()) and 'ok'")
        lab.lua(f"LABX.me = {(json.dumps(self.human) if self.human else 'nil')}; LABX.holding = nil; return 'ok'")
        if self.human:
            self.take_seat()
        T = len(self.keys) // 2
        spawn = '; '.join((f"LABX.spawnBot('{k}', '{GAME_NAME[n]}', {p[0]:.0f}, {p[1]:.0f}, {1 + i // T})" for i, (k, n, p) in enumerate(zip(self.keys, self.names, self.kick)) if k != self.human))
        lab.lua(spawn + "; return 'ok'")
        time.sleep(1.5)
        points = 600 + (0 if self.lvl <= 1 else 100 + 350 * (self.lvl - 2))
        lab.lua(''.join((f"do local a = LABX.bot('{k}'); if a then local ps = a.PlayerState; local old = ps:GetCharacterLevel();\n                ps.Level = {points}; if ps:GetCharacterLevel() ~= old then ps:OnRep_Level(old) end end end\n                " for k in self.keys)) + "return 'ok'")
        self.set_respawn()
        if OIA_READ:
            lab.lua("LABX.OIA_READ = true; return 'ok'")
        self.reset()

    def take_seat(self, timeout=15.0):
        name, t0, got = (self.names[self.keys.index(self.human)], time.time(), '')
        while time.time() - t0 < timeout:
            got = str(lab.lua(f"return LABX.choose('{GAME_NAME[name]}')"))
            if got.startswith('ready'):
                if got.split()[1] != '1':
                    raise RuntimeError(f"the local player is on the game's team {got.split()[1]}, not blue (1)")
                return got
            time.sleep(0.5)
        raise RuntimeError(f'the local player did not become {name}: {got}')

    def human_cast(self, before, after, orders, cast):
        me = lambda st: next((c for c in st.get('chars', []) if c.get('key') == self.human), {})
        a, b = (me(before), me(after))
        slot = H.cast_slot(a.get('cd'), b.get('cd'))
        if not slot:
            return 0
        m, p = (after.get('mouse'), b.get('p') or [0.0, 0.0])
        d = [m[0] - p[0], m[1] - p[1]] if m else [0.0, 0.0]
        far = math.hypot(*d)
        yaw = math.radians(float(b.get('yaw') or 0.0))
        aim = unit(d) or [math.cos(yaw), math.sin(yaw)]
        orders[self.human] = [0.0, 0.0, slot, aim[0], aim[1], far if far > 1 else CAST_DIST]
        cast[self.human] = True
        return slot

    @staticmethod
    def reset_problems(line):
        bad, parts = ([], {})
        for part in str(line).split(' | '):
            kind, _, rest = part.partition(' ')
            parts[kind] = rest
        bars = parts.get('barriers', '')
        if not bars or bars.startswith('0 pieces'):
            bad.append('no barrier pieces')
        for p in bars.split(': ', 1)[1].split(', ') if ': ' in bars else []:
            if p.strip() and (not (p.split(' ') + [''])[1].startswith('0cv')):
                bad.append(f'barrier {p}')
        gates = parts.get('gates', '')
        for g in gates.split(': ', 1)[1].split(', ') if ': ' in gates else []:
            if not g.endswith(' shut cv'):
                bad.append(f'gate {g}')
        for kind in ('pads', 'kozones'):
            if kind in parts and 'on' in parts[kind].split(': ', 1)[-1].split(', '):
                bad.append(f'{kind} {parts[kind]}')
        if 'sonic on' in parts.get('wells', ''):
            bad.append(f"wells {parts['wells']}")
        for kind in ('UNFILTERED', 'FAILED'):
            if kind in parts:
                bad.append(f'{kind} {parts[kind]}')
        return bad

    def reset(self, new_set=None):
        carry = new_set is False
        if carry:
            self.held_at = getattr(self, 'goal_at', None) or time.time()
        else:
            self.held_at, self.charges = (None, {})
            lab.lua("LABX.cds = nil; return 'ok'")
        self.draw_kickoff()
        if reflex.REACT and self.team:
            if getattr(self, 'reflex', None) is None:
                self.reflex = reflex.Reflex(self.keys, reflex.MS or self.sim.c.react_ms)
            self.reflex.new_round()
            self.env.delay = torch.tensor([self.reflex.delays(self.sim.c.dt, self.sim.c.ticks_per_action)])
            self.env.ticks = torch.full((1, len(self.keys)), self.sim.c.ticks_per_action * self.env.hist.shape[2])
        self.revived = str(lab.lua('return LABX.reviveBots()'))
        now = time.time()
        still = self.revived.split('still out ', 1)[1].split(',') if 'still out ' in self.revived else []
        for k in [k for k in self.dead_since if k not in still] if self.revived.startswith('revived') else []:
            self.ko_done.append((k, now - self.dead_since.pop(k)))
            if k in self.back:
                self.back.remove(k)
        lab.lua('return LABX.roundReset(1)')
        part1 = time.time()
        spots = ', '.join((f'{k} = {{{p[0]:.1f}, {p[1]:.1f}}}' for k, p in zip(self.keys, self.kick)))
        lab.lua(f"local c = LABX.ctx()\n            for k, p in pairs({{{spots}}}) do\n                local a = LABX.bot(k)\n                if a then\n                    LABX.place(a, p[1], p[2]); LABX.heal(a)\n                    {('' if carry else 'LABX.resetCooldowns(a)')}\n                    {(f'LABX.setEnergy(a, {self.sim.c.energy_start:g})' if new_set else '')}\n                end\n            end\n            local core = LABX.ensureCore(c)\n            LABX.place(core, {self.core0[0]:.1f}, {self.core0[1]:.1f}); LABX.setVelocity(core, 0, 0)\n            for _, a in ipairs(LABX.characters(c)) do if LABX.keyOf(a) == 'player' then LABX.place(a, -820, 0) end end\n            return 'ok'")
        if self.human:
            me = self.keys.index(self.human)
            (hx, hy), body = (self.kick[me], float(self.sim.p['walk_r'][0, me]))
            lab.lua(f'return LABX.holdMe({hx:.1f}, {hy:.1f}, {self.core0[0]:.1f}, {self.core0[1]:.1f}, {body:.1f})')
        lab.lua('return LABX.orbsClear()')
        if OIA_READ:
            lab.lua("LABX.OIA_READ = true; return 'ok'")
        if OIA_ROUND_RESET:
            self.oia_reset = [str(lab.lua('return LABX.oiaRoundReset(1)'))]
        if TRN_ROUND_RESET or TRN_RESET_PART1:
            self.trn_reset = [str(lab.lua('return LABX.trnRoundReset(1)'))]
        time.sleep(max(0.0, 0.2 - (time.time() - part1)))
        self.bar_reset = str(lab.lua('return LABX.roundReset(2)'))
        if OIA_ROUND_RESET:
            self.oia_reset.append(str(lab.lua('return LABX.oiaRoundReset(2)')))
            self.bar_reset += f" | oia reset {'/'.join(self.oia_reset)}"
        if TRN_ROUND_RESET:
            self.trn_reset.append(str(lab.lua('return LABX.trnRoundReset(2)')))
        if TRN_ROUND_RESET or TRN_RESET_PART1:
            self.bar_reset += f" | trn reset {' / '.join(self.trn_reset)}"
        self.reset_bad = self.reset_problems(self.bar_reset)
        if any((b.startswith('barrier') for b in self.reset_bad)):
            time.sleep(0.3)
            lab.lua('return LABX.roundReset(1)')
            part1 = time.time()
            time.sleep(0.2)
            self.bar_reset = 'retried: ' + str(lab.lua('return LABX.roundReset(2)'))
            self.reset_bad = self.reset_problems(self.bar_reset.split('retried: ', 1)[1])
        if GATE_HOLD:
            held = 0
            while True:
                v = lab.lua('return LABX.gateHold()')
                held += int(v) if str(v).isdigit() else 0
                if time.time() - part1 >= GATE_SETTLE:
                    break
                time.sleep(0.1)
            self.gates_held = held
            self.bar_reset += f' | gate closes held {held}'
        self.start_clocks()

    def start_clocks(self):
        self.orb_t, self.orb_last, self.orbs_seen = (self.sim.c.orb_first[0], time.time(), set())
        self.env.hist.zero_()
        P = len(self.keys)
        self.act, self.sp = (torch.zeros(1, P, 3), torch.zeros(1, P))
        self.jug_hold = {}
        if self.team:
            self.env.cast_t[:] = 99
        self.t0 = self.last_touch = time.time()
        self.last_cv = None
        self.last_look = None
        self.burst_t, self.ctrl = ([-9.0] * len(self.keys), [0.0] * len(self.keys))
        self.energy_t, self.evade_end = ([-9.0] * len(self.keys), [0.0] * len(self.keys))
        self.held, self.held_log = (None, [])
        self.brawl = [0.0] * len(self.keys)
        if getattr(self, 'held_at', None):
            now = time.time()
            for q in self.charges.values():
                q[1] = q[1] and q[1] + now - self.held_at
            self.held_at = now
        else:
            self.charges = {}
        self.oia_from = {k: self.t0 for k in self.keys}
        self.run_t = [0.0] * len(self.keys)

    def oia_mirror(self, st, chars, now):
        from osbot.rules import OIA_LOSS, OIA_MAX, OIA_SPEED
        sim = self.sim
        if not getattr(sim, 'builds', False) or not hasattr(sim, 'dyn'):
            return False
        held = sim.has('Omega Infused Accelerator')[0]
        if not bool(held.any()):
            return False
        s, d, game = (sim.s, sim.dyn, st.get('oia') or {} if OIA_READ else {})
        changed = False
        for i, k in enumerate(self.keys):
            if not bool(held[i]):
                continue
            if chars[k].get('dead'):
                self.oia_from[k], n = (None, 0.0)
            else:
                if self.oia_from.get(k) is None:
                    self.oia_from[k] = now
                n = float(game[k]) if k in game else float(min(OIA_MAX, math.floor(now - self.oia_from[k])))
            if self.oia_seen.get(k) == n:
                continue
            self.oia_seen[k], changed = (n, True)
            s['oia_t'][0, i] = n
            d['haste'][0, i] = OIA_SPEED * n
            if 'stagger_flat' in d:
                if float(s['oia_unit'][0, i]) <= 0:
                    s['oia_unit'][0, i] = OIA_LOSS * (sim.p['stagger'][0, i] + d['stagger_flat'][0, i])
                d['stagger_flat'][0, i] = s['oia_unit'][0, i] * n
            else:
                d['stagger_share'][0, i] = -OIA_LOSS * n
        return changed
    DYN_KEY = dict(haste='haste', power='pw', cdr='ah', size='sz', stagger='maxdmg')

    def dyn_holds(self, channel):
        from osbot.build import G, POOL
        sim, P = (self.sim, len(self.keys))
        names = DYN_HOLDERS.get(channel)
        if names is None:
            return torch.ones(P, dtype=torch.bool)
        held = sim.held[0] if getattr(sim, 'held', None) is not None else torch.zeros(P, len(POOL), dtype=torch.bool)
        gear = sim.gear[0] if getattr(sim, 'gear', None) is not None else torch.full((P,), -1)
        own = lambda n: held[:, POOL.index(n)] if n in POOL else gear == G[n] if n in G else torch.zeros(P, dtype=torch.bool)
        out = torch.zeros(P, dtype=torch.bool)
        for n in names:
            out = out | own(n)
        for n in DYN_TEAM.get(channel, ()):
            mine = own(n)
            for t in sim.tm.unique().tolist():
                side = sim.tm == t
                if bool((mine & side).any()):
                    out = out | side
        return out

    def dyn_static(self):
        sim, m, d, p = (self.sim, self.sim.mods, self.sim.dyn, self.sim.p)
        z = lambda k: d[k][0] if torch.is_tensor(d.get(k)) else torch.zeros(len(self.keys))
        stag = p['stagger'][0]
        out = dict(haste=sim.haste[0] - z('haste'), power=p['power'][0] - z('power'), cdr=m['cdr'][0] + m['cdr_per_100_stagger'][0] * stag / 100, size=m['size'][0])
        base = (stag - m['stagger'][0] + z('stagger_flat')) / (1 + z('stagger_share'))
        out['stagger'] = base + m['stagger'][0]
        out['_base_stagger'] = base
        return out

    def dyn_mirror(self, chars, now):
        sim = self.sim
        if not getattr(sim, 'builds', False) or not hasattr(sim, 'dyn') or (not hasattr(sim, 'mods')):
            return False
        if getattr(sim, 'has_era', False):
            return False
        on = [c for c, v in DYN_READ.items() if v]
        if not on:
            return False
        static, d, P = (self.dyn_static(), sim.dyn, len(self.keys))
        haste_map = self.haste_map()
        changed = False
        for ch in on:
            holds = self.dyn_holds(ch)
            for i, k in enumerate(self.keys):
                v = chars[k].get(self.DYN_KEY[ch])
                if v is None or chars[k].get('dead'):
                    continue
                v = float(v)
                if ch == 'cdr':
                    v *= DYN_CDR_UNIT
                elif ch == 'size':
                    v -= DYN_SIZE_BASE
                res = float(static[ch][i]) - v if ch == 'stagger' else v - float(static[ch][i])
                log = self.dyn_log.setdefault((k, ch), dict(n=0, lo=res, hi=res, held=bool(holds[i])))
                log['n'] += 1
                log['lo'], log['hi'] = (min(log['lo'], res), max(log['hi'], res))
                if not bool(holds[i]):
                    continue
                if ch == 'haste' and (haste_map or now < self.run_t[i]):
                    continue
                if ch == 'size' and self.names[i] == 'X' and (now < self.brawl[i]):
                    continue
                if abs(self.dyn_now(ch, i, static) - res) < DYN_TOL[ch]:
                    continue
                self.dyn_seen[k, ch], changed = (res, True)
                if ch == 'haste':
                    d['haste'][0, i] = res
                elif ch == 'power':
                    d['power'][0, i] = res
                elif ch == 'cdr':
                    d['cdr'][0, i] = res
                elif ch == 'size':
                    if not torch.is_tensor(d.get('size_extra')):
                        d['size_extra'] = torch.zeros(1, P)
                    d['size_extra'][0, i] = res - (float(d['size'][0, i]) if torch.is_tensor(d.get('size')) else 0.0)
                elif 'stagger_flat' in d:
                    d['stagger_flat'][0, i] = res
                    d['stagger_share'][0, i] = 0.0
                else:
                    d['stagger_share'][0, i] = -res / max(float(static['_base_stagger'][i]), 1.0)
        return changed

    def dyn_now(self, ch, i, static):
        d = self.sim.dyn
        g = lambda k: float(d[k][0, i]) if torch.is_tensor(d.get(k)) else 0.0
        if ch == 'size':
            return g('size') + g('size_extra')
        if ch == 'stagger':
            return float(static['stagger'][i]) - float(self.sim.p['stagger'][0, i])
        return g(ch)

    def haste_map(self):
        cached = getattr(self, '_haste_map', None)
        mp = int(self.sim.s['map'][0])
        if cached is None or cached[0] != mp:
            from osbot import gimmicks as G
            par = self.sim.gim.par[mp]
            on = bool(((par[..., G.P_HASTE] > 0) | (par[..., G.P_LINGER] > 0)).any()) if par.numel() else False
            self._haste_map = cached = (mp, on)
        return cached[1]

    def dyn_summary(self, reset=True):
        if not self.dyn_log:
            return ''
        parts = []
        for (k, ch), v in sorted(self.dyn_log.items()):
            if abs(v['lo']) < DYN_TOL[ch] and abs(v['hi']) < DYN_TOL[ch]:
                continue
            parts.append(f"{k}{('*' if v['held'] else '')} {ch} {v['lo']:+.3g}..{v['hi']:+.3g}")
        if reset:
            self.dyn_log = {}
        return '; '.join(parts) or 'all residuals ~0'

    def read(self, st):
        s, c, sim = (self.sim.s, self.sim.c, self.sim)
        chars = {ch.get('key'): ch for ch in st['chars']}
        now = time.time()
        if not st.get('core'):
            return False
        miss = [k for k in self.keys if k not in chars]
        if miss:
            if self.gone_since is None:
                self.gone_since, self.gone_keys = (now, miss)
            return False
        if self.gone_since is not None:
            self.gone_done.append((self.gone_keys, now - self.gone_since))
            self.gone_since = None
        P = len(self.keys)
        pos, vel = (torch.zeros(1, P, 2), torch.zeros(1, P, 2))
        if self.team and sim.levels:
            xp = torch.tensor([[max(0.0, float(chars[k].get('lp') or 600) - 600.0) for k in self.keys]])
            if (xp - s['xp']).abs().max() > 0.001:
                for i, gain in enumerate((xp - s['xp'])[0].tolist()):
                    if gain >= 1:
                        self.xp_log.append((self.keys[i], gain, float(xp[0, i]) + 600))
                s['xp'][:] = xp
                sim.apply_stats(heal=False) if sim.builds else sim.apply_levels(heal=False)
        if OIA_MIRROR and self.team and self.oia_mirror(st, chars, now):
            sim.apply_stats(heal=False)
        if self.team and self.dyn_mirror(chars, now):
            sim.apply_stats(heal=False)
        for i, k in enumerate(self.keys):
            ch = chars[k]
            pos[0, i], vel[0, i] = (torch.tensor(g2s(ch['p'])), torch.tensor(g2s(ch['v'])))
            self.real_v[i] = list(ch['v'][:2])
            s['stagger'][0, i] = sim.p['stagger'][0, i] * max(0.0, 1 - ch.get('dmg', 0) / max(ch.get('maxdmg', 1), 1))
            s['staggered'][0, i] = bool(ch.get('stag'))
            s['energy'][0, i] = ch.get('en', 0)
            s['stun'][0, i] = 0.1 if ch.get('stun') or ch.get('kbt', 0) > 0 else 0.0
            if ch.get('dead') and k not in self.dead_since:
                self.ko_start.append((k, self.alive_snap.get(k)))
            elif not ch.get('dead'):
                self.alive_snap[k] = dict(p=[round(v) for v in ch['p'][:2]], v=[round(v) for v in ch['v'][:2]], stag=round(1 - ch.get('dmg', 0) / max(ch.get('maxdmg', 1), 1), 2), staggered=bool(ch.get('stag')), kb=bool(ch.get('kbt', 0) > 0), t=now)
            s['dead'][0, i] = self.dead_clock(k, bool(ch.get('dead')), now)
            if float(s['dead'][0, i]) > 0:
                pos[0, i] = sim.arena.respawns[int(s['map'][0]), int(sim.tm[i]), 0]
            if 'slow' in s:
                s['slow'][0, i] = 0.1 if ch.get('slow', 1) > 1.001 else 0.0
            if k in self.back:
                self.back.remove(k)
                home = s2g(sim.arena.respawns[int(s['map'][0]), int(sim.tm[i]), 0].tolist())
                self.respawn_log.append((k, [round(v) for v in ch['p'][:2]], [round(v) for v in home]))
                lab.lua(f"local a = LABX.bot('{k}'); if a then LABX.place(a, {home[0]:.1f}, {home[1]:.1f}) end")
                if TRN_ROUND_RESET:
                    self.trn_respawn = str(lab.lua('return LABX.trnRoundReset(3)'))
                pos[0, i] = torch.tensor(g2s(home))
            cd = ch.get('cd') or [0] * 5
            s['cd'][0, i] = torch.tensor([cd[0], cd[2], cd[1]])
            s['sp_cd'][0, i] = cd[3]
            for j in (1, 2):
                if float(self.act[0, i, j]) > 0:
                    s['cd'][0, i, j] = max(float(s['cd'][0, i, j]), float(sim.p['cooldown'][0, i, j]))
            for j, name in ((1, 'Primetime'), (2, 'Twin Drive')):
                if not bool(sim.has(name)[0, i]):
                    continue
                q = self.charges.setdefault((i, j), [2, 0.0])
                now_t = time.time()
                while q[0] < 2 and q[1] and (now_t >= q[1]):
                    q[0] += 1
                    q[1] = q[1] + float(sim.p['cooldown'][0, i, j]) if q[0] < 2 else 0.0
                if q[0] == 0:
                    s['cd'][0, i, j] = max(float(s['cd'][0, i, j]), q[1] - now_t)
                if 'chg' + str(j) in s:
                    s['chg' + str(j)][0, i] = 1.0 if q[0] >= 2 else 0.0
                    s['chgt' + str(j)][0, i] = max(0.0, q[1] - now_t) if q[1] else 0.0
            if 'x_brawl' in s:
                s['x_brawl'][0, i] = max(0.0, self.brawl[i] - time.time())
                s['x_cd'][0, i] = cd[0]
            s['energy_cd'][0, i] = float(cd[4])
            s['immune'][0, i] = 0
            s['ec'][0, i], s['evade'][0, i] = self.energy_state(i, now)
            busy = s['stun'][0, i] > 0 or s['dead'][0, i] > 0
            s['act'][0, i] = 0 if busy else self.act[0, i]
            s['sp'][0, i] = 0 if busy else self.sp[0, i]
        core, cv = (torch.tensor([g2s(st['core']['p'])]), torch.tensor([g2s(st['core']['v'])]))
        now = time.time()
        if self.last_cv is not None and (cv - self.last_cv).norm() > 150:
            self.last_touch = now
            self.ctrl = [0.0] * P
            if self.held:
                k0, t0 = self.held
                self.held_log.append((k0, st['core'].get('last') == k0, now - t0))
                self.held = None
        self.last_cv = cv
        last = st['core'].get('last')
        for i, k in enumerate(self.keys):
            if now - self.burst_t[i] < 0.5 and last == k and (float(cv.norm()) < 30) and (self.ctrl[i] <= now):
                self.ctrl = [0.0] * P
                self.ctrl[i] = self.burst_t[i] + c.control_time
                self.burst_t[i] = -9.0
                self.held = (k, now)
            s['control'][0, i] = max(0.0, self.ctrl[i] - now)
        if self.held and max(self.ctrl) <= now:
            self.held_log.append((self.held[0], False, now - self.held[1]))
            self.held = None
        s['pos'][:], s['core'][:], s['cv'][:] = (pos, core, cv)
        bar = st.get('bar') or {}
        if bar:
            for t in range(2):
                state = bar.get(f't{t + 1}', 0)
                s['barrier'][0, t] = state < 2
            sim._sync_pieces()
            for t in range(2):
                s['fall'][0, t] = 0.5 if bar.get(f't{t + 1}', 0) == 1 else 0.0
        self.gimmicks(st)
        self.things(st)
        self.orb_wave(st)
        s['idle'][:] = min(time.time() - self.last_touch, 10.0)
        s['time'][:] = time.time() - self.t0
        if SIM_EYES:
            seen_at = time.time()
            look(self.env, self.last_look, seen_at)
            self.last_look = seen_at
        else:
            self.env.seen = self.env._own(sim._seen_by_each(pos, core))
            self.env.speed = self.env._own(sim._seen_by_each(vel, cv))
        return True

    def gimmicks(self, st):
        gim = st.get('gim')
        if not gim:
            return
        from osbot import gimmicks as G
        sim = self.sim
        s, mp = (sim.s, int(sim.s['map'][0]))
        m = G.DATA[mp]
        acts = [g['actor'] for g in m['gimmicks'] if g['cls'] in ('GTV_TemporarySplitGateSpeedZone_C', 'KOV_Box_Dynamic_C', 'GTV_ActivationPad_C', 'GTV_SummerSplashBlast_C') or g['cls'].startswith(('GTV_TwoWayConveyer', 'GTV_UnstableAnomaly', 'Terrain_Map_Drum')) or (g['cls'] == 'TeleportVolume_C' and any((g['actor'] in pr for pr in G.PAIRS)))]
        kind, par = (sim.gim.kind[mp].tolist(), sim.gim.par[mp])
        by = {r['n']: r for r in gim}
        seen = getattr(self, 'gim_t', None)
        if seen is None:
            seen = self.gim_t = {}
        now = time.time()
        for gi, name in enumerate(acts[:len(kind)]):
            r = by.get(name)
            if r is None:
                continue
            k = kind[gi]
            en, rem = (r.get('en'), r.get('rem'))
            if k in (G.WELL, G.GATE, G.TELEPORT):
                if en is None:
                    continue
                s['g_on'][0, gi] = bool(en)
                s['g_cd'][0, gi] = max(0.0, float(rem)) if rem is not None and (not en) else 0.0
            elif k == G.PAD:
                if en is None and r.get('cd') is None:
                    continue
                s['g_on'][0, gi] = bool(en if en is not None else True) and (not r.get('cd', False))
                if rem is not None:
                    s['g_cd'][0, gi] = max(0.0, float(rem))
                s['g_wait'][0, gi] = float(par[gi, G.P_DELAY]) if r.get('act') else 0.0
            elif k == G.DRUM:
                if r.get('cd') is None:
                    continue
                rest = bool(r['cd'])
                t0 = seen.setdefault(gi, now) if rest else seen.pop(gi, None)
                s['g_on'][0, gi] = not rest
                s['g_cd'][0, gi] = max(0.0, float(par[gi, G.P_RECHARGE]) - (now - t0)) if rest else 0.0
            elif k == G.BLAST:
                if en is None:
                    continue
                t0 = seen.setdefault(('b', gi), now) if en else seen.pop(('b', gi), None)
                s['g_on'][0, gi] = bool(en)
                s['g_live'][0, gi] = max(0.01, float(par[gi, G.P_LIVE]) - (now - t0)) if en else 0.0

    def cast_dist(self, i, ab, act):
        from osbot import kits
        n = float(act[3]) if act.shape[-1] > 3 else 3.0
        name = self.names[i]
        if name == 'Estelle' and ab == 3:
            top = self.sim.k('warp_max', kits.WARP_MAX)
            top = float(top[0, i, 0]) if torch.is_tensor(top) else top
            return kits.WARP_MIN + (top - kits.WARP_MIN) * (n + 1) / 4
        if name == 'Luna' and ab == 5:
            return kits.ROCKET_MIN + (kits.ROCKET_MAX - kits.ROCKET_MIN) * n / 3
        return CAST_DIST

    def things(self, st):
        from osbot import kits
        s = self.sim.s
        for f in ('flyt', 'flyv', 'pilt'):
            s[f][:] = 0.0
        th = st.get('th')
        if not th:
            return
        life = {'log': kits.LOG_LIFE, 'block': kits.BLOCK_LIFE, 'thorn': kits.THORN_LIFE, 'shot': 1.0, 'pillar': kits.PILLAR_LIFE, 'blast': kits.BLAST_LIFE, 'bigblast': kits.BIG_LIFE, 'missile': kits.MISSILE_LIFE, 'rocket': kits.ROCKET_TIME}
        first = {'log': (0, 1), 'block': (1, 6), 'thorn': (0, 7), 'shot': (7, 8), 'pillar': (0, kits.PILLARS), 'blast': (0, kits.BIG), 'bigblast': (kits.BIG, kits.BIG + 1), 'missile': (kits.MISSILE_SLOT, kits.MISSILE_SLOT + 1), 'rocket': (kits.ROCKET_SLOT, kits.ROCKET_SLOT + 1)}
        used = {}
        for t in sorted(th, key=lambda t: t.get('age', 0)):
            if t.get('o') not in self.keys:
                continue
            i, kind = (self.keys.index(t['o']), t['k'])
            lo, hi = first[kind]
            j = used.get((i, kind == 'pillar'), {}).get(kind, lo)
            if j >= hi:
                continue
            used.setdefault((i, kind == 'pillar'), {})[kind] = j + 1
            at = torch.tensor(g2s(t['p']))
            left = max(0.01, life[kind] - float(t.get('age', 0)))
            if kind == 'pillar':
                s['pil'][0, i, j], s['pilt'][0, i, j] = (at, left)
                continue
            v = torch.tensor(g2s(t['v']))
            speed = float(v.norm())
            if speed > 1:
                d = v / speed
            else:
                yaw = math.radians(float(t.get('yaw', 0)))
                d = torch.tensor(g2s([math.cos(yaw), math.sin(yaw)]))
            s['fly'][0, i, j], s['flyd'][0, i, j], s['flyv'][0, i, j], s['flyt'][0, i, j] = (at, d, speed, left)

    def orb_wave(self, st):
        s, c, sim = (self.sim.s, self.sim.c, self.sim)
        if not self.team:
            s['orb'][:] = False
            return
        alive = set((int(i) for i in st.get('orbs') or []))
        for i in self.orbs_seen - alive:
            self.orbs_taken = getattr(self, 'orbs_taken', 0) + 1
        self.orbs_seen = alive
        s['orb'][0] = torch.tensor([i in alive for i in range(6)])
        now = time.time()
        self.orb_t -= now - self.orb_last
        self.orb_last = now
        if self.orb_t > 0:
            return
        self.orb_t = c.orb_every[0]
        mp = int(s['map'][0])
        kind, pads = (sim.arena.pad_kind[mp].tolist(), sim.arena.pads[mp].tolist())
        new = []
        for g in (1, 2):
            mine = [i for i in range(6) if kind[i] == g]
            if mine and (not any((i in alive for i in mine))):
                new.append(random.choice(mine))
        free = [i for i in range(6) if kind[i] == 0 and i not in alive]
        random.shuffle(free)
        new += free[:int(sim.arena.per_wave[mp])]
        for i in new:
            x, y = s2g(pads[i])
            if lab.lua(f'return LABX.orbSpawn({i}, {x:.1f}, {y:.1f})'):
                alive.add(i)
        self.orbs_seen = alive
        s['orb'][0] = torch.tensor([i in alive for i in range(6)])

    @torch.no_grad()
    def decide(self):
        if self.team and self.env.hazard_obs:
            self.dash_heading()
        self.waits_in_mirror()
        o, m = (self.env.obs(), self.env.masks())
        if self.team:
            kind = self.env.kind.expand(1, -1)
            if self.net.actor.rule_by is not None or self.net.actor.habit is not None:
                x = self.net.act(o, m, kind, greedy=not self.sample)[0]
                lps = self.net.logps(o, m, kind, ab=x[..., 2])
            else:
                lps = self.net.logps(o, m, kind)
                gumbel = lambda lp: lp - torch.log(-torch.log(torch.rand_like(lp).clamp(1e-09, 1 - 1e-07)))
                a = torch.stack([lp.argmax(-1) if not self.sample else gumbel(lp).argmax(-1) for lp in lps], -1)
                aimed, warps = self.net.parts(a, kind)
                x = torch.stack([a[..., 0], a[..., 1] * aimed, a[..., 2], torch.where(warps, a[..., 3], 3)], -1)
            self.p_strike, self.strike_ok = (lps[2][0, :, 1].exp().tolist(), m[0, :, 1].tolist())
        else:
            x = self.net.act(o, m, greedy=not self.sample)[0]
        parts = self.env.hist.shape[-1]
        full = torch.cat([x, torch.full_like(x[..., :1], 3)], -1)[..., :parts]
        self.env.hist = torch.stack([full, self.env.hist[:, :, 0]], 2)
        w = self.env._world(x)
        orders = {}
        for i, k in enumerate(self.keys):
            mv, aim, ab = w[0, i].tolist()[:3]
            side = self.sim.side[i]
            md = s2g((self.sim.move_dirs[mv] * side).tolist())
            ad = s2g((self.sim.aim_dirs[aim] * side).tolist())
            orders[k] = [md[0], md[1], REAL_SLOT.get(ab, 0), ad[0], ad[1], self.cast_dist(i, ab, w[0, i])]
        for i, k in enumerate(self.keys):
            if float(self.sim.s['dead'][0, i]) > 0:
                orders[k] = self.silence(orders[k])
        if self.human:
            i = self.keys.index(self.human)
            orders[self.human] = self.silence(orders[self.human])
            self.env.hist[0, i, 0, 1:3] = 0
        self.press_again(orders)
        self.steer_dashes(orders)
        return (orders, x[0].tolist())

    def waits_in_mirror(self):
        rx = getattr(self, 'reflex', None)
        if rx is not None and self.sim.c.press_buffer > 0:
            self.sim._press_queue()
            self.sim.s['q_ab'] = torch.tensor([[SIM_SLOT.get(int(rx.wait[k][1][0]), 0) if k in rx.wait else 0 for k in self.keys]])

    def steer_dashes(self, orders):
        from osbot import kits
        now = time.time()
        dt = min(max(now - self.last_steer, 0.02), 0.25) if self.last_steer else STEP
        self.last_steer = now
        hold = getattr(self, 'jug_hold', None)
        if hold is None:
            hold = self.jug_hold = {}
        self.want = {k: list(o[:2]) for k, o in orders.items()}
        sim = getattr(self, 'sim', None)
        for i, k in enumerate(self.keys):
            if self.names[i] != 'Luna' or k not in orders:
                continue
            v = self.real_v.get(i)
            fast = v is not None and math.hypot(v[0], v[1]) >= DASH_MIN_SPEED
            if JUGG_AIM_HOLD:
                out = sim is not None and (float(sim.s['dead'][0, i]) > 0 or float(sim.s['stun'][0, i]) > 0)
                h = hold.get(i)
                if int(orders[k][2]) == JUGG_SLOT and (not out):
                    hold[i] = h = dict(aim=unit(orders[k][3:5]), t=now, seen=False, pending=True)
                elif h is not None:
                    if fast:
                        h['seen'] = True
                    if out or h['seen'] or now - h['t'] > JUGG_HOLD_MAX or (not h['pending'] and float(self.act[0, i, 2]) <= 0):
                        del hold[i]
                        h = None
                if h is not None and (not h['seen']) and (h['aim'] is not None):
                    orders[k][0], orders[k][1] = h['aim']
                    continue
            if v is None or float(self.act[0, i, 2]) <= 0 or (not fast):
                continue
            orders[k][0], orders[k][1] = limit_turn(v, orders[k][:2], kits.JUG_TURN * dt)

    def energy_state(self, i, now):
        c = self.sim.c
        return (max(0.0, float(c.energy_lock) - (now - self.energy_t[i])), max(0.0, self.evade_end[i] - now))

    def press_again(self, orders):
        if PRESS_BUFFER <= 0 or getattr(self, 'reflex', None) is not None:
            return
        now, wait = (time.time(), self.__dict__.setdefault('waiting', {}))
        for i, k in enumerate(self.keys):
            w = wait.get(k)
            if w is None:
                continue
            if orders[k][2] > 0 or now - w[0] >= PRESS_BUFFER or float(self.sim.s['dead'][0, i]) > 0:
                del wait[k]
            else:
                orders[k] = [*orders[k][:2], *w[1]]

    def keep_waiting(self, orders, cast):
        if PRESS_BUFFER <= 0 or getattr(self, 'reflex', None) is not None:
            return
        now, wait = (time.time(), self.__dict__.setdefault('waiting', {}))
        for k in self.keys:
            if orders[k][2] > 0:
                if str(cast.get(k)) == 'True':
                    wait.pop(k, None)
                elif k not in wait:
                    wait[k] = (now, list(orders[k][2:]))

    def forget_refused(self, orders, cast):
        if not hasattr(self.env, 'hist') or getattr(self, 'reflex', None) is not None:
            return
        h = self.env.hist
        for i, k in enumerate(self.keys):
            if k in self.__dict__.get('waiting', {}):
                continue
            if int(h[0, i, 0, 2]) > 0 and (orders[k][2] <= 0 or str(cast.get(k)) != 'True'):
                h[0, i, 0, 1], h[0, i, 0, 2] = (0, 0)
                if h.shape[-1] > 3:
                    h[0, i, 0, 3] = 3

    def aimed(self, i, slot, order):
        s, d = (self.sim.s, unit(g2s(order[3:5])))
        if d is None:
            return
        d = torch.tensor(d)
        if slot in (1, 3, 2):
            j = (1, 3, 2).index(slot)
            s['adir'][0, i, j] = d
            s['hit_opp'][0, i, j] = False
            s['hit_core'][0, i, j] = False
        elif slot == 4:
            s['sdir'][0, i] = d

    def dash_heading(self):
        s = self.sim.s
        for i, k in enumerate(self.keys):
            v = self.real_v.get(i)
            if v is not None and float(self.act[0, i, 2]) > 0 and (math.hypot(*map(float, v[:2])) > DASH_MIN_SPEED):
                s['adir'][0, i, 2] = torch.tensor(unit(g2s(v[:2])))

    def landed(self, orders, cast):
        sim = self.sim
        self.keep_waiting(orders, cast)
        self.forget_refused(orders, cast)
        self.act, self.sp = ((self.act - STEP).clamp(min=0), (self.sp - STEP).clamp(min=0))
        if self.team:
            self.env.cast_t += STEP
        hold = getattr(self, 'jug_hold', {})
        for i, k in enumerate(self.keys):
            slot = orders[k][2]
            h = hold.get(i)
            if h is not None and h.get('pending') and (int(slot) == JUGG_SLOT):
                if str(cast.get(k)) == 'True':
                    h['pending'] = False
                else:
                    del hold[i]
            if str(cast.get(k)) != 'True':
                continue
            if self.team and self.env.hazard_obs:
                self.aimed(i, slot, orders[k])
            if slot in (1, 3, 2):
                j = (1, 3, 2).index(slot)
                self.act[0, i, j] = float(sim.windup[0, i, j] + sim.active_t[0, i, j])
            if slot == 5:
                self.burst_t[i] = time.time()
                self.energy_t[i], self.evade_end[i] = (time.time(), time.time() + float(sim.c.evade_time))
            elif slot:
                self.evade_end[i] = 0.0
            if slot == 2 and self.names[i] == 'Kai':
                from osbot.kits import RUN_TIME
                self.run_t[i] = time.time() + RUN_TIME
            if slot == 4:
                self.sp[0, i] = float(sim.p['sp_time'][0, i])
                if self.names[i] == 'X':
                    from osbot.kits import BRAWL_TIME
                    self.brawl[i] = time.time() + BRAWL_TIME
            if self.team and slot in (3, 2, 4):
                self.env.cast_t[0, i, (3, 2, 4).index(slot)] = 0.0
            j = {3: 1, 2: 2}.get(slot)
            if j and (i, j) in self.charges:
                q = self.charges[i, j]
                q[0] = max(0, q[0] - 1)
                if not q[1]:
                    q[1] = time.time() + float(sim.p['cooldown'][0, i, j])

    def play(self, seconds, trace=None):
        start = f"return LABX.pupStart({(json.dumps((MATCHES / (trace + '.jsonl')).as_posix()) if trace else 'nil')})"
        lab.lua(start)
        MATCHES.mkdir(exist_ok=True)
        moves = open(MATCHES / f'{trace}_moves.jsonl', 'w') if trace else None
        cast_line = lambda o: ', '.join((f"{k} = {{{','.join((f'{v:.4f}' for v in a))}}}" for k, a in o.items()))
        st = lab.lua('return LABX.pupStep({})')
        t0, n, late = (time.time(), 0, 0)
        casts, goals = ({k: 0 for k in self.keys}, [0, 0])
        try:
            while time.time() - t0 < seconds:
                tick = time.time()
                if not self.read(st):
                    self.setup()
                    lab.lua(start)
                    st = lab.lua('return LABX.pupStep({})')
                    continue
                orders, acts = self.decide()
                st = lab.lua(f'return LABX.pupStep({{{cast_line(orders)}}})')
                self.landed(orders, st.get('cast') or {})
                for k, o in orders.items():
                    casts[k] += o[2] > 0
                if moves:
                    moves.write(json.dumps(dict(t=st['t'], acts=acts, orders=orders, cast=st.get('cast'))) + '\n')
                cy = st['core']['p'][1] if st.get('core') else 0
                if abs(cy) > 1420:
                    goals[0 if cy > 0 else 1] += 1
                    time.sleep(0.5)
                    self.reset()
                    st = lab.lua('return LABX.pupStep({})')
                n += 1
                left = STEP - (time.time() - tick)
                if left > 0:
                    time.sleep(left)
                else:
                    late += 1
        finally:
            lab.lua('return LABX.pupStop()')
            if moves:
                moves.close()
        return dict(decisions=n, per_s=round(n / max(time.time() - t0, 1e-09), 1), late=late, casts=casts, goals=goals)

def newest_team():
    files = [f for f in Path('runs3').glob('*/latest.pt')]
    return str(max(files, key=lambda f: f.stat().st_mtime))
if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--team', action='store_true', help='3v3 with a team brain (Frostfire: Dubu, Estelle, Juliette a side)')
    ap.add_argument('--bot', default=None, help='the brain (default: runs/p1j/final.pt, or the newest runs3/*/latest.pt with --team)')
    ap.add_argument('--seconds', type=float, default=60)
    ap.add_argument('--trace', default=None)
    ap.add_argument('--greedy', action='store_true')
    ap.add_argument('--level', type=int, default=2, help="every bot's level, here and in the simulator (2 unlocks the special)")
    ap.add_argument('--map', type=int, default=1, help='arena, 1 Ahten City ... 9 Taiko Temple (lab.MAP_LEVELS)')
    a = ap.parse_args()
    lab.load_lib()
    if not lab.world().get('world', '').endswith(lab.MAP_LEVELS[a.map]):
        lab.open_map(a.map)
        lab.load_lib()
        lab.lua('return LABX.realRules()')
    r = Runner(a.bot or (newest_team() if a.team else 'runs/p1j/final.pt'), sample=not a.greedy, team=a.team, lvl=a.level, stage=a.map)
    r.setup()
    print(r.play(a.seconds, a.trace))
