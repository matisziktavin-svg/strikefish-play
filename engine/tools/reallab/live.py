import argparse
import ctypes
import json
import math
import os
import random
import re
import threading
import tkinter as tk
import traceback
from collections import deque
from ctypes import wintypes
from pathlib import Path
from . import gameclock as time
from . import human as H
from . import lab, reflex
from .runner import DASH_MIN_SPEED, MATCHES, STEP, Runner
from .speedcheck import SpeedCheck
RUNS = Path(os.environ.get('OSBOT_RUNS', 'runs3'))
STOP = MATCHES / 'live.stop'
NEXT = MATCHES / 'live.next'
RESTART_FRESH = True
LOG = MATCHES / 'live.log'
ROUND_CAP = 600.0
ROUND_TIME = 60
POINTS, SETS = (3, 3)
GOAL_BY_GAME = True
RESERVE_FROM = 1250.0
GOAL_PAUSE = 3.0
STRIKES = os.environ.get('OSBOT_STRIKES', '0') == '1'
COUNTDOWN = int(os.environ.get('OSBOT_COUNTDOWN', '3'))
LIGHT = os.environ.get('OSBOT_LIGHT', '0') == '1'
TIDY = os.environ.get('OSBOT_TIDY', '1') != '0'
SOUND = 50.0
TAB_SHOW = 5.0
DRAFT_TIME = 20
DRAFT = RUNS / 'draft_v3b.pt'

def apply_run_game(name):
    from osbot.sim import use_game_flag
    try:
        g = json.loads((RUNS / name / 'settings.json').read_text()).get('game') or {}
    except (OSError, ValueError):
        g = {}
    try:
        return use_game_flag(g if isinstance(g, dict) else {})
    except ValueError as e:
        log(f'  settings.json game overrides ignored: {e}')
        return use_game_flag({})

def draft_file(name):
    own = [f for f in (RUNS / name / 'draft.pt', RUNS / name / 'draft_mid.pt') if f.exists()]
    if own:
        return max(own, key=lambda f: f.stat().st_mtime)
    try:
        d = json.loads((RUNS / name / 'settings.json').read_text()).get('draft')
        if d and Path(d).exists():
            return Path(d)
    except (OSError, ValueError):
        pass
    return DRAFT
SHOW_AFTER = 3600.0
MATCH_CAP = 60 * 60.0
CUTS_IN_A_ROW = 3
DRAWN_CHECK = True
DRAWN_AFTER = 1.0
GAME_MAX_MB = 6000
ACTIVE = 900.0

def gates_text(txt):
    if not isinstance(txt, str) or not txt:
        return f'gates unread ({txt!r})'
    return txt

def bar_text(bar, names={0: 'standing', 1: 'falling', 2: 'DOWN'}):
    if not bar:
        return 'unread (no bar in the snapshot)'
    return f"blue {names.get(bar.get('t1'), bar.get('t1'))}, pink {names.get(bar.get('t2'), bar.get('t2'))} [pieces {bar.get('p1')} / {bar.get('p2')}]"

def drawn_text(txt):
    if not isinstance(txt, str) or not txt.startswith('barriers drawn'):
        return f'barriers drawn unread ({txt!r})'
    bad = [p for p in txt.split(': ', 1)[-1].split(', ') if p.endswith('NOT DRAWN') and ' 0 ' in f' {p} ']
    return (f"BARRIER STANDING BUT NOT DRAWN ({', '.join(bad)}): " if bad else '') + txt

def read_gates():
    try:
        return gates_text(lab.lua('return LABX.gateStates()'))
    except Exception as e:
        return gates_text(f'error {e!r}')

def log(msg):
    MATCHES.mkdir(exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')

def last_line(path):
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 65536))
            lines = f.read().decode('utf-8', 'ignore').strip().splitlines()
        return json.loads(lines[-1]) if lines else {}
    except (OSError, ValueError):
        return {}

def active_runs():
    out = []
    for st in RUNS.glob('*/status.json'):
        try:
            d = json.loads(st.read_text())
        except (OSError, ValueError):
            continue
        if time.wall() - d.get('updated', 0) < ACTIVE and d.get('phase') != 'done':
            out.append(d)
    return sorted(out, key=lambda d: -d['updated'])

def training(name):
    runs = active_runs()
    st = next((d for d in runs if d['name'] == name), None)
    if st is None:
        try:
            st = json.loads((RUNS / name / 'status.json').read_text())
        except (OSError, ValueError):
            return [f'TRAINING  {name}: no status.json']
    now = time.wall()
    rec, chk = (st.get('recent', {}), last_line(RUNS / name / 'log.jsonl'))
    sk, ex = (chk.get('skills', {}), chk.get('extra', {}))
    done = st.get('phase') == 'done'
    hours = (st.get('updated') or now if done else now) - st.get('started', now)
    hours /= 3600
    nxt = max(0, st.get('next_check', now) - now)
    pt = RUNS / name / 'latest.pt'
    age = (now - pt.stat().st_mtime) / 60 if pt.exists() else float('nan')
    out = [f"TRAINING  {name}  ({st.get('phase', '?')})", f"  {hours:.1f} h of {st.get('limit', 0) / 60:.1f} h · {st.get('rounds', 0) / 1000:.1f}k rounds · {st.get('sps', 0) / 1000:.1f}k steps/s", f"  {('last' if done else 'now')}: goals in {rec.get('goal_rate', 0):.0%} of training rounds (the rest cut at 120 s) · round {rec.get('round_s', 0):.0f} s · fist {rec.get('fist', 0):.0%} · special {rec.get('special', 0):.0%}", f'  next check in {nxt // 60:.0f}:{nxt % 60:02.0f} · checkpoint {age:.0f} min old']
    if chk:
        out += [f"  last check (min {chk.get('min', 0):.0f}): score {chk.get('score', 0):.3f} · beat last {sk.get('beat_last', 0):.2f} · beat solo {sk.get('beat_solo', 0):.2f} · ladder {sk.get('ladder', 0):.2f}", f"  goals {ex.get('goals', 0):.2f} · shots {ex.get('shots', 0):.1f} · passes {sk.get('passes', 0):.1f} · KOs {sk.get('knockouts', 0):.2f} · strikes land {sk.get('strikes_land', 0):.0%} · specials {sk.get('specials_land', 0):.0%}"]
    for d in runs:
        if d['name'] != name:
            c = last_line(RUNS / d['name'] / 'log.jsonl')
            out.append(f"  also training: {d['name']} · score {c.get('score', 0):.3f} at min {c.get('min', 0):.0f}")
    return out

def cast_error(answer):
    return answer if isinstance(answer, str) and answer.lower() not in ('true', 'false', 'nil', '') else None

def refusal_context(slot, now, taken, mine, act, ch, held):
    last = taken.get(mine)
    v = ch.get('v') or [0, 0]
    bits = [f'slot {slot}', f'own last taken slot {last[0]} {now - last[1]:.2f} s ago' if last else 'no own cast taken yet', f'viewer timers {[round(float(a), 2) for a in act]}', f'speed {math.hypot(v[0], v[1]):.0f}', f"push {ch.get('kbt', 0):.2f} stag {bool(ch.get('stag'))}", 'holds the core' if held and held[0] == mine else 'not holding']
    others = [(k, t) for k, t in taken.items() if k != mine and now - t[1] < 0.3]
    if others:
        bits.append('others took ' + ', '.join((f'{k} slot {t[0]} {now - t[1]:.2f} s ago' for k, t in others)))
    return ', '.join(bits)

def clock_left(elapsed, round_time=None):
    rt = ROUND_TIME if round_time is None else round_time
    return max(0, math.ceil(rt - elapsed))

def off_aim(aim, v, near_wall=False):
    ax, ay = (aim[0], aim[1])
    sp = math.hypot(v[0], v[1]) * max(math.hypot(ax, ay), 1e-06)
    ways = ((ax, ay), (-ax, ay), (ax, -ay)) if near_wall else ((ax, ay),)
    return min((math.degrees(math.acos(max(-1.0, min(1.0, (x * v[0] + y * v[1]) / max(sp, 1e-06))))) for x, y in ways))
REFUSAL_DETAIL = True
BOUNCE_BY_INCOMING = True

def wall_reflection(v0, v1, side=True, end=False, max_deg=15.0, ratio=(0.75, 1.25), min_speed=300.0):
    s0, s1 = (math.hypot(v0[0], v0[1]), math.hypot(v1[0], v1[1]))
    if s0 < min_speed or not ratio[0] < s1 / s0 < ratio[1]:
        return False
    for mx, my in ((-v0[0], v0[1]),) * side + ((v0[0], -v0[1]),) * end:
        c = (mx * v1[0] + my * v1[1]) / (s0 * s1)
        if math.degrees(math.acos(max(-1.0, min(1.0, c)))) < max_deg:
            return True
    return False

def speed_kept(v0, v1, ratio=(0.85, 1.15), min_speed=300.0):
    s0, s1 = (math.hypot(v0[0], v0[1]), math.hypot(v1[0], v1[1]))
    return s0 >= min_speed and ratio[0] < s1 / s0 < ratio[1]
SHOT_LOG = True
SHOT_NEAR = 1500.0
SHOT_WATCH_S = 3.0
SHOT_CLASH = True
SHOT_HIT_S = 0.8
SHOT_SETTLE_S = 0.3
SHOT_JUMP = 300.0
SHOT_TOUCH = 400.0
GOAL_LINE, MOUTH_HALF = (1488.0, 562.0)

def mouth_err(core, heading, sgn):
    hx, hy = (math.cos(math.radians(heading)), math.sin(math.radians(heading)))
    if hy * sgn <= 1e-06:
        return (180.0, False)
    t = (sgn * GOAL_LINE - core[1]) / hy
    if t >= 0 and abs(core[0] + hx * t) <= MOUTH_HALF:
        return (0.0, True)
    errs = []
    for post in (-MOUTH_HALF, MOUTH_HALF):
        to = math.degrees(math.atan2(sgn * GOAL_LINE - core[1], post - core[0]))
        errs.append(abs((heading - to + 180) % 360 - 180))
    return (min(errs), False)
RESTART_MATCHES = int(os.environ.get('OSBOT_RESTART_MATCHES', '0'))
RESTART_MIN = float(os.environ.get('OSBOT_RESTART_MIN', '0'))
INFO_PANEL = os.environ.get('OSBOT_INFO_PANEL', '0') == '1'
NUDGE_DUMP = int(os.environ.get('OSBOT_NUDGE_DUMP', '0'))
_dumped = [0]

def nudge_dump(r, st):
    if _dumped[0] >= NUDGE_DUMP:
        return
    try:
        import torch
        d = MATCHES / 'nudge_obs'
        d.mkdir(exist_ok=True)
        e = r.env
        keep = {'obs': e.obs(), 'masks': e.masks(), 'state': st, 'time': time.time()}
        for k in ('held', 'level', 'clock', 'clock_game', 'style', 'plan', 'kind'):
            if hasattr(e, k):
                keep[k] = getattr(e, k)
        torch.save(keep, d / f"{time.strftime('%m%d_%H%M%S')}.pt")
        _dumped[0] += 1
        log(f'  nudge inputs saved ({_dumped[0]}/{NUDGE_DUMP})')
    except Exception as x:
        log(f'  nudge dump failed: {x!r}')

def goal_reserve(prev, prev_v, cur, cur_v):
    if not prev or not cur or (not prev_v) or (not cur_v):
        return None
    if abs(prev[1]) <= RESERVE_FROM or abs(prev[0]) > MOUTH_HALF + 100.0 or prev_v[1] * prev[1] <= 0:
        return None
    if abs(cur[1]) > 50.0 or math.hypot(cur_v[0], cur_v[1]) > 100.0:
        return None
    return 1 if prev[1] > 0 else -1

def goal_cross(prev, cur):
    if not prev or not cur or abs(cur[1]) <= GOAL_LINE or (abs(prev[1]) > GOAL_LINE):
        return None
    if (cur[1] > 0) != (prev[1] > 0) and abs(prev[1]) > 1:
        return None
    line = math.copysign(GOAL_LINE, cur[1])
    f = (line - prev[1]) / (cur[1] - prev[1])
    x = prev[0] + f * (cur[0] - prev[0])
    return x if abs(x) <= MOUTH_HALF else None

