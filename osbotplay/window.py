"""The launcher's window: Play, Update bot, My recordings, Remove from game, Credits."""
import os
import queue
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox

from . import DISCORD, REPO, VERSION
from .bots import BotError
from .core import Core
from .setup import NewGame, SetupError
from .update import UpdateError

BACK, PANEL, INK, DIM, PINK, GREEN = "#10131f", "#1a1f30", "#ffffff", "#9aa4bd", "#ff528c", "#2fa172"
CREDITS = f"""Strikefish Play, by Tavin Matiszik

Play Omega Strikers with and against bots that taught themselves the game. Offline practice only: it does nothing in online matches.

If you use this, or build on it, please give credit by name.

Built on OmegaPractice by oyu456sb (github.com/oyu456sb/OmegaPractice) and UE4SS (github.com/UE4SS-RE/RE-UE4SS).
Omega Strikers belongs to Odyssey Interactive. This is a fan project, not theirs.

Recorded matches help the bots learn how people play. To share yours, post the files in the Discord server: {DISCORD}"""


NEW_GAME = """Omega Strikers was updated since this app was made, so the app was not tested with your version.

It may well work. If it does not, the game may close by itself or the menu may not appear. Everything the app adds is taken out again when the game is closed.

Try it?"""


class Window:
    def __init__(self, core, root):
        self.core, self.root, self.jobs, self.working, self.was_busy = core, root, queue.Queue(), False, False
        self.newest = None
        self.leaving, self.look_at, self.then = True, 0., None      # is something of ours still in the game's folder; when to look next
        root.title("Strikefish Play")
        root.configure(bg=BACK)
        root.resizable(False, False)
        f = lambda n, b=False: ("Segoe UI", n, "bold" if b else "normal")
        top = tk.Frame(root, bg=BACK)
        top.pack(fill="x", padx=26, pady=(22, 4))
        tk.Label(top, text="Strikefish Play", font=f(22, True), fg=INK, bg=BACK).pack(side="left")
        self.about = tk.Label(top, font=f(9), fg=DIM, bg=BACK)
        self.about.pack(side="right", pady=(14, 0))
        tk.Label(root, text="You and two bots against three. Offline practice only.", font=f(10), fg=DIM, bg=BACK).pack(anchor="w", padx=28)

        def button(parent, text, run, size, color, **pack):
            b = tk.Button(parent, text=text, command=run, font=f(size, True), fg=INK, bg=color, activebackground=color, activeforeground=INK,
                          disabledforeground="#6b748c", relief="flat", bd=0, cursor="hand2", padx=16, pady=9)
            b.pack(**pack)
            return b
        self.app = button(root, "", self.on_update_app, 11, PINK, fill="x", padx=26, pady=(12, 0))
        self.app.pack_forget()                          # shown when there is a newer version
        self.play = button(root, "PLAY", self.on_play, 18, GREEN, fill="x", padx=26, pady=(18, 10))
        row = tk.Frame(root, bg=BACK)
        row.pack(fill="x", padx=26)
        self.update = button(row, "Update bot", self.on_update, 11, PANEL, side="left", expand=True, fill="x", padx=(0, 5))
        button(row, "My recordings", self.on_recordings, 11, PANEL, side="left", expand=True, fill="x", padx=(5, 0))
        self.status = tk.Label(root, text="Ready.", font=f(11), fg=INK, bg=PANEL, wraplength=430, justify="left", anchor="w", padx=14, pady=12)
        self.status.pack(fill="x", padx=26, pady=14)
        low = tk.Frame(root, bg=BACK)
        low.pack(fill="x", padx=26, pady=(0, 18))
        for text, run in (("Game folder", self.on_folder), ("Remove from game", self.on_remove), ("Credits", lambda: messagebox.showinfo("Credits", CREDITS)),
                          ("Web page", lambda: webbrowser.open(f"https://github.com/{REPO}")), ("Discord", lambda: webbrowser.open(DISCORD))):
            x = tk.Label(low, text=text, font=("Segoe UI", 9, "underline"), fg=DIM, bg=BACK, cursor="hand2")
            x.bind("<Button-1>", lambda _, run=run: run())
            x.pack(side="left", padx=(0, 16))
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_bot()
        self.work(core.newer_app, self.offer)
        self.tick()

    def show_bot(self):
        self.about.config(text=f"bot: {self.core.bot_date() or 'none yet'}    app: {VERSION}")

    def say(self, text, bad=False):
        self.status.config(text=text, fg=PINK if bad else INK)

    def work(self, job, done=lambda r: None):
        """Something slow, off the window's own thread. What goes wrong is said in the window."""
        if self.working:                                # after what is running now, not lost
            self.then = (job, done)
            return
        self.working, self.then = True, None

        def run():
            try:
                r = job()
                self.jobs.put(lambda: done(r))
            except NewGame as e:
                version, text = e.version, str(e)
                self.jobs.put(lambda: self.new_game(version, text))
            except (SetupError, BotError, UpdateError) as e:
                text = str(e)
                self.jobs.put(lambda: self.say(text, bad=True))
            except Exception as e:                      # not expected: said as it is, so it can be passed on
                text = f"Something went wrong: {type(e).__name__}: {e}"
                self.jobs.put(lambda: self.say(text, bad=True))
            finally:
                self.jobs.put(self.free)
        threading.Thread(target=run, daemon=True).start()

    def free(self):
        self.working = False
        self.show_bot()
        if self.then:
            self.work(*self.then)

    def tick(self):
        while not self.jobs.empty():
            self.jobs.get()()
        busy = self.core.busy()
        if not self.working:
            if busy:
                s = self.core.status()
                self.say(s["text"], bad=s["state"] == "error")
            elif self.was_busy:                         # the match engine is done: the mods come out once the game is closed
                last = self.core.status()
                if last["state"] == "error":
                    self.say(last["text"], bad=True)
                self.leaving, self.look_at = True, 0.
            if not busy and self.leaving and time.monotonic() >= self.look_at:
                self.look_at = time.monotonic() + 4
                self.work(self.core.tidy, self.tidied)
        self.was_busy = busy
        on = "disabled" if busy or self.working else "normal"
        for b in (self.play, self.update, self.app):
            if str(b["state"]) != on:
                b.config(state=on)
        self.root.after(500, self.tick)

    def tidied(self, clean):
        self.leaving = not clean
        if self.core.status()["state"] == "error":          # what went wrong stays readable
            return
        self.say("Ready." if clean else "Close Omega Strikers when you are done; then everything of this app is taken out of the game again.")

    def on_play(self):
        self.leaving = False
        self.work(lambda: self.core.play(lambda t: self.jobs.put(lambda: self.say(t))))

    def new_game(self, version, text):
        """A version of the game nobody tried yet: the player's choice, asked once for each."""
        self.say(text)
        if messagebox.askyesno("Strikefish Play", NEW_GAME):
            self.core.try_version(version)
            self.on_play()

    def offer(self, new):
        self.newest = new
        if new:
            self.app.config(text=f"Update the app to {new['version']}")
            self.app.pack(fill="x", padx=26, pady=(12, 0), before=self.play)

    def on_update_app(self):
        self.say("Getting the new version...")
        self.work(lambda: self.core.update_app(self.newest, lambda t: self.jobs.put(lambda: self.say(t))), lambda _: self.root.destroy())

    def on_update(self):
        self.say("Looking for a newer bot...")
        self.work(self.core.update_bot, self.say)

    def on_recordings(self):
        self.core.recordings.mkdir(parents=True, exist_ok=True)
        os.startfile(self.core.recordings)

    def on_folder(self):
        d = filedialog.askdirectory(title="Where is Omega Strikers?")
        if d:
            self.work(lambda: self.core.choose_game(d), lambda g: self.say(f"Using {g}"))

    def on_remove(self):
        self.work(self.core.tidy, lambda clean: self.say("Nothing of this app is in the game." if clean else "Close Omega Strikers first.", bad=not clean))

    def on_close(self):
        if self.core.busy():
            if not messagebox.askokcancel("Strikefish Play", "This ends the match with the bots. The game itself stays open. Close Strikefish Play?"):
                return
            self.core.stop_engine()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        core = Core()
    except SetupError as e:
        messagebox.showerror("Strikefish Play", str(e))
        return
    Window(core, root)
    root.mainloop()
