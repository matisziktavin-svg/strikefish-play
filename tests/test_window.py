import time
import tkinter as tk

import pytest

from osbotplay import window
from osbotplay.setup import NewGame, SetupError
from osbotplay.update import UpdateError


class Core:
    def __init__(self):
        self.up = self.running = False
        self.said, self.stopped, self.fail, self.new = dict(state="waiting", text="Waiting"), False, None, None

    def try_version(self, version):
        assert version == self.new
        self.new = None

    def bot_date(self):
        return "2026-12-26"

    newest, got = None, None

    def newer_app(self):
        return self.newest

    def update_app(self, new, say):
        if self.fail:
            raise UpdateError(self.fail)
        self.got = new

    def update_bot(self):
        return "You already have the newest bot."

    def busy(self):
        return self.running

    def status(self):
        return self.said

    def tidy(self):
        return not self.up

    def play(self, say):
        if self.new:
            raise NewGame(self.new)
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


def test_a_newer_app_is_offered_and_taken(win, monkeypatch):
    w, core, until = win
    until(lambda: w.status["text"] == "Ready." and not w.working)
    assert not w.app.winfo_manager()                         # nothing newer: no button
    w.offer(dict(version="9.1"))
    assert w.app.winfo_manager() and "9.1" in w.app["text"]
    core.fail, closed = "The download was damaged.", []
    monkeypatch.setattr(w.root, "destroy", lambda: closed.append(1))
    w.on_update_app()
    until(lambda: w.status["text"] == core.fail and not w.working)
    assert not closed                                        # it did not work: this version stays open
    core.fail = None
    w.on_update_app()
    until(lambda: closed)
    assert core.got == dict(version="9.1")
    monkeypatch.undo()


def test_an_updated_game_is_asked_about(win, monkeypatch):
    w, core, until = win
    asked = []
    monkeypatch.setattr(window.messagebox, "askyesno", lambda title, text: asked.append(text) or len(asked) > 1)
    core.new = "abc"
    w.on_play()
    until(lambda: asked and not w.working)
    assert not core.running and core.new and str(w.status["text"]).startswith("Omega Strikers was updated")
    w.on_play()                                              # this time the answer is yes: it goes on by itself
    until(lambda: core.running)
    assert len(asked) == 2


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
