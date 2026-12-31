import json
import os
import sys
import traceback
os.environ.setdefault('OSBOT_TIDY', '1')
os.environ['OSBOT_REACT'] = '1'
os.environ['OSBOT_REACT_MS'] = '200,250'
os.environ.setdefault('OSBOT_PRESS_BUFFER', '.25')
os.environ.setdefault('OSBOT_LIGHT', '1')
os.environ.setdefault('OSBOT_QUEUE', '1')
os.environ.setdefault('OSBOT_INLINE', '1')
for _k in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_k] = '1'
from pathlib import Path
from tools.playapp import menu, recording
from tools.reallab import gameclock as time
from tools.reallab import lab, live, reflex
STAGE = 1
MENU = Path(lab.LUA) / 'menu.lua'
RECORDINGS = Path(os.environ.get('OSBOT_RECORDINGS', Path.home() / 'Documents/Strikefish Play/recordings'))

class GameClosed(Exception):
    pass

class NoAnswer(GameClosed):
    pass
NO_ANSWER = 'The game started, but the mods did not answer. If you did not close it yourself, this app may not work with your version of Omega Strikers yet. Close the game and leave this window open for a moment: everything the app added is then taken out again.'

class App(live.Live):

    def __init__(self, bot):
        if not (reflex.REACT and reflex.MS):
            raise RuntimeError("the bots' reaction time is off")
        super().__init__(bot, [STAGE], greedy=False)
        self.no_restart, self.news = (True, '')
        self.last = menu.load(live.MATCHES / 'last_choices.json')

    def look(self, code):
        if live.STOP.exists():
            self.stop = True
            raise GameClosed
        return live.Live.look(code)

    def wait_pick(self, *a):
        if live.STOP.exists():
            self.stop = True
            raise GameClosed
        return super().wait_pick(*a)

    def say(self, state, text):
        f = live.MATCHES / 'status.json'
        new = f.with_suffix('.new')
        new.write_text(json.dumps(dict(state=state, text=text, pid=os.getpid())), encoding='utf-8')
        try:
            os.replace(new, f)
        except OSError:
            pass

    def alive(self):
        if live.STOP.exists():
            self.stop = True
        if self.stop or not lab.game_running():
            raise GameClosed

    def wait_game(self, patience=300.0):
        t0, seen = (time.wall(), False)
        while True:
            if live.STOP.exists():
                raise GameClosed
            up = lab.game_running()
            if up and lab.ping(timeout=5):
                return
            if seen and (not up) or time.wall() - t0 > patience:
                raise NoAnswer if seen or up else GameClosed
            seen = seen or up
            time.sleep(1)

    def arena(self, fresh):
        self.say('opening', 'Opening Ahten City...')
        t = time.wall()
        while not lab.open_map(STAGE, timeout=30, fresh=fresh):
            self.alive()
            if time.wall() - t > 180:
                raise RuntimeError('Ahten City did not open')
        time.sleep(3)

    def choose(self):
        pool = json.loads((live.RUNS / self.name() / 'settings.json').read_text(encoding='utf-8'))['pool']
        while True:
            self.alive()
            try:
                lab.load_lib()
                live.guide_off()
                lab.lua(f'dofile([[{MENU.as_posix()}]]); LABX.leave = nil; return LABX.avatars(false)')
                said = lab.lua(f'return LABX.menuOpen({menu.lua(menu.spec(self.last, pool, self.news))})')
                if said != 'ok':
                    live.log(f'menu: {said}')
                    time.sleep(2)
                    continue
                self.say('menu', 'Choose your striker in the game.')
                while (m := lab.lua('return LABX.menuRead()')).get('open'):
                    if m['done']:
                        lab.lua('return LABX.menuClose()')
                        return menu.chosen(m['at'])
                    self.alive()
                    time.sleep(0.15)
            except lab.LuaError as e:
                live.log(f'menu: {e}')
            self.arena(fresh=False)

    def one(self):
        c = self.last = self.choose()
        (live.MATCHES / 'last_choices.json').write_text(json.dumps(c), encoding='utf-8')
        self.play = (c['striker'], menu.POSITIONS[c['position']])
        self.trace = time.strftime(f"%Y-%m-%d_%H-%M_{c['striker']}_{c['position']}") if c['record'] else None
        self.trace_n, self.sets = (0, [0, 0])
        live.log(f"  app: reaction times {reflex.MS} ms, clean-up between rounds {('on' if live.TIDY else 'OFF')}")
        self.say('match', f"In a match: {c['striker']}, {c['position']}")
        try:
            self.match(STAGE, fresh=False)
            won = self.sets[0] > self.sets[1]
            self.news = f"{('You won' if won else 'You lost')} {self.sets[0]} - {self.sets[1]}."
        except live.Left:
            live.log('the player left the match')
            self.news = 'You left the match.'
        finally:
            if lab.game_running():
                self.tidy_up()
            self.keep(c)
        mb = lab.game_mem_mb()
        if mb and mb > live.GAME_MAX_MB:
            self.news += '  The game uses a lot of memory by now: close it and press Play again when it suits you.'

    def keep(self, c):
        if not self.trace:
            return
        self.say('saving', 'Saving the recording...')
        info = dict(bot=self.name(), choice=c, sets=self.sets, finished=max(self.sets) >= live.SETS, stats={k: v for k, v in getattr(self, 'stats', {}).items() if isinstance(v, (int, float))})
        try:
            f = recording.pack(live.MATCHES, self.trace, RECORDINGS, info)
            live.log(f'recording: {f}')
        except OSError as e:
            live.log(f'the recording could not be saved: {e}')
            self.news += '  The recording could not be saved.'

    @staticmethod
    def tidy_up():
        for code in ('LABX.pupStop()', 'LABX.arrowKeysOff()', 'LABX.removeBots()', 'LABX.respawnsOff()', 'LABX.me = nil; LABX.leave = nil; LAB.onFrame = nil', 'LABX.otOn = nil; LABX.want = nil; LABX.scoreW = nil; LABX.light = nil'):
            try:
                lab.lua(code + "; return 'ok'")
            except (lab.LuaError, TimeoutError) as e:
                live.log(f'after the match, {code}: {e}')

    def loop(self):
        bad = 0
        while not self.stop:
            try:
                self.arena(fresh=True)
                self.one()
                bad = 0
            except GameClosed:
                break
            except Exception as e:
                live.log(''.join(traceback.format_exception(e)))
                if not lab.game_running():
                    break
                bad += 1
                self.news = 'Something went wrong in that match. It is written in the log.'
                if bad >= 3:
                    self.say('error', 'The match could not start. The log says why.')
                    return
                time.sleep(3)
        self.say('off', 'The game is closed.')

def main():
    live.MATCHES.mkdir(parents=True, exist_ok=True)
    live.STOP.unlink(missing_ok=True)
    lab.VIEWER = True
    lab.PID.write_text(str(os.getpid()))
    try:
        app = App(sys.argv[1])
        app.say('waiting', "Waiting for the game's main menu...")
        app.wait_game()
        app.loop()
    except NoAnswer:
        app.say('error', NO_ANSWER)
    except GameClosed:
        app.say('off', 'The game is closed.')
    finally:
        lab.PID.unlink(missing_ok=True)
if __name__ == '__main__':
    main()
