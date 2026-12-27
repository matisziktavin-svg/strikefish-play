import time
import tkinter as tk

import pytest

from osbotplay import window
from osbotplay.setup import SetupError


class Core:
    def __init__(self):
        self.up = self.running = False
        self.said, self.stopped, self.fail = dict(state="waiting", text="Waiting"), False, None
        self.bots = type("B", (), dict(now=lambda s: dict(n=1, date="2026-12-26"), update=lambda s: "You already have the newest bot."))()

    def busy(self):
        return self.running

    def status(self):
        return self.said

    def tidy(self):
        return not self.up

    def play(self, say):
        if self.fail:
            raise SetupError(self.fail)
        say("Starting Omega Strikers...")
        self.running = self.up = True


@pytest.fixture
def win():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no screen")
    root.withdraw()
    w = window.Window(Core(), root)

    def until(ok, most=6):
        t = time.time()
        while not ok():
            assert time.time() - t < most, w.status["text"]
            root.update()
            time.sleep(.01)
    yield w, w.core, until
    root.destroy()


def test_a_match_from_play_to_closing_the_game(win):
    w, core, until = win
    until(lambda: w.status["text"] == "Ready.")
    w.on_play()
    until(lambda: str(w.play["state"]) == "disabled" and core.running)
    core.said = dict(state="menu", text="Choose your striker in the game.")
    until(lambda: w.status["text"].startswith("Choose"))
    core.running = False
    until(lambda: "Close Omega Strikers" in w.status["text"])
    core.up = False
    until(lambda: w.status["text"] == "Ready." and str(w.play["state"]) == "normal")


def test_what_goes_wrong_is_said_and_stays(win):
    w, core, until = win
    core.fail = "Omega Strikers was not found."
    w.on_play()
    until(lambda: w.status["text"] == core.fail)
    core.fail = None
    until(lambda: not w.working)
    w.on_play()
    until(lambda: core.running and not w.working)
    core.said = dict(state="error", text="The match could not start.")
    until(lambda: w.was_busy)
    core.running = core.up = False
    until(lambda: w.status["text"] == "The match could not start.")
    t = time.time()
    until(lambda: time.time() - t > 1.5)                     # it has looked again since, and tidied up
    assert w.status["text"] == "The match could not start." and not w.leaving