def mouth_dist(core, sgn):
    return math.hypot(max(abs(core[0]) - MOUTH_HALF, 0.0), core[1] - sgn * GOAL_LINE)

def sim_push(aim, cv, kb, controlled, cap=2000.0, redirect_cos=0.7071, bonus=0.025, control_kb=1.5):
    ax, ay = (math.cos(math.radians(aim)), math.sin(math.radians(aim)))
    sp = math.hypot(cv[0], cv[1])
    kb = min(kb, cap)
    s = max(kb, sp) + bonus * min(kb, sp) if sp >= 5 and (ax * cv[0] + ay * cv[1]) / sp >= redirect_cos else kb
    if controlled:
        s *= control_kb
    return (aim, min(s, cap * (control_kb if controlled else 1.0)))

class ShotWatch:

    def __init__(self):
        self.pend = {}
        self.recent = {}
        self.lines = 0

    def step(self, now, taken, seen, st, side_of, kb_of):
        out = []
        core0, core1 = (seen.get('core') or {}, st.get('core') or {})
        for key, kind, ax, ay in taken:
            if kind == 'strike':
                self.recent[key] = (now, math.degrees(math.atan2(ay, ax)))
        for key, kind, ax, ay in taken:
            side = side_of(key)
            if side is None or not core0.get('p') or key in self.pend:
                continue
            sgn = 1.0 if side == 0 else -1.0
            d = mouth_dist(core0['p'], sgn)
            if d > SHOT_NEAR:
                continue
            kb, held = kb_of(key)
            bar = seen.get('bar') or {}
            aim = math.degrees(math.atan2(ay, ax))
            self.pend[key] = dict(t0=now, kind=kind, side=side, sgn=sgn, aim=aim, d=d, cv0=list(core0.get('v') or [0, 0])[:2], last0=core0.get('last'), kb=kb, held=held, jump=None, bar0=str(bar.get('p2' if side == 0 else 'p1')))
        chars = {c.get('key'): c for c in st.get('chars', [])}
        for key, w in list(self.pend.items()):
            res = self.read(now, key, w, chars, core1, st, side_of)
            if res:
                out.append(res)
                del self.pend[key]
        return out

    def read(self, now, key, w, chars, core, st, side_of):
        cp, cv = ((core.get('p') or [0, 0])[:2], (core.get('v') or [0, 0])[:2])
        dt = now - w['t0']
        sp = math.hypot(cv[0], cv[1])
        me = (chars.get(key) or {}).get('p')
        if w['jump'] is None and core.get('p'):
            near = me and math.hypot(me[0] - cp[0], me[1] - cp[1]) < SHOT_TOUCH
            jumped = math.hypot(cv[0] - w['cv0'][0], cv[1] - w['cv0'][1]) > SHOT_JUMP
            if w['kind'] == 'strike' and near and jumped and (core.get('last') == key):
                w['jump'] = dict(t=now, p=list(cp), v=list(cv), hr=math.degrees(math.atan2(cv[1], cv[0])), sp=sp)
                if SHOT_CLASH:
                    off = lambda a, b: abs((a - b + 180) % 360 - 180)
                    hr = w['jump']['hr']
                    if off(hr, w['aim']) > 30:
                        won = [k for k, (t, a) in self.recent.items() if k != key and now - t <= 0.35 and (off(hr, a) <= 4)]
                        if won:
                            w['jump']['clash'] = won[0]
            elif w['kind'] == 'strike' and near and jumped and (core.get('last') not in (None, key, w['last0'])):
                w['other'] = core.get('last')
            elif w['kind'] == 'burst' and near and (core.get('last') == key) and (w['last0'] != key) and (sp < 150):
                w['jump'] = dict(t=now, p=list(cp), v=list(cv), hr=None, sp=sp)
        j = w['jump']
        if j is not None and now - j['t'] >= SHOT_SETTLE_S - 1e-09 and ('late' not in j) and (sp > 1):
            j['late'] = math.degrees(math.atan2(cv[1], cv[0]))
        why = None
        if j is not None:
            ysgn = (cp[1] if cp else 0) * w['sgn']
            if ysgn > GOAL_LINE:
                why = 'goal'
            else:
                pieces = str((st.get('bar') or {}).get('p2' if w['side'] == 0 else 'p1'))
                if pieces != w['bar0'] and any((a == '0' and b in '12' for a, b in zip(w['bar0'], pieces))):
                    why = 'barrier'
                elif core.get('last') not in (None, w['last0'], key) and side_of(core.get('last')) not in (None, w['side']) and (now - j['t'] > 0.05):
                    why = 'enemy touch'
                elif ysgn < -GOAL_LINE:
                    why = 'conceded'
        if why is None and j is None and (dt > SHOT_HIT_S):
            why = f"contested ({w['other']} moved it)" if w.get('other') else 'no core hit'
        if why is None and dt > SHOT_WATCH_S:
            why = 'stopped' if sp < 50 else 'missed'
        if why is None:
            return None
        return shot_line(key, w, j, why, dt)

def hud_check(got, sent):
    got = str(got)
    try:
        nums = sorted((int(x) for x in got.split()[1].split('-')))
        ok = nums == sorted((int(v) for v in sent))
    except (IndexError, ValueError):
        ok = False
    log(f'  hud score: {got} (sent {sent[0]}-{sent[1]})' + ('' if ok else ' HUD NOT SHOWN'))
    return ok

def shot_line(key, w, j, why, dt):
    head = f"shot: {key} {w['kind']} aim {w['aim']:.0f} deg, core {w['d']:.0f} from the mouth"
    if why == 'no core hit' or j is None:
        return f'  {head} | {why} within {dt:.1f} s'
    if j.get('clash'):
        return f"  {head} | clash ({j['clash']} won): core left at {j['hr']:.0f} deg, {j['sp']:.0f} u/s | {why} in {dt:.1f} s"
    if j['hr'] is None:
        return f"  {head} | burst took the core at {j['p'][0]:.0f},{j['p'][1]:.0f} | {why} in {dt:.1f} s"
    hs, vs = sim_push(w['aim'], w['cv0'], w['kb'], w['held'])
    er, ir = mouth_err(j['p'], j['hr'], w['sgn'])
    es, is_ = mouth_err(j['p'], hs, w['sgn'])
    gap = (j['hr'] - hs + 180) % 360 - 180
    drift = f", drift {(j['late'] - j['hr'] + 180) % 360 - 180:+.0f}" if 'late' in j else ''
    return f"  {head} | core at {j['p'][0]:.0f},{j['p'][1]:.0f}: real heading {j['hr']:.0f} ({('IN' if ir else f'wide {er:.1f} deg')}, {j['sp']:.0f} u/s{drift}), sim heading {hs:.0f} ({('IN' if is_ else f'wide {es:.1f} deg')}, {vs:.0f} u/s), gap real-sim {gap:+.1f} deg | {why} in {dt:.1f} s"
THORN_LOG = True
THORN_WATCH_S = 0.8
EVADE_LOG = True
EVADE_WATCH_S = 1.8
EVADE_HIT_DMG = 0.5
EVADE_HIT_SHARE = 0.015
JUGG_LOG = True
JUGG_CAP_SEEN = 1.4
JUGG_TOUCH, JUGG_CORE_TOUCH = (300.0, 350.0)
JUGG_NEAR = 150.0
JUGG_UNSEEN_HIT = 0.5
NUDGE_GOALWARD = True
NUDGE_STUCK = 400.0

def evade_events(ew, keys, names, orders, cast, seen, st, now):
    last = ew.setdefault('_cast', {})
    before = {c.get('key'): c for c in seen.get('chars', [])}
    after = {c.get('key'): c for c in st.get('chars', [])}
    half = len(keys) // 2
    name = dict(zip(keys, names))
    for key, o in orders.items():
        if not o[2] or str(cast.get(key)) != 'True':
            continue
        slot = int(o[2])
        last[key] = (now, slot)
        d = ew.get(key)
        if slot == 5:
            me = before.get(key) or {}
            en, top = (me.get('en'), me.get('maxen') or 75.0)
            ew[key] = dict(t=now, kind='burst' if en is not None and en >= top - 0.5 else 'evade', en=en, p=me.get('p'), dmg=me.get('dmg'), mx=me.get('maxdmg') or 1.0, kb=(me.get('kbt') or 0) > 0, cut=None, hits=[], dead=None)
        elif d is not None and d['cut'] is None:
            d['cut'] = (now - d['t'], slot)
    out = []
    for key, d in list(ew.items()):
        if key == '_cast':
            continue
        ch, dt = (after.get(key), now - d['t'])
        if ch is not None:
            dmg, kb = (ch.get('dmg'), (ch.get('kbt') or 0) > 0)
            if ch.get('dead') and d['dead'] is None:
                d['dead'] = dt
            if dmg is not None and d['dmg'] is not None and (dmg > d['dmg'] + EVADE_HIT_DMG) or (kb and (not d['kb'])):
                i = keys.index(key) if key in keys else 0
                foes = [k for j, k in enumerate(keys) if (j < half) != (i < half)]
                me = ch.get('p') or [0, 0]
                near = sorted(((math.hypot(after[k]['p'][0] - me[0], after[k]['p'][1] - me[1]), k) for k in foes if after.get(k) and after[k].get('p')))
                src = ', '.join((f"{k} {name.get(k, '?')} {dd:.0f} away" + (f' cast slot {last[k][1]} {now - last[k][0]:.2f} s before' if k in last and now - last[k][0] < 1.0 else '') for dd, k in near[:2]))
                d['hits'].append((dt, (dmg - d['dmg']) / d['mx'] if dmg is not None and d['dmg'] is not None else 0.0, kb, src))
            if dmg is not None:
                d['dmg'] = dmg
            d['kb'] = kb
        if dt >= EVADE_WATCH_S or d['dead'] is not None:
            end = min(1.5, d['cut'][0]) if d['cut'] else 1.5
            cut = f"own slot {d['cut'][1]} at +{d['cut'][0]:.2f} s ended it" if d['cut'] else 'ran its 1.5 s'
            where = lambda t: 'IN the window' if 0 < t < end else 'same read as the cast' if t <= 0 else 'after it'
            big = [h for h in d['hits'] if h[1] >= EVADE_HIT_SHARE]
            chip = [h for h in d['hits'] if h[1] < EVADE_HIT_SHARE]
            hits = '; '.join((f"hit at +{t:.2f} s ({where(t)}: stagger +{g:.0%}{(', knocked' if k else '')}; near: {s_})" for t, g, k, s_ in big)) or 'no hit'
            if chip:
                n_in = sum((0 < h[0] < end for h in chip))
                hits += f'; chips (stagger rise under {EVADE_HIT_SHARE:.1%}: a damage-over-time tick, a light jab or a bump, not stopped by the evade) {n_in} in the window, {len(chip) - n_in} outside, {sum((h[2] for h in chip))} with a knock'
            en = f"{d['en']:.0f}" if d['en'] is not None else '?'
            p = d['p'] or [0, 0]
            ko = f"; KO at +{d['dead']:.2f} s" if d['dead'] is not None else ''
            out.append(f"  evade: {key} {name.get(key, '?')} {d['kind']} (energy {en}) at {p[0]:.0f},{p[1]:.0f}: {cut}; {hits}{ko}")
            del ew[key]
    return (out, last)

class JuggWatch:

    def __init__(self, give_up=2.0):
        self.on, self.give_up, self.info = ({}, give_up, {})

    def step(self, key, now, taken, p, v, hurt=False):
        out, d = (None, self.on.get(key))
        if d is not None:
            fast = math.hypot(v[0], v[1]) >= DASH_MIN_SPEED
            seen = d['first'] is not None
            if seen and (hurt or not fast or now - d['t0'] > self.give_up):
                out = ([float(p[0]), float(p[1])], d['h'], d['last'] - d['first'] + STEP, bool(hurt))
                del self.on[key]
            elif now - d['t0'] > self.give_up:
                del self.on[key]
            elif fast and (not hurt):
                d['first'] = d['first'] if seen else now
                d['last'], d['h'] = (now, math.degrees(math.atan2(v[1], v[0])))
        if taken:
            self.on[key] = dict(t0=now, first=None, last=None, h=None)
        return out

