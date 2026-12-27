import json
from pathlib import Path

import pytest
from test_bots import bot
from test_setup import EXE, release

from osbotplay import core, setup, steam


class Engine:
    code = None

    def poll(self):
        return self.code


@pytest.fixture
def app(tmp_path, monkeypatch):
    game = tmp_path / "OmegaStrikers"
    (game / setup.BIN).mkdir(parents=True)
    (game / steam.EXE).write_bytes(EXE)
    lab = tmp_path / "home/engine/tools/reallab/mod/OsBotLab/Scripts"
    lab.mkdir(parents=True)
    (lab / "main.lua").write_text("ours")
    monkeypatch.setattr(core, "ENGINE", tmp_path / "home/engine")
    monkeypatch.setattr(core, "HOME", tmp_path / "home")
    monkeypatch.setattr(core.steam, "find_game", lambda: game)
    pc = dict(up=False, started=[], engine=None)

    def popen(cmd, **k):
        pc["engine"], pc["env"] = cmd, k["env"]
        assert k["creationflags"] == core.HIDDEN
        return Engine()
    c = core.Core(tmp_path / "data", running=lambda: pc["up"], start=pc["started"].append, popen=popen, fetch=lambda cache: release(), check=lambda f: None)
    c.bots.get = None                                          # no internet in tests
    return c, pc, game


def give_bot(c, tmp_path):
    import hashlib
    d = bot()
    own = tmp_path / "home/first_bot"
    own.mkdir()
    (own / "bot-3.zip").write_bytes(d)
    (own / "bot.json").write_text(json.dumps(dict(n=3, date="2026-12-26", needs=1, file="bot-3.zip", sha256=hashlib.sha256(d).hexdigest())))


def test_update_before_the_first_match(app, tmp_path):
    """The bot in the download counts: "No bot has been published yet" was the answer here (27 Dec)."""
    c, _, _ = app
    give_bot(c, tmp_path)
    c.bots.get = lambda url: b"[]"
    assert c.bots.now() is None and c.bot_date() == "2026-12-26"
    assert c.update_bot() == "You already have the newest bot." and c.bots.now()["n"] == 3


def test_play_from_nothing_to_removed(app, tmp_path):
    c, pc, game = app
    give_bot(c, tmp_path)
    said = []
    c.play(said.append)
    assert pc["started"] == ["steam://rungameid/1869590"] and pc["engine"][-2:] == ["play", "bot-3"] and len(said) == 3
    e = pc["env"]
    assert e["OSBOT_GAME"] == str(game) and Path(e["OSBOT_RUNS"], "bot-3/latest.pt").exists() and e["OSBOT_REACT"] == "1" and e["OSBOT_PRESS_BUFFER"] == ".25"
    assert (game / setup.BIN / "dwmapi.dll").exists() and c.busy()
    pc["up"] = True
    assert c.tidy() is False and (game / setup.BIN / "dwmapi.dll").exists()             # the game is open: later
    pc["up"] = False
    assert c.tidy() is True and not (game / setup.BIN / "dwmapi.dll").exists() and c.tidy() is True


def test_what_stops_play_changes_nothing(app, tmp_path, monkeypatch):
    c, pc, game = app
    give_bot(c, tmp_path)
    pc["up"] = True
    with pytest.raises(setup.SetupError, match="Close"):
        c.play()
    monkeypatch.setattr(core.steam, "find_game", lambda: None)
    pc["up"] = False
    with pytest.raises(setup.SetupError, match="not found"):
        c.play()
    assert not pc["started"] and not (game / setup.BIN / "dwmapi.dll").exists()


def test_an_updated_game_is_tried_when_the_player_says_so(app, tmp_path):
    c, pc, game = app
    give_bot(c, tmp_path)
    (game / steam.EXE).write_bytes(b"the game, updated")
    with pytest.raises(setup.NewGame) as e:
        c.play()
    assert not pc["started"] and not (game / setup.BIN / "dwmapi.dll").exists()
    c.try_version(e.value.version)
    c.choose_game(game)                                        # one setting does not wipe the other
    c.play()
    assert pc["started"] and (game / setup.BIN / "dwmapi.dll").exists() and c.tidy() and not (game / setup.BIN / "dwmapi.dll").exists()
    (game / steam.EXE).write_bytes(b"updated once more")
    with pytest.raises(setup.NewGame):
        c.play()


def test_a_folder_chosen_by_hand_is_remembered(app, tmp_path, monkeypatch):
    c, pc, game = app
    monkeypatch.setattr(core.steam, "find_game", lambda: None)
    with pytest.raises(setup.SetupError):
        c.choose_game(tmp_path)
    c.choose_game(game / "OmegaStrikers")
    assert core.Core(tmp_path / "data").game() == game


def test_a_user_name_with_accents(tmp_path):
    assert core.data_folder({"LOCALAPPDATA": "C:\\Users\\José\\AppData\\Local", "PROGRAMDATA": "C:\\ProgramData"}) == Path("C:/ProgramData/StrikefishPlay")
    assert core.data_folder({"LOCALAPPDATA": "C:\\Users\\Ann\\AppData\\Local"}) == Path("C:/Users/Ann/AppData/Local/StrikefishPlay")


def test_status_before_and_after(app):
    c, _, _ = app
    assert c.status()["state"] == "waiting"
    c.status_file().parent.mkdir()
    c.status_file().write_text('{"state": "menu", "text": "Choose"}')
    assert c.status()["text"] == "Choose"
