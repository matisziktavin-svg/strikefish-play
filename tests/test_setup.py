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
CAMERA, TRAIL = S.FRESH[0][0], S.FRESH[2][0]
THEIRS = {S.MAIN: PLAIN, CAMERA: "local cameraHit={}\nlens:A(C.original, false, cameraHit, true)\nlens:B({X=x},false,cameraHit,true)\n",
          TRAIL: "local trailHit={}\ntrail:C(rotation,false,trailHit,false)\n"}             # as their author ships them


def release(exe=EXE, **other):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        p = "OmegaPractice_ENG/data/"
        z.writestr(p + "package.json", json.dumps(dict(gameExeSha256=hashlib.sha256(exe).hexdigest())))
        z.writestr(p + "source/x.cs", "not wanted")
        for rel, t in {"dwmapi.dll": "loader", "ue4ss/UE4SS.dll": "ue4ss", "ue4ss/Mods/mods.txt": "m", **THEIRS, **other.get("files", {}),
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
    assert b"dofile(scriptDir..'../../OsBotLab/Scripts/release.lua')" in now[S.MAIN]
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
            (s.bin / rel).write_bytes(plain.get(rel, data))
    (s.bin / "ue4ss/Mods/OmegaPractice/status.txt").write_text("theirs")
    before = tree(s)
    s.put_in(release(), lab)
    assert b"stage'..i" in tree(s)[0][S.MAIN]
    s.take_out()
    assert tree(s) == before


def test_the_camera_gets_a_new_result_table_each_frame(pc):
    """The same table again and again made the mod loader write three error lines to its log every frame (30 Dec)."""
    s, lab = pc
    s.put_in(release(), lab)
    now = tree(s)[0]
    assert now[CAMERA] == b"local cameraHit={}\nlens:A(C.original, false, {}, true)\nlens:B({X=x},false,{},true)\n"
    assert now[TRAIL] == b"local trailHit={}\ntrail:C(rotation,false,{},false)\n"


@pytest.mark.parametrize("rel", [S.MAIN, CAMERA, TRAIL])
def test_an_omegapractice_without_what_we_change_is_refused(pc, rel):
    s, lab = pc
    before = tree(s)
    with pytest.raises(S.SetupError, match="not the version"):
        s.put_in(release(files={rel: "something else"}), lab)
    assert tree(s) == before


OTHER_MODS = {
    "a loader of another version": {"dwmapi.dll": "theirs", "ue4ss/UE4SS.dll": "theirs", "ue4ss/Mods/mods.txt": "theirs", "ue4ss/Mods/Skins/Scripts/main.lua": "skins"},
    "only the loader left": {"dwmapi.dll": "theirs"},
    "another OmegaPractice": {"dwmapi.dll": "loader", S.MAIN: "an older one"},
    "the same loader, other mods listed": {"dwmapi.dll": "loader", "ue4ss/UE4SS.dll": "ue4ss", "ue4ss/Mods/mods.txt": "Skins : 1"},
    "an old layout": {"dwmapi.dll": "theirs", "UE4SS.dll": "theirs", "UE4SS-settings.ini": "x", "Mods/Skins/main.lua": "skins"},
    "an older loader file": {"xinput1_3.dll": "theirs", "Mods/mods.txt": "x"},
}


def others(s, name):
    for rel, text in OTHER_MODS[name].items():
        (s.bin / rel).parent.mkdir(parents=True, exist_ok=True)
        (s.bin / rel).write_text(text)
    return tree(s)


@pytest.mark.parametrize("name", OTHER_MODS)
def test_other_mods_are_set_aside_and_come_back(pc, name):
    s, lab = pc
    before = others(s, name)
    s.put_in(release(), lab)
    now = {k: v for k, v in tree(s)[0].items() if not k.startswith(S.ASIDE)}
    clean = S.Setup(s.bin.parents[2], s.data)
    assert set(now) == {"tbb.dll", S.GAME_EXE, *S.wanted(release(), lab)[0]} and now["dwmapi.dll"] == b"loader"        # as on a PC without mods
    play(s)
    clean.take_out()
    assert tree(s) == before and not s.is_in()
    s.put_in(release(), lab)                                                                          # and once more
    s.take_out()
    assert tree(s) == before


@pytest.mark.parametrize("n", range(1, 9))
def test_a_crash_with_other_mods_can_be_undone(pc, monkeypatch, n):
    """The PC dies at the n-th move or write, going in or coming out; the app is started again."""
    s, lab = pc
    before = others(s, "a loader of another version")
    for coming_out in (False, True):
        if coming_out:
            s.put_in(release(), lab)
        count, real, write = [], os.replace, Path.write_bytes

        def dies(f):
            def g(a, *b):
                if s.bin in Path(a).parents:
                    count.append(a)
                    if len(count) == n:
                        raise KeyboardInterrupt
                return f(a, *b)
            return g
        monkeypatch.setattr(S.os, "replace", dies(real))
        monkeypatch.setattr(Path, "write_bytes", dies(write))
        try:
            (s.take_out if coming_out else lambda: s.put_in(release(), lab))()
        except KeyboardInterrupt:
            pass
        monkeypatch.undo()
        S.Setup(s.bin.parents[2], s.data).take_out()
        assert tree(s) == before and not s.is_in()


def test_other_mods_come_back_even_if_the_apps_folder_was_deleted(pc):
    s, lab = pc
    before = others(s, "a loader of another version")
    s.put_in(release(), lab)
    S.shutil.rmtree(s.data)
    again = S.Setup(s.bin.parents[2], s.data)
    assert again.is_in()
    again.take_out()
    assert tree(s) == before and not again.is_in() and (s.data / "left over/0-dwmapi.dll").exists()


def test_a_file_that_cannot_be_moved_changes_nothing(pc):
    s, lab = pc
    before = others(s, "a loader of another version")
    with open(s.bin / "ue4ss/UE4SS.dll"), pytest.raises(S.SetupError, match="Windows did not allow"):
        s.put_in(release(), lab)
    assert tree(s) == before and not s.is_in()


def test_an_unknown_game_version_is_left_alone(pc):
    s, lab = pc
    before = tree(s)
    with pytest.raises(S.SetupError, match="updated"):
        s.put_in(release(b"an older game"), lab)
    assert tree(s) == before and not s.is_in()


def test_a_later_version_that_was_tried_is_accepted(pc, monkeypatch):
    s, lab = pc
    monkeypatch.setattr(S, "GAMES", {S.sha(EXE)})
    s.put_in(release(b"an older game"), lab)
    assert s.is_in()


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
    assert S.MODS + "OsBotLab/Scripts/release.lua" in files                                         # what main.lua now asks for
    assert S.sha((Path(os.environ["GAME"]) / S.BIN / S.GAME_EXE).read_bytes()) in S.GAMES | {game} and len(files) > 50