def outer_wall_gap(g, c):
    x, y = (abs(g[1]), abs(g[0]))
    if x > c.mouth_x:
        return min(c.walk_x - x, c.goal_half - y)
    return min(c.walk_x - x, c.walk_y - y, (c.walk_diag - x - y) / math.sqrt(2))

def jugg_cause(dur, enemy_d, wall_d, solid_d, hurt=False, core_d=float('inf')):
    if hurt or enemy_d < JUGG_TOUCH or core_d < JUGG_CORE_TOUCH:
        return 'hit'
    if dur >= JUGG_CAP_SEEN:
        return 'time'
    if min(wall_d, solid_d) < JUGG_NEAR:
        return 'wall' if wall_d <= solid_d else 'solid'
    return '?'

def jugg_line(key, p, h, dur, cause, enemy_d, wall_d, solid_d):
    return f'jugg end: {key} Luna at {p[0]:.0f},{p[1]:.0f} heading {h:.0f}, {dur:.1f} s, end {cause}, nearest enemy {enemy_d:.0f}, nearest wall {wall_d:.0f}, nearest solid {solid_d:.0f}'
JUGG_CORE_DV = 300.0

def off_bearing(dx, dy, ax, ay):
    if math.hypot(ax, ay) < 1e-09 or math.hypot(dx, dy) < 1e-09:
        return 0.0
    return (math.degrees(math.atan2(dy, dx) - math.atan2(ay, ax)) + 180.0) % 360.0 - 180.0

def jugg_start_line(key, p0, yaw, v, aim, sent, want, foe, core):
    ang = lambda u: '-' if u is None or math.hypot(u[0], u[1]) < 1e-09 else f'{math.degrees(math.atan2(u[1], u[0])):.0f}'
    f = f'{foe[0]} {foe[1]:.0f} at {foe[2]:+.0f}' if foe else 'none'
    c = f'{core[0]:.0f} at {core[1]:+.0f}' if core else 'none'
    return f'jugg start: {key} Luna at {p0[0]:.0f},{p0[1]:.0f} facing {yaw:.0f} moving {ang(v)}, aim {ang(aim)}, move sent {ang(sent)} brain {ang(want)}; nearest enemy {f}, core {c} (bearings off the aim)'

def jugg_confirm(key, foes, before, after, core_before, core_after):
    out = []
    for k in foes:
        a, b = (before.get(k) or {}, after.get(k) or {})
        if not a or not b:
            continue
        rise = float(b.get('dmg') or 0.0) - float(a.get('dmg') or 0.0)
        if rise > 0.001:
            out.append(f"{k} stagger +{rise / max(float(b.get('maxdmg') or 1.0), 1.0):.0%}")
        if float(b.get('kbt') or 0.0) > 0 and (not float(a.get('kbt') or 0.0) > 0):
            out.append(f'{k} knocked')
        if b.get('stun') and (not a.get('stun')):
            out.append(f'{k} stunned')
    va, vb = ((core_before or {}).get('v'), (core_after or {}).get('v'))
    if va and vb:
        dv = math.hypot(vb[0] - va[0], vb[1] - va[1])
        if dv > JUGG_CORE_DV:
            out.append(f'core dv {dv:.0f}' + (' by her' if (core_after or {}).get('last') == key else ''))
    return out

def jugg_tail(info, aim_err=None):
    h1 = info.get('h1')
    head = f', first heading {h1:.0f}' + (f' ({aim_err:+.0f} off the aim)' if aim_err is not None else '') if h1 is not None else ''
    seen = info.get('hits') or []
    return head + ', confirmed ' + ('; '.join(dict.fromkeys(seen)) if seen else 'none seen')

def solid_gap(sim, g):
    import torch
    from osbot.arenas import distance
    sol = sim.arena.sol[int(sim.s['map'][0])]
    d, _ = distance(torch.tensor([float(g[1]), float(g[0])], device=sol.device)[None], sol)
    return float(d.min())

class Left(Exception):
    pass

