"""Puts what the app needs into the game's folder and takes it out again, leaving everything else as it was.

Two parts: OmegaPractice (its author's own release, downloaded from there and checked by its SHA-256; it brings the mod loader) with one
small addition so arenas can be opened by command, and our own mod OsBotLab. Every file is written down in a journal before it is
touched, so even after a crash `take_out` removes exactly what was added and puts back what was changed."""
import hashlib
import io
import json
import os
import shutil
import urllib.request
import zipfile
from pathlib import Path

PRACTICE_URL = "https://github.com/oyu456sb/OmegaPractice/releases/download/v86/OmegaPractice-86-ENG.zip"
PRACTICE_SHA = "8071d34188cb3411abeb60c90268b6e17d61705edf571e7c920445691b46e28d"
BIN = Path("OmegaStrikers/Binaries/Win64")
GAME_EXE = "OmegaStrikers-Win64-Shipping.exe"
MODS = "ue4ss/Mods/"
MAIN = MODS + "OmegaPractice/Scripts/main.lua"
ANCHOR = "commands.restore_key=function()"
STAGES = ("-- osBot patch: stageN opens arena N (tools/reallab/op_patch.py)\n"
          "for i=1,#stages do commands['stage'..i]=function() M.stage=i;M.open() end end\n")
# versions of the game that work besides the one OmegaPractice names (SHA-256 of GAME_EXE); add one only after a match was played on it
GAMES = {"77c50b5430508499309c850179508dfeb98a1fce23c298c82787fa071f128515"}         # Steam build 27208241, 23 Dec 2026
# what the mods write while they run
MADE = ["ue4ss/UE4SS.log", "ue4ss/imgui.ini", MODS + "OmegaPractice/status.txt", MODS + "OmegaPracticeHotkeys/commands.txt",
        MODS + "OsBotLab/inbox.txt", MODS + "OsBotLab/outbox.txt"]


class SetupError(RuntimeError):
    """Its text is shown to the player."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch(cache, url=PRACTICE_URL, want=PRACTICE_SHA, opener=urllib.request.urlopen):
    """OmegaPractice's release as bytes: from `cache` if it is there and right, else downloaded. A player can also put the file there."""
    cache = Path(cache)
    if cache.is_file() and sha(cache.read_bytes()) == want:
        return cache.read_bytes()
    try:
        with opener(url, timeout=60) as r:
            data = r.read()
    except OSError as e:
        raise SetupError(f"OmegaPractice could not be downloaded ({e}). Check your connection, or download OmegaPractice-86-ENG.zip "
                         f"yourself from its GitHub page and put it here:\n{cache}") from e
    if sha(data) != want:
        raise SetupError("The OmegaPractice download is not the version this app was made for, so it was not used.")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(data)
    return data


def wanted(practice_zip, lab):
    """({path in the game's Win64 folder: bytes}, the game exe's SHA-256 it was made for, main.lua as its author ships it)."""
    files = {}
    with zipfile.ZipFile(io.BytesIO(practice_zip)) as z:
        for n in z.namelist():
            _, _, rel = n.partition("/data/payload/")
            if rel and not n.endswith("/"):
                files[rel] = z.read(n)
        game = json.loads(z.read(next(n for n in z.namelist() if n.endswith("/data/package.json"))))["gameExeSha256"]
    plain = files[MAIN]
    end = "\r\n" if b"\r\n" in plain else "\n"
    text = plain.decode("utf-8").replace("\r\n", "\n")
    if text.count(ANCHOR) != 1:
        raise SetupError("OmegaPractice is not the version this app was made for.")
    files[MAIN] = text.replace(ANCHOR, STAGES + ANCHOR).replace("\n", end).encode("utf-8")
    for p in Path(lab).rglob("*"):
        if p.is_file():
            files[MODS + "OsBotLab/" + p.relative_to(lab).as_posix()] = p.read_bytes()
    files[MODS + "OsBotLab/enabled.txt"] = b""
    return files, game, plain


def _same(a, b):
    return a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n")


