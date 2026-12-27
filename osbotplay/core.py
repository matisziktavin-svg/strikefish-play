"""What the launcher does, without its window: set-up, starting the game and the match engine, and tidying up when the game closes."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from . import setup, steam, update
from .bots import Bots, BotError

HIDDEN = 0x08000000                         # no console window
HOME = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))          # the app's own files (packed: _internal)
ENGINE = HOME / "engine"
GAME_EXE = "OmegaStrikers-Win64-Shipping.exe"


def data_folder(env=os.environ):
    """The app's own folder. The game's Lua reads files in it and may not manage letters outside plain English (a Windows user called José),
    so then the folder all users share is taken."""
    for base in (env.get("LOCALAPPDATA"), env.get("PROGRAMDATA"), tempfile.gettempdir()):
        if base and str(base).isascii():
            return Path(base) / "StrikefishPlay"
    raise setup.SetupError("Windows gave no folder this app can use.")


def game_running():
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {GAME_EXE}", "/NH", "/FO", "CSV"], capture_output=True, text=True, creationflags=HIDDEN).stdout
    return GAME_EXE.lower() in out.lower()


def engine_command(*args):
    """The match engine as its own process: this same program with --engine (packed), or this Python."""
    return [sys.executable, *([] if getattr(sys, "frozen", False) else ["-m", "osbotplay"]), "--engine", *args]


def check_bot(folder):
    """Asked in a process of its own: the engine is big, and a strange file cannot take the launcher down with it."""
    p = subprocess.run(engine_command("check", str(folder)), capture_output=True, text=True, creationflags=HIDDEN, cwd=HOME, timeout=180)
    said = [x[4:] for x in p.stdout.splitlines() if x.startswith("BOT ")]
    if not said:
        return "The bot could not be checked."
    return None if said[-1] == "ok" else said[-1]


class Core:
    def __init__(self, data=None, running=game_running, start=os.startfile, popen=subprocess.Popen, fetch=setup.fetch, check=check_bot):
        self.data = Path(data or data_folder())
        self.data.mkdir(parents=True, exist_ok=True)
        self.running, self.start, self.popen, self.fetch = running, start, popen, fetch
        self.bots = Bots(self.data / "bots", check=check)
        self.settings = self.data / "settings.json"
        self.engine = None
        self.recordings = Path.home() / "Documents" / "Strikefish Play" / "recordings"

    # ---- the game's folder
    def _settings(self):
        try:
            s = json.loads(self.settings.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            s = None
        return s if isinstance(s, dict) else {}

    def _set(self, **new):
        self.settings.write_text(json.dumps(self._settings() | new), encoding="utf-8")

    def try_version(self, version):
        """The player wants to try this version of the game (NewGame.version): not asked again for it."""
        self._set(tried=[version])

    def game(self):
        try:
            kept = steam.as_game(Path(self._settings()["game"]))
        except (OSError, KeyError, TypeError):
            kept = None
        return kept or steam.find_game()

    def choose_game(self, folder):
        g = steam.as_game(Path(folder))
        if g is None:
            raise setup.SetupError("Omega Strikers is not in that folder.")
        self._set(game=str(g))
        return g

    def setup_of(self, game):
        return setup.Setup(game, self.data, running=self.running)

    # ---- play
    def play(self, say=lambda text: None):
        """Set up, start the game through Steam, start the match engine. Raises SetupError or BotError with a text for the player."""
        game = self.game()
        if game is None:
            raise setup.SetupError("Omega Strikers was not found. Choose its folder below.")
        if self.running():
            raise setup.SetupError("Close Omega Strikers first; this app starts it for you.")
        if not self.bots.now():
            say("Getting the bot...")
            self.first_bot()
        say("Setting up...")
        z = self.fetch(self.data / "OmegaPractice-86-ENG.zip")
        self.setup_of(game).put_in(z, ENGINE / "tools/reallab/mod/OsBotLab", self._settings().get("tried") or ())
        say("Starting Omega Strikers...")
        self.status_file().unlink(missing_ok=True)
        (self.data / "play/live.stop").unlink(missing_ok=True)
        self.start(f"steam://rungameid/{steam.APP_ID}")
        env = {**os.environ, "OSBOT_GAME": str(game), "OSBOT_RUNS": str(self.bots.folder), "OSBOT_DATA": str(self.data / "play"),
               "OSBOT_RECORDINGS": str(self.recordings), "OSBOT_REACT": "1", "OSBOT_PRESS_BUFFER": ".25", "CUDA_VISIBLE_DEVICES": "-1"}
        self.engine = self.popen(engine_command("play", self.bots.path().name), env=env, cwd=HOME, creationflags=HIDDEN, close_fds=True)

    def first_bot(self):
        """The bot that came with the app, if one did; else from GitHub."""
        own = HOME / "first_bot"
        if (own / "bot.json").is_file():
            m = json.loads((own / "bot.json").read_text(encoding="utf-8"))
            self.bots.add((own / m["file"]).read_bytes(), m)
        else:
            self.bots.update()

    def update_bot(self):
        """Look for a newer bot; the one that came with the app counts as had, also before the first match."""
        if not self.bots.now():
            self.first_bot()
        return self.bots.update()

    def bot_date(self):
        """The date of the bot Play would use now, or None."""
        b, own = self.bots.now(), HOME / "first_bot/bot.json"
        if b is None and own.is_file():
            b = json.loads(own.read_text(encoding="utf-8"))
        return b["date"] if b else None

    # ---- the app itself
    def newer_app(self):
        """A newer version of this app ({version, ...}), or None. Not looked for when the app runs from its sources."""
        update.clean(self.data)
        return update.newer() if update.app_folder() else None

    def update_app(self, new, say=lambda text: None):
        """Get it and hand over to it: the window closes after this, and the new version opens. Raises UpdateError."""
        folder = update.app_folder()
        app = update.prepare(new, self.data, folder, say)
        update.hand_over(app, folder)

    def status_file(self):
        return self.data / "play" / "status.json"

    def status(self):
        """{state, text} as the match engine last said."""
        try:
            return json.loads(self.status_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return dict(state="waiting", text="Waiting for the game's main menu...")

    def busy(self):
        return self.engine is not None and self.engine.poll() is None

    # ---- tidying up
    def tidy(self):
        """Take the mods out of the game once it is closed. True if nothing of ours is in the game any more."""
        game = self.game()
        s = self.setup_of(game) if game else None
        if s is None or not s.is_in():
            return True
        if self.running():
            return False
        s.take_out()
        return True

    def stop_engine(self):
        (self.data / "play").mkdir(exist_ok=True)
        (self.data / "play/live.stop").touch()


__all__ = ["Core", "BotError"]