class Live:

    def __init__(self, run, maps, greedy, trace=None):
        self.run, self.maps, self.greedy = (run, maps, greedy)
        self.trace, self.trace_n, self.stage = (trace, 0, None)
        self.view = {'match': ['starting...'], 'train': [], 'down': []}
        self.stop = False
        self.relaunch = False
        self.sound = -1.0
        self.play = None
        self.no_restart = False

    def name(self):
        if self.run:
            return self.run
        ready = [d for d in active_runs() if (RUNS / d['name'] / 'latest.pt').exists() and time.time() - d.get('started', time.time()) > SHOW_AFTER]
        if ready:
            self.shown = ready[0]['name']
        if getattr(self, 'shown', None) and (RUNS / self.shown / 'latest.pt').exists():
            return self.shown
        return max(RUNS.glob('*/latest.pt'), key=lambda f: f.stat().st_mtime).parent.name

    def loop(self):
        last = None
        played, t0 = (0, time.wall())
        while not self.stop:
            if NEXT.exists():
                NEXT.unlink(missing_ok=True)
                self.stop = True
                break
            try:
                if not lab.game_running():
                    if self.no_restart:
                        log('the game is closed and --no-restart is on: viewer stopping')
                        self.stop = True
                        break
                    self.view['match'] = ['the game is closed: waiting for it']
                    if time.time() - getattr(self, 't_relaunch', 0) > 600:
                        self.t_relaunch = time.time()
                        log('the game is closed: launching it (retried every 10 min)')
                        log(f"game launch: {('ready' if lab.launch(wait=True, timeout=300) else 'NOT ready after 300 s')}, {lab.game_mem_mb()} MB")
                        continue
                    time.sleep(10)
                    continue
                mem = lab.game_mem_mb()
                why = None
                if mem and mem > GAME_MAX_MB:
                    why = f'{mem} MB of RAM (over {GAME_MAX_MB})'
                elif RESTART_MATCHES and played >= RESTART_MATCHES:
                    why = f'{played} matches played (OSBOT_RESTART_MATCHES {RESTART_MATCHES})'
                elif RESTART_MIN and time.wall() - t0 >= RESTART_MIN * 60:
                    why = f'{(time.wall() - t0) / 60:.0f} min up (OSBOT_RESTART_MIN {RESTART_MIN:g})'
                if why and (not self.no_restart):
                    log(f'game restart: {why}; closing and relaunching it')
                    self.view['match'] = [f'restarting the game ({why})']
                    lab.close()
                    time.sleep(5)
                    log(f"game restart: {('ready' if lab.launch(wait=True, timeout=300) else 'NOT ready after 300 s')}, {lab.game_mem_mb()} MB")
                    if RESTART_FRESH:
                        log('game restart: relaunching the viewer as a fresh process (RESTART_FRESH)')
                        self.relaunch, self.stop = (True, True)
                        break
                    continue
                stage = random.choice([m for m in self.maps if m != last] or self.maps)
                last = stage
                self.match(stage)
                played += 1
            except Exception as e:
                log(''.join(traceback.format_exception(e)))
                self.view['match'] = [f'error: {e!r}'[:120], 'trying again in 10 s']
                time.sleep(10)

    def dial(self, r, name):
        import torch
        from osbot.team import STYLES
        env, S = (r.env, torch.tensor(STYLES))
        try:
            last = json.loads((RUNS / name / 'styles.jsonl').read_text().strip().splitlines()[-1])
            tp = float(json.loads((RUNS / name / 'settings.json').read_text()).get('team_plan') or 0.0)
        except (OSError, ValueError, IndexError):
            self.dial_vals = dict(zip(r.keys, env.style[0].tolist()))
            return 'styles: neutral .5 (no styles.jsonl)'
        odds = torch.tensor(last['odds'], dtype=torch.float32)
        env.style = S[torch.multinomial(odds[env.role.long() % len(odds)], 1).view(-1)][None].clone()
        plan = [-1.0, -1.0]
        if tp > 0 and 'plan_odds' in last:
            po = torch.tensor(last['plan_odds'], dtype=torch.float32)
            plan = [float(S[torch.multinomial(po, 1)]) if random.random() < tp else -1.0 for _ in range(2)]
        env.plan = torch.tensor([plan])
        env.apply_plans(torch.ones(1, dtype=torch.bool))
        self.dial_vals = dict(zip(r.keys, env.style[0].tolist()))
        word = lambda v: 'core' if v < 0.3 else 'fights' if v > 0.7 else 'mixed'
        teams = [f'{side} plan {plan[i]:g} ({word(plan[i])})' if plan[i] >= 0 else f'{side} no plan' for i, side in enumerate(('blue', 'pink'))]
        return 'dial (0 core .. 1 fights): ' + ', '.join((f'{k} {v:g}' for k, v in zip(r.keys, env.style[0].tolist()))) + '; ' + ', '.join(teams) + (f' (team plans {tp:g} of matches)' if tp > 0 else ' (run trained without team plans)')

    def match(self, stage, fresh=True):
        import torch
        from osbot.draft import Draft, DraftModel
        name = self.name()
        self.stage = stage
        self.view['match'] = [f'opening {lab.MAP_NAMES[stage]}...']
        lab.load_lib()
        log(f'  sound: {sound_on(self.sound)}')
        if fresh and (not lab.open_map(stage, fresh=True)):
            raise RuntimeError(f'{lab.MAP_NAMES[stage]} did not open')
        time.sleep(3)
        lab.load_lib()
        from osbot.levels import RANKED_REWARDS
        put_speed = lambda s: lab.lua(f'return LABX.speed({s})')
        if time.WANT != 1.0:
            time.follow(time.WANT)
            log(f'  game speed: {put_speed(time.WANT)} (OSBOT_SPEED {time.WANT:g})')
        self.speed = SpeedCheck(time, put_speed, log)
        lab.lua('LABX.realRules(' + lab.lua_table(RANKED_REWARDS) + '); return LABX.rewardsSet')
        guide_off()
        try:
            pool = json.loads((RUNS / name / 'settings.json').read_text()).get('pool')
        except (OSError, ValueError):
            pool = None
        reflex.REACT = not reflex.OFF
        apply_run_game(name)
        r = Runner(str(RUNS / name / 'latest.pt'), sample=not self.greedy, team=True, lvl=1, stage=stage, match=True, pool=pool, human=self.play)
        try:
            r.sim.thorn_fan_files = bool(json.loads((RUNS / name / 'settings.json').read_text()).get('thorn_fan_files'))
        except (OSError, ValueError):
            r.sim.thorn_fan_files = False
        r.sim.active_only = True
        r.sim.gen.manual_seed(time.time_ns() % 2 ** 62)
        dial = self.dial(r, name)
        self.view['down'] = []
        r.setup()
        log(f"  reaction times: {', '.join((f'{m:g}' for m in reflex.MS or r.sim.c.react_ms))} ms" if reflex.REACT else '  REACTION TIMES ARE OFF: the bots act .1 s after a look, faster than they trained (OSBOT_REACT_MS=0 is set)')
        log(f"  bots' respawn wait in the game: {r.game_respawn} s (set to {r.sim.c.respawn:g})")
        lab.lua('return LABX.watchMode()')
        log(f'match: {name} on {lab.MAP_NAMES[stage]}')
        if r.human:
            log(f'  PLAY MODE: the player is {r.human} {self.play[0]} ({self.play[1]})')
        log('  line-ups: ' + ', '.join((f'{k} {n}' for k, n in zip(r.keys, r.names))))
        log('  ' + dial)
        dm = DraftModel(device='cpu')
        df = draft_file(name)
        if df.exists():
            dm.load_state_dict(torch.load(df, weights_only=True, map_location='cpu'))
        log(f'  draft model: {df}')
        draft = Draft(r.env, dm, explore=0.0, record=False)
        draft.track_slots = True
        self.opening(r, draft)
        self.points, self.sets, self.stage, self.brain = ([0, 0], [0, 0], stage, name)
        self.stats = dict(n=0, late=0, asked=0, refused=0, stalls=0, rnd=1, goals=0, own_goals=0, bars=0, own_bars=0)
        self.t_match = time.wall()
        cuts = 0
        self.new_set = True
        while not self.stop and max(self.sets) < SETS and (time.wall() - self.t_match < MATCH_CAP):
            scorer = self.round(r)
            froze = lab.lua("return table.concat(LABX.froze or {}, ', ')")
            log(f"  freezes (s, at s into the round): {froze or 'none'}")
            log(f"  the mod's share of the game's time: {lab.lua('return LABX.costLine()')}")
            if r.human:
                fixed = lab.lua("local o = table.concat(LABX.respawnLog or {}, '; '); LABX.respawnLog = {}; return o .. (LABX.respawnErr or '')")
                if fixed:
                    log(f'  respawn counters put right: {fixed}')
            if scorer is None:
                cuts += 1
                if cuts >= CUTS_IN_A_ROW:
                    log(f'  {cuts} rounds in a row cut at {ROUND_CAP:.0f} s with no goal: match ended, on to the next')
                    break
                continue
            cuts = 0
            self.points[scorer] += 1
            hud_check(lab.lua(f'return LABX.score({self.points[0]}, {self.points[1]}, {self.sets[0]}, {self.sets[1]}, {ROUND_TIME})'), self.points)
            if self.points[scorer] >= POINTS:
                self.sets[scorer] += 1
                self.points = [0, 0]
                self.new_set = True
                lab.lua("LABX.cds = nil; return 'ok'")
                hud_check(lab.lua(f'return LABX.score(0, 0, {self.sets[0]}, {self.sets[1]}, {ROUND_TIME})'), [0, 0])
                log(f"  set to {('blue' if scorer == 0 else 'pink')}: sets {self.sets[0]}-{self.sets[1]}; orbs taken so far {getattr(r, 'orbs_taken', 0)}; bursts that took the core {self.stats.get('burst_took', 0)}/{self.stats.get('bursts', 0)} (simulator about 87%); evades (slot 5 below a full bar) {self.stats.get('evades', 0)}")
                if max(self.sets) < SETS:
                    self.intermission(r, draft, scorer)
        log(f"  {lab.MAP_NAMES[stage]}: sets blue {self.sets[0]} - {self.sets[1]} pink; {self.stats['stalls']} stalled rounds, {self.stats['n']} decisions, {self.stats['late']} late, {self.stats['refused']}/{self.stats['asked']} casts refused, {getattr(r, 'orbs_taken', 0)} orbs taken; own goals {self.stats['own_goals']}/{self.stats['goals']}, own-side barrier breaks {self.stats['own_bars']}/{self.stats['bars']}; touches over 90 deg off their aim {self.stats.get('off_aim', 0)}/{self.stats.get('touches', 0)}, sent toward the own goal {self.stats.get('sent_home', 0)}, wall bounces set apart {self.stats.get('bounced', 0)}, credited to another caster on whose aim it left {self.stats.get('others', 0)}; builds " + '; '.join((f"{k} {lab.lua(f'return LABX.equipped([[{k}]])')}" for k in r.keys)))
        names = dict(zip(r.keys, r.names))
        took = {}
        for (k, sl), w in sorted(self.stats.get('by_slot', {}).items()):
            took.setdefault(k, []).append(f'slot {sl} {w[0] - w[1]}')
        if took:
            ages = sorted(getattr(getattr(r, 'reflex', None), 'ages', []))
            if ages:
                spread = lambda a: ', '.join((f'{q}% {a[int(q / 100 * (len(a) - 1))]:.3f}' for q in (0, 5, 50, 95, 100))) + f' ({len(a)} presses)'
                log(f"  from the look to the press, s: {spread(ages)}; meant: {' or '.join((f'{m / 1000:.3f}' for m in r.reflex.choices))}")
                for ms, a in sorted(r.reflex.by_ms.items()):
                    log(f'    {ms / 1000:.3f} drawn: {spread(sorted(a))}')
            log('  casts taken: ' + '; '.join((f"{k} {names.get(k, '?')} " + ', '.join(v) for k, v in took.items())))
        worst = sorted(self.stats.get('by_slot', {}).items(), key=lambda kv: -kv[1][1])[:5]
        if worst and worst[0][1][1]:
            log('  refused most: ' + '; '.join((f"{k} {names.get(k, '?')} slot {sl}: {w[1]}/{w[0]} (cooldown {w[2]}, low energy {w[3]}, stunned/KO {w[4]})" for (k, sl), w in worst if w[1])))
        time.sleep(4)

    def pup_start(self, part=''):
        if not self.trace or self.stage is None:
            return lab.lua('return LABX.pupStart(nil)')
        strikes = ''
        if STRIKES:
            strikes = f"; dofile([[{(lab.LUA / 'strike_log.lua').as_posix()}]]); LABX.strikeLog({json.dumps((MATCHES / f'{self.trace}_strikes.jsonl').as_posix())}, {self.trace_n})"
        slug = ''.join((ch for ch in lab.MAP_NAMES[self.stage].lower().replace(' ', '_') if ch.isalnum() or ch == '_'))
        path = MATCHES / f'{self.trace}_{slug}_r{self.trace_n:02d}{part}.jsonl'
        return lab.lua(f'local said = LABX.pupStart({json.dumps(path.as_posix())}){strikes}; return said')

    def hold(self, r):
        r.goal_at = time.time()
        lab.lua('return LABX.cdHold()')

    def looks_log(self, r, st, orders, cast):
        if not self.trace:
            return
        did = {k: [int(o[2]), *(round(float(x), 3) for x in o[3:6])] for k, o in orders.items() if o[2] > 0 and str(cast.get(k)) == 'True'}
        line = dict(r=self.trace_n, t=st.get('t'), me=r.human, names=dict(zip(r.keys, r.names)), points=self.points, sets=self.sets, mouse=st.get('mouse'), last=(st.get('core') or {}).get('last'), cd={c.get('key'): c.get('cd') for c in st.get('chars', [])}, casts=did)
        with open(MATCHES / f'{self.trace}_looks.jsonl', 'a') as f:
            f.write(json.dumps(line) + '\n')

    @staticmethod
    def look(code):
        st = lab.lua(code)
        if isinstance(st, dict) and st.get('leave'):
            raise Left
        return st

    def round(self, r):
        dyn = r.dyn_summary() if hasattr(r, 'dyn_summary') else ''
        if dyn:
            log(f'  mirror dyn (last round, game - static build; * = taken into the mirror): {dyn}')
        r.reset(new_set=self.new_set)
        log(f"  kickoff reset: {getattr(r, 'bar_reset', '?')}")
        if getattr(r, 'reset_bad', None):
            log(f"  KICKOFF RESET NOT AS A REAL MATCH: {'; '.join(r.reset_bad)}")
        if getattr(r, 'revived', 'revived none') != 'revived none':
            log(f'  kickoff: {r.revived}')
        if r.dead_since:
            log(f"  kickoff with {', '.join(r.dead_since)} still out (the revive did not bring them back)")
        lab.lua('return LABX.overtime(false)')
        hud_check(lab.lua(f'LABX.watchMode(); return LABX.score({self.points[0]}, {self.points[1]}, {self.sets[0]}, {self.sets[1]}, {ROUND_TIME})'), self.points)
        self.trace_n += 1
        if r.human:
            lab.lua('return LABX.arrowKeys()')
        if TIDY:
            lab.lua("LABX.tidyOn = true; return 'ok'")
        lab.lua(f"LABX.light = {('true' if LIGHT and r.human else 'nil')}; return 'ok'")
        for n in range(COUNTDOWN, 0, -1):
            said = lab.lua(f'return LABX.countdown({n})')
            if said != 'ok':
                log(f'  countdown {n}: {said}')
            time.sleep(1.0)
        if COUNTDOWN > 0:
            r.start_clocks()
            lab.lua('return LABX.countdown(0)')
        self.pup_start()
        log('  cooldowns (S/P/D/X/evade) and energy ' + ('new set: all ready, 25' if self.new_set else f"carried over: {lab.lua('return LABX.cdLine')}"))
        self.new_set = False
        dial = getattr(self, 'dial_vals', None)
        said = 'play mode: his own Tab key' if r.human else lab.lua('return LABX.tab(true' + (', ' + lab.lua_table(dial) if dial else '') + ')')
        if self.stats.get('rnd') == 1 or str(said).startswith('ok dial 0'):
            log(f'  Tab screen: {said}')
        tab_until = None if r.human else time.time() + TAB_SHOW
        cast_line = lambda o: ', '.join((f"{k} = {{{','.join((f'{v:.4f}' for v in a))}}}" for k, a in o.items()))
        self.speed.kickoff()
        plain = 'return LABX.pupStep({}' + (', {})' if reflex.QUEUE and getattr(r, 'reflex', None) is not None else ')')
        st = self.look(plain)
        rx, read_at = (getattr(r, 'reflex', None), time.time())
        look = read_at
        t_round, shown, S, last_cy, last_vy, lost = (time.time(), ROUND_TIME, self.stats, 0.0, 0.0, None)
        prev_core = prev_v = None
        still, nudged = (0.0, False)
        nudge_at, stuck = (None, 0)
        bar_prev, BAR, n0 = (None, {0: 'standing', 1: 'falling', 2: 'DOWN'}, self.stats['n'])
        drawn_at = time.time() + DRAWN_AFTER if DRAWN_CHECK else None
        gate_check = {}
        pieces_prev = None
        last_k = None
        ring = deque(maxlen=40)
        sent, cv_prev = ({}, None)
        tw = {}
        ew = {}
        jw = JuggWatch()
        sw = ShotWatch() if SHOT_LOG else None
        sender = sender_pp = None
        side_of = lambda k: (0 if r.keys.index(k) < len(r.keys) // 2 else 1) if k in r.keys else None
        who = lambda k: f"{k} {dict(zip(r.keys, r.names)).get(k, '?')}"

        def goal_for(scorer):
            S['goals'] += 1
            b = sender or last_k
            if b is not None and side_of(b) is not None and (side_of(b) != scorer) and (side_of(last_k) != scorer):
                S['own_goals'] += 1
                log(f"  OWN GOAL: {who(b)} sent it last (goal for {('blue' if scorer == 0 else 'pink')}; game's last {last_k})")
            return scorer
        try:
            while not self.stop:
                tick = time.time()
                if tab_until and tick >= tab_until:
                    lab.lua('return LABX.tab(false)')
                    tab_until = None
                if not st.get('core'):
                    if abs(last_cy) > 900 or abs(last_cy + 0.25 * last_vy) > 1420:
                        last_cy = last_cy if abs(last_cy) > 900 else last_cy + 0.25 * last_vy
                        S['rnd'] += 1
                        self.hold(r)
                        lab.lua('return LABX.pupStop()')
                        scorer = goal_for(0 if last_cy > 0 else 1)
                        time.sleep(GOAL_PAUSE)
                        return scorer
                    lost = lost or time.time()
                    if time.time() - lost > 1.0:
                        lab.lua(f"local c = LABX.ctx(); local r = LABX.ensureCore(c); LABX.place(r, {r.core0[0]:.1f}, {r.core0[1]:.1f}); LABX.setVelocity(r, 0, 0); return 'ok'")
                        S['core_back'] = S.get('core_back', 0) + 1
                        log(f'  the core went missing away from a goal (last seen y {last_cy:.0f}, speed y {last_vy:.0f}): put back on its kickoff spot')
                        lost = None
                    time.sleep(STEP)
                    st = self.look(plain)
                    read_at = time.time()
                    continue
                lost = None
                bar = st.get('bar') or {}
                last_before = last_k
                last_k = st['core'].get('last') or last_k
                if bar and bar_prev is not None:
                    for bt in range(2):
                        if bar.get(f't{bt + 1}', 0) > 0 and (bar_prev[bt] or 0) == 0:
                            S['bars'] += 1
                            blame = sender_pp or last_before
                            own = blame is not None and side_of(blame) == bt and (bt in (side_of(last_before), side_of(last_k)))
                            S['own_bars'] += own
                            log(f"  {('blue' if bt == 0 else 'pink')} barrier broken by {(who(blame) if blame else '?')}{(' (OWN SIDE)' if own else '')} (game's last before {last_before}, now {last_k})")
                            with open(MATCHES / 'bars.jsonl', 'a') as f:
                                f.write(json.dumps(dict(t=time.time(), team=bt, blame=blame, last_before=last_before, last=last_k, own=bool(own), frames=list(ring)), default=str) + '\n')
                if bar and (bar.get('p1'), bar.get('p2')) != pieces_prev:
                    pieces_prev = (bar.get('p1'), bar.get('p2'))
                    if (bar.get('t1'), bar.get('t2')) == bar_prev:
                        log(f'  barrier pieces: blue {pieces_prev[0]}, pink {pieces_prev[1]} (0 standing, 1 falling, 2 down)')
                if bar and (bar.get('t1'), bar.get('t2')) != bar_prev:
                    bar_prev = (bar.get('t1'), bar.get('t2'))
                    log(f"  barriers: blue {BAR.get(bar_prev[0], bar_prev[0])}, pink {BAR.get(bar_prev[1], bar_prev[1])} [pieces {bar.get('p1')} / {bar.get('p2')}]{(' (kickoff)' if S['n'] == n0 else '')} | {read_gates()}")
                    for bt in range(2):
                        if bar_prev[bt] == 2:
                            gate_check.setdefault(bt, time.time() + 3.0)
                        else:
                            gate_check.pop(bt, None)
                if drawn_at and time.time() >= drawn_at:
                    drawn_at = None
                    log(f"  {drawn_text(lab.lua('return LABX.barriersDrawn()'))}")
                for bt in [b for b, t in gate_check.items() if time.time() >= t]:
                    del gate_check[bt]
                    log(f"  gates 3 s after the {('blue' if bt == 0 else 'pink')} barrier went DOWN: {read_gates()}")
                last_cy, last_vy = (st['core']['p'][1], st['core']['v'][1])
                last_k = st['core'].get('last') or last_k
                v = st['core']['v']
                still = still + STEP if (v[0] ** 2 + v[1] ** 2) ** 0.5 < 5 else 0.0
                if still >= r.sim.c.stall_nudge_after > 0 and (r.sim.c.stall_nudge_repeat or not nudged):
                    sp, (px, py) = (r.sim.c.stall_nudge_speed, st['core']['p'][:2])
                    d = (px ** 2 + py ** 2) ** 0.5
                    stuck = stuck + 1 if nudge_at is not None and ((px - nudge_at[0]) ** 2 + (py - nudge_at[1]) ** 2) ** 0.5 < NUDGE_STUCK else 0
                    nudge_at = (px, py)
                    if NUDGE_GOALWARD and stuck:
                        side = random.choice((1.0, -1.0)) if abs(py) <= r.sim.c.stall_nudge_mid else -1.0 if py > 0 else 1.0
                        sp = sp * min(1 + stuck, 3)
                        vx, vy, where = (0.0, side * sp, f"toward the {('+y' if side > 0 else '-y')} goal, rest {stuck + 1} in a row at the same spot")
                    elif NUDGE_GOALWARD and abs(py) <= r.sim.c.stall_nudge_mid:
                        side = random.choice((1.0, -1.0))
                        vx, vy, where = (0.0, side * sp, f"toward the {('+y' if side > 0 else '-y')} goal off the midline")
                    elif r.sim.c.stall_nudge_center and d > 1:
                        vx, vy, where = (-px / d * sp, -py / d * sp, f'toward the centre from {d:.0f} away')
                    else:
                        side = random.choice((1.0, -1.0))
                        vx, vy, where = (side * sp, 0.0, 'up' if side > 0 else 'down')
                    lab.lua(f"local r = LABX.core(LABX.ctx()); if r then LABX.setVelocity(r, {vx:.1f}, {vy:.1f}) end; return 'ok'")
                    log(f"  the core lay still {still:.0f} s: nudged {where} at {sp:.0f} u/s{(' (again)' if nudged else '')}")
                    nudged, still = (True, 0.0)
                    S['nudges'] = S.get('nudges', 0) + 1
                    nudge_dump(r, st)
                if not r.read(st):
                    if r.patience():
                        if not r.gone_logged:
                            r.gone_logged = True
                            log(f"  {', '.join(r.gone_keys)} not in the game's list (a respawn?): waiting up to {r.sim.c.respawn + 6:.0f} s before new bots")
                        time.sleep(STEP)
                        st, read_at = (self.look(plain), time.time())
                        continue
                    log('  a bot went missing: new bots')
                    r.gone_logged = False
                    r.setup()
                    lab.lua('LABX.watchMode()')
                    self.pup_start('b')
                    st = self.look(plain)
                    read_at = time.time()
                    continue
                while r.held_log:
                    k0, struck, secs = r.held_log.pop(0)
                    S['held'] = S.get('held', 0) + 1
                    S['held_struck'] = S.get('held_struck', 0) + struck
                    log(f"  {k0} held the core after its burst: {('STRUCK it' if struck else 'did not strike it')} ({secs:.1f} s)")
                while r.ko_start:
                    k0, snap = r.ko_start.pop(0)
                    if snap:
                        spd = (snap['v'][0] ** 2 + snap['v'][1] ** 2) ** 0.5
                        log(f"  KO start: {who(k0)} last seen at {snap['p'][0]},{snap['p'][1]} moving {spd:.0f} u/s, stagger bar {snap['stag']:.0%}{(', staggered' if snap['staggered'] else '')}{(', knocked back' if snap['kb'] else '')} ({time.time() - snap['t']:.1f} s before)")
                    with open(MATCHES / 'kos.jsonl', 'a') as f:
                        f.write(json.dumps(dict(t=time.time(), key=k0, who=who(k0), snap=snap), default=str) + '\n')
                while r.ko_done:
                    k0, secs = r.ko_done.pop(0)
                    S['kos'] = S.get('kos', 0) + 1
                    S['ko_secs'] = S.get('ko_secs', 0.0) + secs
                    log(f'  KO: {who(k0)} out {secs:.1f} s (brain read {r.sim.c.respawn:.1f} s)')
                while r.respawn_log:
                    k0, at, home = r.respawn_log.pop(0)
                    log(f"  respawn: {who(k0)} came back at {at[0]},{at[1]}; put on the map's respawn point {home[0]},{home[1]}")
                while r.xp_log:
                    k0, gain, pts = r.xp_log.pop(0)
                    log(f'  XP: {who(k0)} +{gain:.0f} (now {pts:.0f} points)')
                while r.gone_done:
                    ks, secs = r.gone_done.pop(0)
                    log(f"  {', '.join(ks)} back in the game's list after {secs:.1f} s")
                    r.gone_logged = False
                self.view['down'] = [(side, name, time.time() + left, tot) for side, name, left, tot in r.down()]
                orders, _ = r.decide()
                seen = st
                step = None
                if rx is not None and reflex.QUEUE:
                    lines = rx.queue(orders, float(st['clock']), r.dead_since)
                    left = look + STEP - time.time()
                    S['late'] += left < 0
                    time.sleep(max(0.0, left))
                    look = time.time()
                    step = f'return LABX.pupStep({{}}, {{{cast_line(lines)}}})'
                elif rx is not None:
                    rx.hold(orders, read_at, r.dead_since)
                    while (at := rx.own_send(time.time(), look + STEP)) is not None:
                        time.sleep(max(0.0, at - time.time()))
                        out = rx.take(time.time())
                        got = lab.lua(f'return LABX.pupSend({{{cast_line(out)}}})')
                        rx.result(out, got.get('cast') or {} if isinstance(got, dict) else {}, time.time())
                    left = look + STEP - time.time()
                    S['late'] += left < 0
                    time.sleep(max(0.0, left))
                    look = time.time()
                    orders = rx.take(look)
                st = self.look(step or f'return LABX.pupStep({{{cast_line(orders)}}})')
                self.speed.look(st)
                cast = st.get('cast') or {}
                if rx is not None:
                    read_at = time.time()
                    if step:
                        rx.looked(float(st['clock']), st.get('pressed') or [], st.get('waiting') or [])
                    else:
                        rx.result(orders, cast, read_at)
                    orders, cast = rx.report()
                if r.human:
                    r.human_cast(seen, st, orders, cast)
                    self.looks_log(r, st, orders, cast)
                try:
                    now_t = time.time()
                    for key, o in orders.items():
                        if o[2] > 0 and str(cast.get(key)) == 'True':
                            sent[key] = (now_t, int(o[2]), float(o[3]), float(o[4]))
                    ring.append(dict(t=round(now_t, 3), late=round(now_t - tick, 3), core=seen.get('core'), chars=[[c.get('key'), c.get('p'), c.get('v'), c.get('yaw')] for c in seen.get('chars', [])], orders={k: [float(x) for x in o] for k, o in orders.items()}, cast=cast))
                    sender_pp = sender
                    cv = (st.get('core') or {}).get('v')
                    lk = None
                    if cv and cv_prev and (math.hypot(cv[0] - cv_prev[0], cv[1] - cv_prev[1]) > 300):
                        cp = st['core']['p']
                        pos = {c.get('key'): c.get('p') for c in st.get('chars', [])}
                        cand = sorted(((math.hypot(pos[k][0] - cp[0], pos[k][1] - cp[1]), k) for k, s_ in sent.items() if now_t - s_[0] < 0.6 and pos.get(k)))
                        cand = [c for c in cand if c[0] < 350]
                        if cand:
                            sender = lk = cand[0][1]
                        near_wall = abs(cp[1]) > 850 or abs(cp[0]) > 650
                        if BOUNCE_BY_INCOMING and near_wall and cv_prev and wall_reflection(cv_prev, cv, abs(cp[0]) > 650, abs(cp[1]) > 850):
                            S['bounced'] = S.get('bounced', 0) + 1
                            raise StopIteration
                        other = lk and next((k for _, k in cand[1:] if off_aim(sent[k][2:], cv, near_wall) < 15), None)
                        if lk is not None and other and (off_aim(sent[lk][2:], cv, near_wall) > 30):
                            S['others'] = S.get('others', 0) + 1
                            sender = lk = other
                        if lk is not None and side_of(lk) is not None:
                            _, slot, ax, ay = sent.pop(lk)
                            sp = math.hypot(cv[0], cv[1])
                            ang = math.degrees(math.acos(max(-1.0, min(1.0, (ax * cv[0] + ay * cv[1]) / max(sp * math.hypot(ax, ay), 1e-06)))))
                            back = -cv[1] if side_of(lk) == 0 else cv[1]
                            home = back > 0.5 * sp and sp > 300
                            off_x = math.degrees(math.acos(max(-1.0, min(1.0, (-ax * cv[0] + ay * cv[1]) / max(sp, 1e-06)))))
                            off_y = math.degrees(math.acos(max(-1.0, min(1.0, (ax * cv[0] - ay * cv[1]) / max(sp, 1e-06)))))
                            if BOUNCE_BY_INCOMING and ang > 30 and cv_prev and speed_kept(cv_prev, cv):
                                S['bounced'] = S.get('bounced', 0) + 1
                                raise StopIteration
                            if ang > 30 and min(off_x, off_y) < 12 and (abs(cp[1]) > 850 or abs(cp[0]) > 650):
                                S['bounced'] = S.get('bounced', 0) + 1
                                raise StopIteration
                            S['touches'] = S.get('touches', 0) + 1
                            S['off_aim'] = S.get('off_aim', 0) + (ang > 90)
                            S['sent_home'] = S.get('sent_home', 0) + home
                            if ang > 90 or home:
                                me = pos.get(lk) or [0, 0]
                                log(f"  touch {who(lk)} slot {slot}: core {sp:.0f} u/s, {ang:.0f} deg off its aim{(', toward its OWN goal' if home else '')} (core at {cp[0]:.0f},{cp[1]:.0f}; it at {me[0]:.0f},{me[1]:.0f}; aim {ax:.2f},{ay:.2f})")
                except StopIteration:
                    pass
                except Exception as e:
                    log(f'  touch log error: {e!r}')
                cv_prev = (st.get('core') or {}).get('v')
                self.burst_watch(orders, cast, seen, st, S)
                if any((t <= still < t + STEP * 1.5 for t in (2.0, 3.0, 4.0))):
                    self.stall_look(orders, cast, seen, r)
                r.landed(orders, cast)
                if JUGG_LOG:
                    try:
                        self.jugg_watch(jw, r, orders, cast, st, S)
                    except Exception as e:
                        log(f'  jugg log error: {e!r}')
                if EVADE_LOG:
                    try:
                        self.evade_watch(ew, r, orders, cast, seen, st)
                    except Exception as e:
                        log(f'  evade log error: {e!r}')
                if SHOT_LOG and sw is not None:
                    try:
                        self.shot_watch(sw, r, orders, cast, seen, st)
                    except Exception as e:
                        log(f'  shot log error (off for this round): {e!r}')
                        sw = None
                if THORN_LOG:
                    try:
                        self.thorn_watch(tw, r, orders, cast, st)
                    except Exception as e:
                        log(f'  thorn log error: {e!r}')
                chars = {c.get('key'): c for c in seen.get('chars', [])}
                for key, o in orders.items():
                    if o[2] > 0:
                        S['asked'] += 1
                        bad = cast_error(cast.get(key))
                        if bad:
                            S['asked'] -= 1
                            S['cast_errors'] = S.get('cast_errors', 0) + 1
                            if S['cast_errors'] <= 20:
                                log(f'  cast script error: {who(key)} slot {o[2]}: {bad[:300]}')
                            continue
                        no = str(cast.get(key)) != 'True'
                        S['refused'] += no
                        w = S.setdefault('by_slot', {}).setdefault((key, o[2]), [0, 0, 0, 0, 0])
                        w[0] += 1
                        if o[2] == 4 and (not no):
                            S['specials'] = S.get('specials', 0) + 1
                            me = (chars.get(key) or {}).get('p') or [0, 0]
                            far = f', rocket {o[5]:.0f} u ahead' if key in r.keys and r.names[r.keys.index(key)] == 'Luna' else ''
                            log(f'  special: {who(key)} at {me[0]:.0f},{me[1]:.0f} aiming {o[3]:.2f},{o[4]:.2f}{far}')
                        if no:
                            ch = chars.get(key, {})
                            cd = ch.get('cd') or [0] * 5
                            w[1] += 1
                            before = w[2] + w[3] + w[4]
                            w[2] += o[2] <= len(cd) and cd[o[2] - 1] > 0.05
                            w[3] += o[2] == 5 and (ch.get('en') or 0) < 25
                            w[4] += bool(ch.get('stun') or ch.get('dead') or ch.get('kbt', 0) > 0)
                            if w[2] + w[3] + w[4] == before and REFUSAL_DETAIL and (S.get('refl', 0) < 400):
                                S['refl'] = S.get('refl', 0) + 1
                                try:
                                    i = r.keys.index(key)
                                    log(f'  refused, no cause: {who(key)} ' + refusal_context(o[2], time.time(), S.setdefault('taken', {}), key, r.act[0, i].tolist(), ch, r.held))
                                except Exception as e:
                                    log(f'  refusal log error: {e!r}')
                        else:
                            S.setdefault('taken', {})[key] = (o[2], time.time())
                S['n'] += 1
                left_s = clock_left(time.time() - t_round)
                if left_s != shown:
                    shown = left_s
                    if left_s > 0:
                        lab.lua(f"LABX.clock({left_s}); return 'ok'")
                    else:
                        got = lab.lua('return LABX.overtime(true)')
                        S['overtimes'] = S.get('overtimes', 0) + 1
                        if 'effect' in str(got):
                            log(f'  overtime: {got}')
                cy = st['core']['p'][1] if st.get('core') else 0
                cur_core = st['core']['p'][:2] if st.get('core') else None
                cur_v = (st['core'].get('v') or [0, 0])[:2] if st.get('core') else None
                side = None
                if GOAL_BY_GAME:
                    xc = goal_cross(prev_core, cur_core)
                    if xc is not None:
                        side = 1 if cur_core[1] > 0 else -1
                        log(f'  goal: the core crossed the line at x {xc:.0f} (mouth +-{MOUTH_HALF:.0f})')
                    else:
                        side = goal_reserve(prev_core, prev_v, cur_core, cur_v)
                        if side is not None:
                            log(f'  goal: the game served the core again at the midline (it was at {prev_core[0]:.0f},{prev_core[1]:.0f}, speed y {prev_v[1]:.0f}, one poll before)')
                    prev_core, prev_v = (cur_core, cur_v)
                elif abs(cy) > 1420:
                    side = 1 if cy > 0 else -1
                if side is not None:
                    S['rnd'] += 1
                    self.hold(r)
                    lab.lua('return LABX.pupStop()')
                    scorer = goal_for(0 if side > 0 else 1)
                    time.sleep(GOAL_PAUSE)
                    return scorer
                if time.time() - t_round > ROUND_CAP:
                    S['stalls'] += 1
                    S['rnd'] += 1
                    self.hold(r)
                    core = st.get('core') or {}
                    log(f"  ROUND CUT at {ROUND_CAP:.0f} s with no goal (no point given; core at {[round(v) for v in (core.get('p') or [0, 0])[:2]]}, barriers {bar_text(st.get('bar'))} | {read_gates()})")
                    return None
                self.view['match'] = self.lines(r, st, self.brain, self.stage, self.points, self.sets, S, t_round, self.t_match)
                if rx is not None:
                    continue
                left = STEP - (time.time() - tick)
                if left > 0:
                    time.sleep(left)
                else:
                    S['late'] += 1
        finally:
            if tab_until:
                lab.lua('return LABX.tab(false)')
            lab.lua('return LABX.pupStop()')
            if TIDY:
                log(f"  {lab.lua('return LABX.tidy()')}; the game {lab.game_mem_mb()} MB")

    def evade_watch(self, ew, r, orders, cast, seen, st):
        for text in evade_events(ew, r.keys, r.names, orders, cast, seen, st, time.time())[0]:
            log(text)

    def shot_watch(self, sw, r, orders, cast, seen, st):
        taken = []
        for key, o in orders.items():
            if str(cast.get(key)) != 'True' or key not in r.keys:
                continue
            if o[2] == 1:
                taken.append((key, 'strike', o[3], o[4]))
            elif o[2] == 5:
                me = next((c for c in seen.get('chars', []) if c.get('key') == key), {})
                if (me.get('en') or 0) >= (me.get('maxen') or 75.0) - 0.5:
                    taken.append((key, 'burst', o[3], o[4]))
        half = len(r.keys) // 2

        def kb_of(key):
            i = r.keys.index(key)
            return (float(r.sim.core_kb[0, i, 0]), bool(float(r.sim.s['control'][0, i]) > 0))
        side_of = lambda k: (0 if r.keys.index(k) < half else 1) if k in r.keys else None
        for text in sw.step(time.time(), taken, seen, st, side_of, kb_of):
            log(text)

    def thorn_watch(self, tw, r, orders, cast, st):
        now = time.time()
        for key, o in orders.items():
            if o[2] == 4 and str(cast.get(key)) == 'True' and (key in r.keys) and (r.names[r.keys.index(key)] == 'Estelle'):
                tw[key] = dict(t=now, aim=math.degrees(math.atan2(o[4], o[3])), h=set(), n=0)
        for key, d in list(tw.items()):
            for th in st.get('th') or []:
                v = th.get('v') or [0, 0]
                if th.get('k') == 'thorn' and th.get('o') == key and (math.hypot(v[0], v[1]) > 500):
                    off = (math.degrees(math.atan2(v[1], v[0])) - d['aim'] + 180) % 360 - 180
                    d['h'].add(round(off * 2) / 2)
                    d['n'] += 1
            if now - d['t'] > THORN_WATCH_S:
                h = sorted(d['h'])
                side = '' if not h else ' (outer thorn NEGATIVE: files as read, sim fan mirrored)' if h[0] < -15 and h[-1] < 15 else ' (outer thorn POSITIVE: sim fan right)' if h[-1] > 15 and h[0] > -15 else ''
                log(f"  thorns: {key} Estelle aim {d['aim']:.0f}, headings off the aim {h} ({d['n']} reads){side}")
                del tw[key]

    def jugg_watch(self, jw, r, orders, cast, st, S):
        now, chars = (time.time(), {c.get('key'): c for c in st.get('chars', [])})
        half = len(r.keys) // 2
        info = jw.info
        for i, key in enumerate(r.keys):
            ch = chars.get(key)
            if r.names[i] != 'Luna' or not ch or (not ch.get('p')) or (not ch.get('v')):
                continue
            foe_keys = [k for j, k in enumerate(r.keys) if (j < half) != (i < half)]
            d = info.get(key)
            if d is not None and key in jw.on and (d['h1'] is not None or now - d.get('t', now) <= JUGG_UNSEEN_HIT):
                d['hits'] += jugg_confirm(key, foe_keys, d['chars'], chars, d['core'], st.get('core'))
                d['chars'], d['core'] = (chars, st.get('core'))
                if d['h1'] is None and math.hypot(ch['v'][0], ch['v'][1]) >= DASH_MIN_SPEED:
                    d['h1'] = math.degrees(math.atan2(ch['v'][1], ch['v'][0]))
            taken = int((orders.get(key) or [0, 0, 0])[2]) == 2 and str(cast.get(key)) == 'True'
            hurt = bool(ch.get('stun') or ch.get('dead') or ch.get('kbt', 0) > 0)
            was = jw.on.get(key)
            unseen = was is not None and was['first'] is None
            end = jw.step(key, now, taken, ch['p'][:2], ch['v'][:2], hurt)
            if unseen and end is None and (key not in jw.on or jw.on[key] is not was):
                d = info.pop(key, None) or dict(h1=None, hits=[])
                S['jugg_unseen'] = S.get('jugg_unseen', 0) + 1
                S['jugg_confirmed'] = S.get('jugg_confirmed', 0) + bool(d['hits'])
                log(f"  jugg unseen: {key} Luna at {ch['p'][0]:.0f},{ch['p'][1]:.0f}, no read faster than walking within {jw.give_up:.0f} s of the cast" + jugg_tail(d))
            ended = info.pop(key, None) if end is not None else None
            if taken:
                o = orders[key]
                p0, aim = (ch['p'][:2], [float(o[3]), float(o[4])])
                foes = [(k, chars[k]['p']) for k in foe_keys if k in chars and chars[k].get('p') and (not chars[k].get('dead'))]
                near = min(((k, math.hypot(q[0] - p0[0], q[1] - p0[1]), off_bearing(q[0] - p0[0], q[1] - p0[1], *aim)) for k, q in foes), key=lambda x: x[1], default=None)
                cp = (st.get('core') or {}).get('p')
                core = (math.hypot(cp[0] - p0[0], cp[1] - p0[1]), off_bearing(cp[0] - p0[0], cp[1] - p0[1], *aim)) if cp else None
                want = (getattr(r, 'want', None) or {}).get(key)
                info[key] = dict(aim=aim, h1=None, hits=[], chars=chars, core=st.get('core'), t=now)
                log('  ' + jugg_start_line(key, p0, float(ch.get('yaw') or 0.0), ch['v'][:2], aim, o[:2], want, near, core))
            if end is None:
                if key not in jw.on:
                    info.pop(key, None)
                continue
            p, h, dur, hurt = end
            foes = [chars[k]['p'] for j, k in enumerate(r.keys) if (j < half) != (i < half) and k in chars and chars[k].get('p') and (not chars[k].get('dead'))]
            enemy_d = min((math.hypot(q[0] - p[0], q[1] - p[1]) for q in foes), default=float('inf'))
            core = (st.get('core') or {}).get('p')
            core_d = math.hypot(core[0] - p[0], core[1] - p[1]) if core else float('inf')
            wall_d, solid_d = (outer_wall_gap(p, r.sim.c), solid_gap(r.sim, p))
            cause = jugg_cause(dur, enemy_d, wall_d, solid_d, hurt, core_d)
            S.setdefault('jugg_end', {})[cause] = S.get('jugg_end', {}).get(cause, 0) + 1
            d = ended or dict(aim=None, h1=None, hits=[])
            err = off_bearing(math.cos(math.radians(d['h1'])), math.sin(math.radians(d['h1'])), *d['aim']) if d.get('h1') is not None and d.get('aim') else None
            S['jugg_confirmed'] = S.get('jugg_confirmed', 0) + bool(d['hits'])
            log('  ' + jugg_line(key, p, h, dur, cause, enemy_d, wall_d, solid_d) + jugg_tail(d, err))

    def stall_look(self, orders, cast, seen, r=None):
        import math
        core = seen.get('core')
        if not core:
            return
        parts = []
        for ch in seen.get('chars', []):
            k = ch.get('key')
            if k not in orders:
                continue
            dx, dy = (core['p'][0] - ch['p'][0], core['p'][1] - ch['p'][1])
            d = (dx * dx + dy * dy) ** 0.5
            if d > 300:
                continue
            o = orders[k]
            to = math.atan2(dy, dx)
            ang = lambda x, y: '-' if abs(x) + abs(y) < 1e-06 else f'{abs((math.degrees(math.atan2(y, x) - to) + 180) % 360 - 180):.0f}'
            parts.append(f"{k} {d:.0f} away slot {o[2]}{(' taken' if str(cast.get(k)) == 'True' else ' refused' if o[2] else '')} move {ang(o[0], o[1])} aim {ang(o[3], o[4])}{(' STUNNED' if ch.get('stun') else '')}{(' KO' if ch.get('dead') else '')}" + (f' p1 {r.p_strike[r.keys.index(k)]:.2f} ok {r.strike_ok[r.keys.index(k)]:.0f}' if r is not None and r.p_strike is not None and (k in r.keys) else ''))
        clock = f" (clock {float(r.sim.s['time'][0]):.0f} s)" if r is not None else ''
        log(f'  core at rest{clock}; near it: ' + ('; '.join(parts) if parts else 'nobody within 300'))

    def burst_watch(self, orders, cast, seen, st, S):

        def gap(state, key):
            ch = next((c for c in state.get('chars', []) if c.get('key') == key), None)
            core = state.get('core')
            if not ch or not core:
                return None
            return ((ch['p'][0] - core['p'][0]) ** 2 + (ch['p'][1] - core['p'][1]) ** 2) ** 0.5

        def foe_gap(state, key):
            me = next((c for c in state.get('chars', []) if c.get('key') == key), None)
            side = key[:4]
            foes = [c for c in state.get('chars', []) if (c.get('key') or 'player')[:4] in ('blue', 'pink') and c['key'][:4] != side and (not c.get('dead'))]
            if not me or not foes:
                return None
            return round(min((((f['p'][0] - me['p'][0]) ** 2 + (f['p'][1] - me['p'][1]) ** 2) ** 0.5 for f in foes)))
        speed = lambda state: (lambda v: (v[0] ** 2 + v[1] ** 2) ** 0.5)(state['core']['v']) if state.get('core') else None
        now = time.time()
        pend = getattr(self, 'bursts', [])
        for b in pend:
            v = speed(st)
            if v is not None:
                b['min_v'] = min(b['min_v'], v)
            if (st.get('core') or {}).get('last') == b['key']:
                b['touched'] = True
        done = [b for b in pend if now - b['t'] > 0.5]
        self.bursts = [b for b in pend if now - b['t'] <= 0.5]
        for b in done:
            b['took'] = bool(b.get('touched'))
            S['bursts'] = S.get('bursts', 0) + 1
            S['burst_took'] = S.get('burst_took', 0) + b['took']
            with open(MATCHES / 'bursts.jsonl', 'a') as f:
                f.write(json.dumps({k: round(v, 1) if isinstance(v, float) else v for k, v in b.items()}) + '\n')
            log(f"  burst {b['key']}: core {b['d_seen']} away when decided, {b['d_cast']} at the cast, {('TAKEN' if b['took'] else 'missed')} (core {b['v_seen']} u/s; nearest enemy {b['foe']})")
        for key, o in orders.items():
            if o[2] == 5 and str(cast.get(key)) == 'True':
                me = next((c for c in seen.get('chars', []) if c.get('key') == key), {})
                en, top = (me.get('en'), me.get('maxen') or 75.0)
                if en is not None and en < top - 0.5:
                    S['evades'] = S.get('evades', 0) + 1
                    continue
                d0, d1, v0 = (gap(seen, key), gap(st, key), speed(seen))
                self.bursts.append(dict(t=now, key=key, d_seen=round(d0) if d0 is not None else None, d_cast=round(d1) if d1 is not None else None, v_seen=round(v0) if v0 is not None else None, min_v=speed(st) or 9000000000.0, foe=foe_gap(st, key), core_at=[round(x) for x in (st.get('core') or {}).get('p', [0, 0])[:2]], last0=(seen.get('core') or {}).get('last'), last1=(st.get('core') or {}).get('last'), touched=(st.get('core') or {}).get('last') == key and (seen.get('core') or {}).get('last') != key))

    def opening(self, r, draft):
        import torch
        from osbot.build import GEAR, POOL
        sim = r.sim
        draft.start(torch.ones(1, dtype=torch.bool))
        offer = [POOL[k] for k in draft.seen[0].nonzero().flatten().tolist()]
        picks = {r.keys[p]: POOL[int(sim.held[0, p].nonzero()[0])] for p in range(len(r.keys))}
        gear = {r.keys[p]: GEAR[int(g)] for p, g in enumerate(sim.gear[0].tolist()) if g >= 0}
        if r.human:
            return self.human_opening(r, offer, picks, gear)
        if gear:
            self.gear_draft(r, gear, r.keys)
        self.show_draft(r, offer, picks, r.keys, -1, 'opening', quiet=True, gear=gear)

    def intermission(self, r, draft, winner):
        import torch
        from osbot.build import POOL
        sim = r.sim
        self.view['down'] = []
        before_seen, before_held = (draft.seen[0].clone(), sim.held[0].clone())
        draft._intermission(torch.tensor([0]), torch.tensor([winner]))
        offer = [POOL[k] for k in (draft.seen[0] & ~before_seen).nonzero().flatten().tolist()]
        new = sim.held[0] & ~before_held
        picks = {r.keys[p]: POOL[int(new[p].nonzero()[0])] for p in range(len(r.keys)) if new[p].any()}
        order = sorted(picks, key=lambda k: draft.slot.get((0, r.keys.index(k), POOL.index(picks[k])), 99))
        if r.human:
            order = order if r.human in order else order + [r.human]
            final = self.human_draft(r, offer, picks, order, 1, 'intermission')
            return self.keep_picks(r, picks, final)
        self.show_draft(r, offer, picks, order, 1, 'intermission')

    def human_opening(self, r, offer, picks, gear):
        import torch
        from osbot.build import GEAR, GEAR_FORWARD, GEAR_GOALIE
        from osbot.exclusions import GEAR_TD
        me, bots = (r.human, [k for k in r.keys if k != r.human])
        self.wait_front()
        i = r.keys.index(me)
        theirs = {k: g for k, g in gear.items() if k != me}
        if theirs:
            self.gear_draft(r, theirs, list(theirs))
        mine = [GEAR[j] if isinstance(j, int) else j for j in (GEAR_GOALIE if i == 0 else GEAR_FORWARD)]
        got = self.human_draft(r, mine, {me: gear[me]} if me in gear else {}, [me], -1, 'your gear', GEAR_TD).get(me)
        if got in GEAR:
            g = r.sim.gear.clone()
            g[0, i] = GEAR.index(got)
            r.sim.set_builds(r.sim.held.clone(), g)
        final = self.human_draft(r, offer, picks, bots + [me], -1, 'opening')
        self.keep_picks(r, picks, final)

    @staticmethod
    def keep_picks(r, planned, final):
        from osbot.build import POOL
        held = r.sim.held.clone()
        for k in set(planned) | set(final):
            if planned.get(k) != final.get(k):
                p = r.keys.index(k)
                if planned.get(k):
                    held[0, p, POOL.index(planned[k])] = False
                if final.get(k):
                    held[0, p, POOL.index(final[k])] = True
        r.sim.set_builds(held)

    def human_draft(self, r, offer, picks, order, each, what, td=None):
        from osbot.exclusions import TD_ID
        td = td or TD_ID
        me, name_of, turns = (r.human, {td[a]: a for a in offer if a in td}, each == 1)
        start, at = H.turn_times(order, me, 2, turns)
        q = lambda xs: '{' + ','.join((json.dumps(x) for x in xs)) + '}'
        lab.lua(f'return LABX.draftOpen({q(name_of)}, {(each if turns else len(r.keys))}, {q(order)}, {q(at)}, 0)')
        time.sleep(0.5)
        log(f"  {what}: {lab.lua('return LABX.draftShow()')}; offered {', '.join(name_of.values())}")
        lab.lua(f"LABX.clock({start}); return 'ok'")
        time.sleep(1)
        log(f"  {what}: {lab.lua('return LABX.draftTidy()')} cards on screen")
        time.sleep(1)
        for k, t in zip(order, at):
            lab.lua(f"LABX.clock({t}); return 'ok'")
            time.sleep(0.6)
            if k == me:
                early = '' if lab.lua(f'return LABX.picked({json.dumps(me)})') else str(lab.lua('return LABX.wanted()') or '')
                if early and str(lab.lua(f'return LABX.draftPick({json.dumps(me)}, {json.dumps(early)})')).lower() == 'true':
                    log(f'  {what}: chosen before his turn')
                got = self.wait_pick(me, t, turns)
                if not got:
                    late = str(lab.lua('return LABX.wanted()') or '')
                    if late in name_of and str(lab.lua(f'return LABX.draftPick({json.dumps(me)}, {json.dumps(late)})')).lower() == 'true':
                        got = late
                if not got and td.get(picks.get(me)):
                    lab.lua(f'return LABX.draftPick({json.dumps(me)}, {json.dumps(td[picks[me]])})')
                    log(f"  {what}: no click in {H.PICK_TIME} s, the draft's own choice went in")
                elif got:
                    picks = H.settle(picks, me, name_of[got], turns)
                    log(f'  {what}: he took {name_of[got]}')
            elif td.get(picks.get(k)):
                got = str(lab.lua(f'return LABX.draftPick({json.dumps(k)}, {json.dumps(td[picks[k]])})'))
                if got.lower() != 'true':
                    log(f'  {what}: {k} {picks[k]} [{got}]')
                time.sleep(1.0 if turns else 0.0)
        time.sleep(1.0)
        lab.lua('return LABX.draftClose()')
        time.sleep(0.5)
        log(f'  {what}, equipped: ' + '; '.join((f"{k} {lab.lua(f'return LABX.equipped({json.dumps(k)})')}" for k in order)))
        return picks

    def wait_front(self):
        front = lambda: (lambda g: g is not None and user32.GetForegroundWindow() == g)(game_window())
        if not front():
            log('  play mode: waiting for the game window to be in front')
            while not self.stop and (not front()):
                time.sleep(0.3)
            time.sleep(1.5)
        log('  play mode: he is in the game')

    def wait_pick(self, me, t, turns):
        t0, put = (time.time(), 0.0)
        while time.time() - t0 < H.PICK_TIME and (not self.stop) and (not STOP.exists()):
            got = str(lab.lua(f'return LABX.picked({json.dumps(me)})') or '')
            if got:
                return got
            if lab.lua('return LABX.leave') is True:
                raise Left
            if time.time() - put >= 0.8:
                put = time.time()
                lab.lua(f"LABX.clock({H.turn_clock(t, put - t0, 2, turns)}); return 'ok'")
            time.sleep(0.2)
        return ''

    def gear_draft(self, r, gear, order):
        from osbot.exclusions import GEAR_TD
        first = DRAFT_TIME - 3
        gids = sorted({GEAR_TD[g] for g in gear.values()})
        lab.lua(f"return LABX.draftOpen({{{','.join((repr(i) for i in gids))}}}, -1, {{{','.join((repr(k) for k in order))}}}, {first}, 0)")
        lab.lua('return LABX.draftHide()')
        lab.lua(f"LABX.clock({first}); return 'ok'")
        said = [f"{k} {lab.lua(f'return LABX.draftPick({k!r}, {GEAR_TD[g]!r})')}" for k, g in gear.items()]
        time.sleep(0.5)
        lab.lua('return LABX.draftClose()')
        log('  gear draft picks: ' + '; '.join(said))

    def show_draft(self, r, offer, picks, order, each, what, quiet=False, gear=None):
        from osbot.exclusions import TD_ID
        ids = [TD_ID[a] for a in offer if a in TD_ID]
        missing = [a for a in offer if a not in TD_ID]
        if missing:
            log(f'  {what}: no game asset for {missing}')
        self.view['match'] = [f'DRAFT ({what})', '  offered: ' + ', '.join(offer)]
        first, gap = (DRAFT_TIME - 3, 0 if quiet else 2)
        lab.lua(f"return LABX.draftOpen({{{','.join((repr(i) for i in ids))}}}, {each}, {{{','.join((repr(k) for k in order))}}}, {first}, {gap})")
        if not quiet:
            time.sleep(0.5)
            got = str(lab.lua('return LABX.draftShow()'))
            m = re.search('on screen (\\d+), nested (\\d+), added (\\d+)', got)
            log(f'  {what}: {got}' + ('' if m and sum(map(int, m.groups())) else ' DRAFT NOT SHOWN'))
        if quiet:
            lab.lua('return LABX.draftHide()')
            lab.lua(f"LABX.clock({first}); return 'ok'")
            for k in order:
                a = picks.get(k)
                if a in TD_ID:
                    got = lab.lua(f"return LABX.draftPick('{k}', '{TD_ID[a]}')")
                    self.view['match'].append(f'  {k} ({r.names[r.keys.index(k)]}): {a}' + ('' if str(got) == 'true' else f' [{got}]'))
            for k, g in (gear or {}).items():
                self.view['match'].append(f'  {k} gear: {g}')
            time.sleep(0.5)
            lab.lua('return LABX.draftClose()')
            log(f'  {what} pick: ' + ', '.join((f'{k} {picks.get(k)}' + (f' + {gear[k]}' if gear and k in gear else '') for k in order)))
            if gear:
                log('  equipped: ' + '; '.join((f"{k} {lab.lua(f'return LABX.equipped({k!r})')}" for k in order)))
            return
        lab.lua(f"LABX.clock({DRAFT_TIME}); return 'ok'")
        time.sleep(2.5)
        for i, k in enumerate(order):
            t = first - gap * i
            lab.lua(f"LABX.clock({t}); return 'ok'")
            time.sleep(0.8)
            a = picks.get(k)
            if a in TD_ID:
                got = lab.lua(f"return LABX.draftPick('{k}', '{TD_ID[a]}')")
                self.view['match'].append(f'  {k} ({r.names[r.keys.index(k)]}): {a}' + ('' if str(got) == 'true' else f' [{got}]'))
            time.sleep(gap - 0.8)
        time.sleep(2)
        lab.lua('return LABX.draftClose()')
        log(f'  {what} draft: ' + ', '.join((f'{k} {picks.get(k)}' for k in order)))
        time.sleep(1)

    @staticmethod
    def lines(r, st, name, stage, points, sets, S, t_round, t_match):
        el = time.wall() - t_match
        cv = st.get('core', {}).get('v', [0, 0])
        idle = time.time() - r.last_touch
        out = [f"MATCH  {lab.MAP_NAMES[stage]} · sets {sets[0]}–{sets[1]} · goals {points[0]}–{points[1]} · round {S['rnd']} · {time.time() - t_round:.0f} s" + (f" · {S['stalls']} stalled" if S['stalls'] else ''), f"  brain {name}/latest.pt · {S['n'] / max(el, 1e-09):.1f} decisions/s · late {S['late'] / max(S['n'], 1):.0%} · casts refused {S['refused']}/{S['asked']}", f'  core {(cv[0] ** 2 + cv[1] ** 2) ** 0.5:.0f} u/s · last touch {idle:.1f} s ago']
        chars = {c.get('key'): c for c in st.get('chars', [])}
        for side in ('blue', 'pink'):
            parts = []
            for i, key in enumerate(r.keys):
                if not key.startswith(side):
                    continue
                c = chars.get(key, {})
                bar = max(0.0, 1 - c.get('dmg', 0) / max(c.get('maxdmg', 1), 1))
                cd = c.get('cd') or [0] * 5
                ready = ''.join((m if cd[j] <= 0 else '·' for m, j in zip('SPDX', (0, 2, 1, 3))))
                state = 'KO' if c.get('dead') else 'stag' if c.get('stag') else f'{bar:.0%}'
                parts.append(f"{r.names[i][:3]} {state:>4} E{c.get('en', 0):>3.0f} {ready}")
            out.append(f'  {side}: ' + '  |  '.join(parts))
        out.append('  (stagger bar left, energy, ready: S strike, P primary, D secondary, X special; Tab: awakenings)')
        return out

def guide_off():
    q = "local w = nil; for _, b in ipairs(FindAllOf('Border') or {}) do if b:GetFName():ToString() == 'OmegaPractice_card' then w = b end end; return w and w:GetVisibility() or -1"
    for _ in range(2):
        if lab.lua(q) in (-1, 1, 2):
            return
        lab.op('help')
        time.sleep(1.5)
user32 = ctypes.windll.user32
GWL_EXSTYLE = -20
WS_EX = 524288 | 32 | 128 | 134217728
KEY = '#010203'

def sound_on(want=-1.0):
    g = game_window()
    behind = g is not None and user32.GetForegroundWindow() != g
    if behind:
        user32.PostMessageW(g, 28, 1, 0)
        time.sleep(0.5)
    try:
        said = lab.lua(f'return LABX.sound({SOUND}, {want})')
    finally:
        for _ in range(4):
            if not behind or user32.GetForegroundWindow() == g:
                break
            user32.PostMessageW(g, 28, 0, 0)
            time.sleep(0.7)
            if float(lab.lua('return FindFirstOf("PMGameInstance"):GetMasterVolumePercent()') or 0) <= 0:
                break
            user32.PostMessageW(g, 28, 1, 0)
            time.sleep(0.3)
    return said

def game_window():
    found = []
    buf = ctypes.create_unicode_buffer(256)

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        user32.GetClassNameW(hwnd, buf, 256)
        if buf.value == 'UnrealWindow' and user32.IsWindowVisible(hwnd):
            user32.GetWindowTextW(hwnd, buf, 256)
            if buf.value.startswith('OmegaStrikers'):
                found.append(hwnd)
        return True
    user32.EnumWindows(each, 0)
    return found[0] if found else None

def click_through(win):
    win.overrideredirect(True)
    win.attributes('-topmost', True)
    win.attributes('-transparentcolor', KEY)
    win.attributes('-alpha', 0.9)
    win.configure(bg=KEY)
    win.update_idletasks()
    hwnd = user32.GetParent(win.winfo_id())
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, user32.GetWindowLongW(hwnd, GWL_EXSTYLE) | WS_EX)
RESPAWN_W, RESPAWN_ROW, RESPAWN_COL = (190, 26, {0: '#3b82f6', 1: '#ec4899'})

