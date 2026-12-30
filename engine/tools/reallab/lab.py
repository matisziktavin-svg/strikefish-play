import contextlib
import json
import msvcrt
import re
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
GAME = Path(os.environ.get('OSBOT_GAME', 'C:\\Program Files (x86)\\Steam\\steamapps\\common\\OmegaStrikers'))
BIN = GAME / 'OmegaStrikers' / 'Binaries' / 'Win64'
MODS = BIN / 'ue4ss' / 'Mods'
LAB = MODS / 'OsBotLab'
OP_COMMANDS = MODS / 'OmegaPracticeHotkeys' / 'commands.txt'
APP_ID = 1869590
EXE = 'OmegaStrikers-Win64-Shipping.exe'
HERE = Path(__file__).resolve().parent
MOD_SRC = HERE / 'mod' / 'OsBotLab'
OP_RELEASE = Path(os.environ.get('OSBOT_OP_RELEASE', 'OmegaPractice_ENG'))
LUA = HERE / 'lua'
NO_WINDOW = 134217728

def game_running():
    out = subprocess.run(['tasklist', '/FI', f'IMAGENAME eq {EXE}', '/NH', '/FO', 'CSV'], capture_output=True, text=True, creationflags=NO_WINDOW).stdout
    return f'"{EXE.lower()}"' in out.lower()

def parse_mem_mb(tasklist_csv):
    for line in tasklist_csv.splitlines():
        cells = [c.strip('"') for c in line.split('","')]
        if cells and cells[0].lower().lstrip('"') == EXE.lower() and (len(cells) >= 5):
            digits = ''.join((ch for ch in cells[4] if ch.isdigit()))
            return int(digits) // 1024 if digits else None
    return None

def private_mb(pid):
    try:
        import psutil
        return psutil.Process(pid).memory_info().private // 2 ** 20
    except Exception:
        return None

def game_mem_mb():
    out = subprocess.run(['tasklist', '/FI', f'IMAGENAME eq {EXE}', '/NH', '/FO', 'CSV'], capture_output=True, text=True, creationflags=NO_WINDOW).stdout
    ws = parse_mem_mb(out)
    if ws is None:
        return None
    pid = next((line.split('","')[1] for line in out.splitlines() if line.lower().startswith(f'"{EXE.lower()}"')))
    return max(ws, private_mb(int(pid)) or 0)

def _powershell(script):
    r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', script], capture_output=True, text=True, creationflags=NO_WINDOW)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or r.stdout.strip())
    return r.stdout.strip()

def _manager(action):
    exe = OP_RELEASE / 'OmegaPractice_ENG.exe'
    backup = Path(os.environ['LOCALAPPDATA']) / 'OmegaPractice' / 'removed'
    return _powershell(f"$a=[Reflection.Assembly]::LoadFile('{exe}');$t=$a.GetType('OmegaPractice.Management.ManagerCore');$c=[Activator]::CreateInstance($t,@('{OP_RELEASE / 'data'}','{backup}',$null));$c.Run('{action}','{BIN}')")

def install():
    if game_running():
        raise SystemExit('close the game first')
    if not (BIN / 'dwmapi.dll').exists():
        print(_manager('Install'))
    if LAB.exists():
        shutil.rmtree(LAB)
    shutil.copytree(MOD_SRC, LAB)
    (LAB / 'enabled.txt').write_text('')
    print('OsBotLab installed at', LAB)

def update_lab():
    shutil.copytree(MOD_SRC, LAB, dirs_exist_ok=True)

def remove():
    if game_running():
        raise SystemExit('close the game first')
    if LAB.exists():
        shutil.rmtree(LAB)
    if (BIN / 'dwmapi.dll').exists():
        print(_manager('Remove'))

def launch(wait=True, timeout=240):
    if not game_running():
        os.startfile(f'steam://rungameid/{APP_ID}')
    if wait:
        t = time.time()
        while time.time() - t < timeout:
            if game_running() and ping(timeout=2):
                return True
            time.sleep(2)
        return False

def close():
    subprocess.run(['taskkill', '/IM', EXE], capture_output=True, creationflags=NO_WINDOW)
    for _ in range(30):
        if not game_running():
            return True
        time.sleep(1)
    subprocess.run(['taskkill', '/F', '/IM', EXE], capture_output=True, creationflags=NO_WINDOW)
    return not game_running()

class LuaError(RuntimeError):
    pass

class Online(LuaError):
    pass

@contextlib.contextmanager
def alone(wait):
    with open(LAB / 'lab.lock', 'a+b') as f:
        end = time.time() + wait
        while True:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.time() > end:
                    raise Refused(f'another program has been talking to the game for {wait:g} s: only one at a time')
                time.sleep(0.003)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)

def run_file(path, timeout=30):
    with alone(timeout + 1):
        return _run_file(path, timeout)
INLINE = os.environ.get('OSBOT_INLINE', '0') == '1'