class Setup:
    def __init__(self, game, data, running=lambda: False):
        """game: the game's folder; data: the app's own folder (journal, copies of changed files); running(): is the game open?"""
        self.bin, self.data, self.running = Path(game) / BIN, Path(data), running
        self.journal, self.kept = self.data / "in_the_game.json", self.data / "kept"

    def _read(self):
        try:
            j = json.loads(self.journal.read_text(encoding="utf-8"))
            return j if j.get("bin") == str(self.bin) else dict(bin=j["bin"], new=j["new"], changed=j["changed"], dirs=j["dirs"])
        except (OSError, ValueError, KeyError):
            return dict(bin=str(self.bin), new=[], changed=[], dirs=[])

    def _write(self, j):
        self.data.mkdir(parents=True, exist_ok=True)
        tmp = self.journal.with_suffix(".tmp")
        tmp.write_text(json.dumps(j, indent=1), encoding="utf-8")
        os.replace(tmp, self.journal)

    def is_in(self):
        return self.journal.exists()

    def put_in(self, practice_zip, lab):
        """Everything in place. Raises SetupError, with nothing changed, if something of somebody else would be overwritten
        or the game is a version the app was not tried with."""
        if self.running():
            raise SetupError("Close Omega Strikers first.")
        files, game_sha, plain = wanted(practice_zip, lab)
        if sha((self.bin / GAME_EXE).read_bytes()) not in GAMES | {game_sha}:
            raise SetupError("Omega Strikers was updated, and this version of the app does not work with it yet. Nothing was changed. "
                             "Ask for an update in the Discord server.")
        if self.is_in():                                             # left from before (a crash, an older app): start clean
            self.take_out()
        todo = []
        for rel, data in files.items():
            at = self.bin / rel
            if not at.exists():
                todo.append((rel, data, "new"))
            elif not _same(at.read_bytes(), data):
                ours = rel.startswith(MODS + "OsBotLab/") or (rel == MAIN and _same(at.read_bytes(), plain))
                if not ours:
                    raise SetupError("There is already another mod, or another version of OmegaPractice, in the game's folder "
                                     f"({rel}). Remove it with its own program first. Nothing was changed.")
                todo.append((rel, data, "changed"))
        j = dict(bin=str(self.bin), new=[], changed=[], dirs=[])
        self._write(j)
        for rel, data, how in todo:
            at = self.bin / rel
            for d in [p for p in reversed(at.parents) if p != self.bin and self.bin in p.parents and not p.exists()]:
                j["dirs"].append(d.relative_to(self.bin).as_posix())
            if how == "changed":
                k = self.kept / rel
                k.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(at, k)
            j[how].append(rel)
            self._write(j)
            at.parent.mkdir(parents=True, exist_ok=True)
            at.write_bytes(data)

    def take_out(self):
        """The game's folder as it was. Safe to call again; does nothing if nothing is in."""
        if not self.is_in():
            return
        if self.running():
            raise SetupError("Close Omega Strikers first.")
        j = self._read()
        base = Path(j["bin"])
        try:
            for rel in j["changed"]:
                k = self.kept / rel
                if k.exists():
                    shutil.copy2(k, base / rel)
            mine = {d + "/" for d in j["dirs"]}
            for rel in j["new"] + [m for m in MADE if any(m.startswith(d) for d in mine)]:
                (base / rel).unlink(missing_ok=True)
            tmp = base / MODS / "OsBotLab/tmp"
            if MODS + "OsBotLab/" in mine and tmp.is_dir():
                shutil.rmtree(tmp)
            for d in sorted(j["dirs"], key=len, reverse=True):        # only folders we made, and only if nothing of anybody else is in them
                try:
                    (base / d).rmdir()
                except OSError:
                    pass
        except PermissionError as e:
            raise SetupError(f"Windows did not allow a file to be removed ({e.filename}). Close the game and try again.") from e
        shutil.rmtree(self.kept, ignore_errors=True)
        self.journal.unlink(missing_ok=True)