def respawn_rows(down, now):
    out = {0: [], 1: []}
    for side, name, until, total in down:
        left = max(0.0, until - now)
        out[side].append((name, left, left / total if total else 0.0, f'{name}  {left:.1f}'))
    for rows in out.values():
        rows.sort(key=lambda r: -r[1])
    return out

class RespawnBar:

    def __init__(self, live, root):
        self.live = live
        self.win = tk.Toplevel(root)
        click_through(self.win)
        self.cv = tk.Canvas(self.win, width=2 * RESPAWN_W + 24, height=3 * RESPAWN_ROW + 4, bg=KEY, highlightthickness=0)
        self.cv.pack()
        self.win.withdraw()
        self.shown = False

    def draw(self, g, front):
        rows = respawn_rows(self.live.view.get('down', []), time.time())
        show = front and (rows[0] or rows[1])
        if show != self.shown:
            (self.win.deiconify if show else self.win.withdraw)()
            self.shown = show
        if not show:
            return
        rect = wintypes.RECT()
        user32.GetWindowRect(g, ctypes.byref(rect))
        w = 2 * RESPAWN_W + 24
        self.win.geometry(f'+{(rect.left + rect.right - w) // 2}+{rect.top + int((rect.bottom - rect.top) * 0.11)}')
        self.cv.delete('all')
        for side in (0, 1):
            x0 = 0 if side == 0 else RESPAWN_W + 24
            for j, (name, left, share, label) in enumerate(rows[side][:3]):
                y = j * RESPAWN_ROW
                self.cv.create_rectangle(x0, y, x0 + RESPAWN_W, y + RESPAWN_ROW - 3, fill='#101418', outline=RESPAWN_COL[side])
                fill = RESPAWN_W * (1 - share)
                self.cv.create_rectangle(x0, y, x0 + fill, y + RESPAWN_ROW - 3, fill=RESPAWN_COL[side], outline='')
                self.cv.create_text(x0 + 8, y + (RESPAWN_ROW - 3) / 2, text=name, anchor='w', fill='#ffffff', font=('Consolas', 10, 'bold'))
                self.cv.create_text(x0 + RESPAWN_W - 8, y + (RESPAWN_ROW - 3) / 2, text=f'{left:.1f} s', anchor='e', fill='#ffffff', font=('Consolas', 11, 'bold'))