def _run_file(path, timeout, code=None):
    rid = uuid.uuid4().hex[:12]
    out = LAB / 'outbox.txt'
    start = out.stat().st_size if out.exists() else 0
    with open(LAB / 'inbox.txt', 'ab') as f:
        if code is None:
            f.write(f'{rid} exec {Path(path).as_posix()}\n'.encode())
        else:
            f.write(f'{rid} run '.encode() + code.replace('\\', '\\\\').replace('\r', '\\r').replace('\n', '\\n').encode() + b'\n')
    t = asked = time.time()
    while time.time() - t < timeout:
        if time.time() - asked > 3:
            if not game_running():
                raise TimeoutError('no answer: the game was closed')
            asked = time.time()
        if out.exists() and out.stat().st_size > start:
            with open(out, 'rb') as f:
                f.seek(start)
                for line in f.read().decode('utf-8', 'replace').splitlines():
                    parts = line.split('\t', 2)
                    if len(parts) == 3 and parts[0] == rid:
                        text = parts[2].replace('\\n', '\n')
                        if parts[1] != 'ok':
                            raise (Online if text.startswith('offline only') else LuaError)(text)
                        try:
                            return json.loads(text)
                        except ValueError:
                            return text
        time.sleep(0.01)
    raise TimeoutError(f'no answer from the game in {timeout}s (is it running with OsBotLab?)')
HEAVY = re.compile('FindAllOf\\(\\s*["\'](UserWidget|Widget|PanelWidget|Image|TextBlock|RichTextBlock|Object|Actor|Pawn|Character|Component|ActorComponent|SceneComponent|PrimitiveComponent)["\']|GetChildAt|WidgetTree|GetOuter\\(')
VIEWER = False
PID = Path(os.environ.get('OSBOT_DATA', Path(__file__).resolve().parent / 'matches')) / 'live.pid'

class Refused(RuntimeError):
    pass

def viewer_running():
    try:
        pid = int(PID.read_text().strip())
    except (OSError, ValueError):
        return None
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(4096, False, pid)
    if not h:
        return None
    code = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return pid if ok and code.value == 259 else None

def guard(code, heavy=False, shared=False):
    if HEAVY.search(code) and (not heavy):
        raise Refused('broad FindAllOf / widget-tree walk: can crash the game (stale objects); pass heavy=True with the viewer stopped')
    if VIEWER:
        return
    pid = viewer_running()
    if pid and (heavy or not shared):
        raise Refused(f'the viewer (pid {pid}) is playing: stop it first (python -m tools.reallab.live --stop), or shared=True for a one-line read of LABX helpers')

def run(code, timeout=30, heavy=False, shared=False):
    guard(code, heavy, shared)
    if INLINE:
        with alone(timeout + 1):
            return _run_file(None, timeout, code)
    tmp = LAB / 'tmp'
    tmp.mkdir(exist_ok=True)
    path = tmp / f'{uuid.uuid4().hex[:12]}.lua'
    path.write_text(code, encoding='utf-8')
    try:
        return run_file(path, timeout)
    finally:
        path.unlink(missing_ok=True)

def load_lib():
    return run(f"return dofile([[{(LUA / 'lib.lua').as_posix()}]])")

def lua(code, timeout=30, heavy=False, shared=False):
    return run('if not LABX then dofile([[' + (LUA / 'lib.lua').as_posix() + ']]) end\n' + code, timeout, heavy, shared)

def lua_table(d):
    return '{' + ', '.join((f'{k} = {float(v)!r}' for k, v in d.items())) + '}'

def ping(timeout=3):
    try:
        return run("return 'pong'", timeout) == 'pong'
    except Online:
        return True
    except (TimeoutError, OSError):
        return False

def op(command):
    with open(OP_COMMANDS, 'ab') as f:
        f.write((command + '\n').encode())
MAP_LEVELS = {1: 'AhtenCity', 2: 'AtlasLab', 3: 'DigitalWorld', 4: 'MusicStage', 5: 'NightMarket', 6: 'OniVillage', 7: 'SummerSplash', 8: 'Obscura', 9: 'Drums'}
MAP_NAMES = {1: 'Ahten City', 2: 'Atlas Lab', 3: "Ai.Mi's App", 4: 'Demon Dais', 5: 'Night Market', 6: 'Oni Village', 7: "Inky's Splash Zone", 8: 'Gaia Arena', 9: 'Taiko Temple'}

def world():
    try:
        r = lua('local c,e=LABX.ctx(); if not c then return e end; return LABX.json({practice=c.practice,phase=c.phase,world=c.pc:GetWorld():GetFullName()})')
    except Online:
        return {}
    return r if isinstance(r, dict) else {}

def world_id():
    try:
        r = lua("local c = LABX.ctx(); return c and string.format('%x', c.pc:GetWorld():GetAddress()) or ''")
    except Online:
        return ''
    return r if isinstance(r, str) else ''

def open_map(stage, timeout=180, fresh=False):
    want = MAP_LEVELS[stage]
    t, sent = (time.time(), 0.0)
    old = world_id() if fresh else None
    while time.time() - t < timeout:
        w = world()
        if w.get('practice') and w.get('phase') == 5 and (want.lower() in w.get('world', '').lower()) and (old is None or world_id() not in ('', old)):
            lua("LABX.bots = {}; LABX.task = nil; return 'ok'")
            return True
        if time.time() - sent > 20:
            op(f'stage{stage}')
            sent = time.time()
        time.sleep(1)
    return False

def status():
    return dict(game_running=game_running(), omegapractice=(BIN / 'dwmapi.dll').exists(), osbotlab=(LAB / 'Scripts' / 'main.lua').exists(), lab_answers=game_running() and ping())
if __name__ == '__main__':
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ('status', [])
    if cmd == 'status':
        print(status())
    elif cmd == 'install':
        install()
    elif cmd == 'remove':
        remove()
    elif cmd == 'launch':
        print('up' if launch() else 'not answering')
    elif cmd == 'close':
        print(close())
    elif cmd == 'lua':
        print(lua(' '.join(args)))
    elif cmd == 'op':
        op(args[0])
    elif cmd == 'reload':
        print(load_lib())
    else:
        raise SystemExit(__doc__)
