import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

import pytest

from osbotplay import setup as S

EXE = b"the game"
PLAIN = "local stages={}\r\ncommands.restore_key=function() end\r\n"


def release(exe=EXE):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        p = "OmegaPractice_ENG/data/"
        z.writestr(p + "package.json", json.dumps(dict(gameExeSha256=hashlib.sha256(exe).hexdigest())))
        z.writestr(p + "source/x.cs", "not wanted")
        for rel, t in {"dwmapi.dll": "loader", "ue4ss/UE4SS.dll": "ue4ss", "ue4ss/Mods/mods.txt": "m", S.MAIN: PLAIN,
                       "ue4ss/Mods/OmegaPracticeHotkeys/Scripts/main.lua": "k"}.items():
            z.writestr(p + "payload/" + rel, t)
    return b.getvalue()


@pytest.fixture
def pc(tmp_path):
    game, lab = tmp_path / "Omega é", tmp_path / "lab"
    (game / S.BIN).mkdir(parents=True)
    (game / S.BIN / S.GAME_EXE).write_bytes(EXE)
    (game / S.BIN / "tbb.dll").write_bytes(b"x")
    (lab / "Scripts").mkdir(parents=True)
    (lab / "Scripts/main.lua").write_text("ours")
    return S.Setup(game, tmp_path / "data"), lab


def tree(s):
    return {p.relative_to(s.bin).as_posix(): p.read_bytes() for p in s.bin.rglob("*") if p.is_file()}, \
        {p.relative_to(s.bin).as_posix() for p in s.bin.rglob("*") if p.is_dir()}


def play(s):
    """What the mods leave behind when the game has run."""
    for m in S.MADE:
        (s.bin / m).write_text("log")
    (s.bin / "ue4ss/Mods/OsBotLab/tmp").mkdir(exist_ok=True)
    (s.bin / "ue4ss/Mods/OsBotLab/tmp/a.lua").write_text("x")


def test_in_and_out_leaves_no_trace(pc):
    s, lab = pc
    before = tree(s)
    s.put_in(release(), lab)
    now = tree(s)[0]
    assert now["dwmapi.dll"] == b"loader" and now["ue4ss/Mods/OsBotLab/Scripts/main.lua"] == b"ours" and "ue4ss/Mods/OsBotLab/enabled.txt" in now
    assert b"stage'..i" in now[S.MAIN] and "source/x.cs" not in now and s.is_in()
    play(s)
    s.take_out()
    assert tree(s) == before and not s.is_in()
    s.take_out()                                                                                     # again: nothing happens


def test_a_players_own_omegapractice_comes_back_as_it_was(pc):
    s, lab = pc
    files, _, plain = S.wanted(release(), lab)
    for rel, data in files.items():
        if "OsBotLab" not in rel:
            (s.bin / rel).parent.mkdir(parents=True, exist_ok=True)
            (s.bin / rel).write_bytes(plain if rel == S.MAIN else data)
    (s.bin / "ue4ss/Mods/OmegaPractice/status.txt").write_text("theirs")
    before = tree(s)
    s.put_in(release(), lab)
    assert b"stage'..i" in tree(s)[0][S.MAIN]
    s.take_out()
    assert tree(s) == before


@pytest.mark.parametrize("rel", ["dwmapi.dll", S.MAIN])
def test_another_mod_or_version_is_not_overwritten(pc, rel):
    s, lab = pc
    (s.bin / rel).parent.mkdir(parents=True, exist_ok=True)
    (s.bin / rel).write_bytes(b"somebody else's")
    before = tree(s)
    with pytest.raises(S.SetupError, match="Nothing was changed"):
        s.put_in(release(), lab)
    assert tree(s) == before and not s.is_in()


def test_an_unknown_game_version_is_left_alone(pc):
    s, lab = pc
    before = tree(s)
    with pytest.raises(S.NewGame, match="updated") as e:
        s.put_in(release(b"an older game"), lab)
    assert tree(s) == before and not s.is_in() and e.value.version == S.sha(EXE)
    with pytest.raises(S.NewGame):                                                                   # yes to another version is no yes to this one
        s.put_in(release(b"an older game"), lab, tried=["0"])
    s.put_in(release(b"an older game"), lab, tried=[e.value.version])
    assert s.is_in() and (s.bin / "dwmapi.dll").exists()
    s.take_out()
    assert tree(s) == before


def test_a_crash_halfway_can_be_undone(pc, monkeypatch):
    s, lab = pc
    before, n, real = tree(s), [], Path.write_bytes

    def dies(self, data):
        if self.is_relative_to(s.bin):
            n.append(self)
            if len(n) == 4:
                raise KeyboardInterrupt
        return real(self, data)
    monkeypatch.setattr(Path, "write_bytes", dies)
    with pytest.raises(KeyboardInterrupt):
        s.put_in(release(), lab)
    monkeypatch.undo()
    assert tree(s) != before
    S.Setup(s.bin.parents[2], s.data).take_out()                                                    # the app started again
    assert tree(s) == before


def test_other_mods_added_meanwhile_stay(pc):
    s, lab = pc
    s.put_in(release(), lab)
    other = s.bin / "ue4ss/Mods/SomeMod/main.lua"
    other.parent.mkdir()
    other.write_text("x")
    s.take_out()
    assert other.exists() and not (s.bin / "dwmapi.dll").exists()


def test_never_while_the_game_is_open(pc):
    s, lab = pc
    s.put_in(release(), lab)
    s.running = lambda: True
    for f in (s.take_out, lambda: s.put_in(release(), lab)):
        with pytest.raises(S.SetupError, match="Close"):
            f()
    assert (s.bin / "dwmapi.dll").exists()


def test_the_download_is_checked_and_kept(tmp_path):
    data, calls = b"zip", []

    def web(url, timeout):
        calls.append(url)
        return io.BytesIO(data)
    want, c = S.sha(data), tmp_path / "a/op.zip"
    assert S.fetch(c, want=want, opener=web) == data and S.fetch(c, want=want, opener=web) == data and len(calls) == 1
    with pytest.raises(S.SetupError, match="not the version"):
        S.fetch(tmp_path / "b.zip", want="0", opener=web)
    assert not (tmp_path / "b.zip").exists()

    def off(url, timeout):
        raise OSError("no internet")
    with pytest.raises(S.SetupError, match="download OmegaPractice-86-ENG.zip"):
        S.fetch(tmp_path / "b.zip", opener=off)


REAL = Path("C:/tmp/omegapractice_dl/OmegaPractice-86-ENG.zip")


@pytest.mark.skipif(not REAL.exists() or "GAME" not in os.environ, reason="needs the real release and GAME=the real game's folder")
def test_the_real_release_fits_the_real_game():
    files, game, _ = S.wanted(S.fetch(REAL), Path(os.environ["LAB"]))
    assert S.sha((Path(os.environ["GAME"]) / S.BIN / S.GAME_EXE).read_bytes()) == game and len(files) > 50