class Overlay:

    def __init__(self, live):
        self.live = live
        self.root = tk.Tk()
        self.text = tk.Label(self.root, justify='left', anchor='nw', font=('Consolas', 10), fg='#e8e8e8', bg='#101418', padx=10, pady=8)
        self.text.pack(anchor='nw')
        click_through(self.root)
        self.bar = RespawnBar(live, self.root)
        self.train, self.train_at, self.shown = ([], 0.0, True)
        self.tick()
        self.tick_bar()

    def tick_bar(self):
        if self.live.stop or STOP.exists():
            return
        try:
            g = game_window()
            self.bar.draw(g, g is not None and user32.GetForegroundWindow() == g)
        except Exception as e:
            if not getattr(self, 'bar_err', False):
                self.bar_err = True
                log(f'  respawn bar error: {e!r}')
        self.root.after(100, self.tick_bar)

    def tick(self):
        if self.live.stop or STOP.exists():
            self.live.stop = True
            self.root.after(1500, self.root.destroy)
            return
        g = game_window()
        front = g is not None and user32.GetForegroundWindow() == g
        want = front and INFO_PANEL
        if want != self.shown:
            (self.root.deiconify if want else self.root.withdraw)()
            self.shown = want
        if want:
            rect = wintypes.RECT()
            user32.GetWindowRect(g, ctypes.byref(rect))
            self.root.geometry(f'+{rect.left + 16}+{rect.top + 16}')
            if time.time() - self.train_at > 5:
                self.train, self.train_at = (training(self.live.name()), time.time())
            head = 'osBot live · the brain in training, playing in the real game'
            self.text.configure(text='\n'.join([head, ''] + self.train + [''] + self.live.view['match']))
        self.root.after(250, self.tick)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default=None, help='the training run to show (default: the one that wrote last)')
    ap.add_argument('--shown', default=None, help='the run to show until a new one has trained an hour (default: newest latest.pt)')
    ap.add_argument('--maps', default='1,2,3,4,5,6,7,8,9', help='arenas in turn, 1 Ahten City ... 9 Taiko Temple')
    ap.add_argument('--trace', default=None, help='write every frame of each round to matches/<TRACE>_<map>_rNN.jsonl (default: off)')
    ap.add_argument('--greedy', action='store_true', help="always the brain's top choice (default: sampled, as in training)")
    ap.add_argument('--stop', action='store_true', help='stop a running viewer')
    ap.add_argument('--next', action='store_true', help='stop a running viewer once the match it is playing is over')
    ap.add_argument('--no-restart', action='store_true', help='never launch or restart the game; stop if it closes (default: off)')
    ap.add_argument('--sound', type=float, default=-1.0, help="the game's master volume in percent, 0 = silent (default: as set in the game, 50 if that is 0)")
    ap.add_argument('--play', default=None, metavar='STRIKER[:ROLE]', help='play mode: you hold a blue seat as this striker, e.g. Estelle:M (default role M), the bots the other five (default: off)')
    a = ap.parse_args()
    if a.next:
        MATCHES.mkdir(exist_ok=True)
        NEXT.touch()
        return
    if a.stop:
        MATCHES.mkdir(exist_ok=True)
        STOP.touch()
        return
    STOP.unlink(missing_ok=True)
    NEXT.unlink(missing_ok=True)
    lab.VIEWER = True
    lab.PID.parent.mkdir(exist_ok=True)
    lab.PID.write_text(str(os.getpid()))
    live = Live(a.run, [int(m) for m in a.maps.split(',')], a.greedy, a.trace)
    live.shown = a.shown
    live.no_restart = a.no_restart
    live.sound = a.sound
    if a.play:
        name, _, role = a.play.partition(':')
        live.play = (name, (role or 'M').upper())
    log(f"live viewer on: run {a.run or '(newest)'}, maps {a.maps}")
    threading.Thread(target=live.loop, daemon=True).start()
    try:
        Overlay(live).root.mainloop()
    finally:
        lab.PID.unlink(missing_ok=True)
    STOP.unlink(missing_ok=True)
    log('live viewer off')
    if live.relaunch:
        import subprocess
        import sys
        subprocess.Popen([sys.executable, '-m', 'tools.reallab.live', *sys.argv[1:]], cwd=str(Path(__file__).resolve().parents[2]), creationflags=134217728, close_fds=True)
if __name__ == '__main__':
    main()
