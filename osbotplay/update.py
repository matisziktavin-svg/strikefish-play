"""Newer versions of the app itself: found on its GitHub page, downloaded, checked, and put in place of this one.

A program cannot replace its own files while it runs. So the new version is unpacked beside the bots, started from there with --replace,
waits until the old one is gone, puts itself in the old one's folder and starts there. Until that worked, the old files are kept."""
import ctypes
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from . import REPO, VERSION

NAME = "Strikefish Play"
EXE = NAME + ".exe"
OURS = (EXE, "_internal", "LICENSE.txt", "README.md")         # what is swapped; anything else in the app's folder is the player's
HIDDEN = 0x08000000
PAGE = f"https://github.com/{REPO}/releases/latest"
MOST = 2 ** 31                                                # unpacked; the app is about 530 MB


class UpdateError(RuntimeError):
    """Its text is shown to the player."""


def number(text):
    """(1, 10, 0) for "1.10" or "v1.10", (1, 3, 1) for the patch "1.3.1", so 1.10 is newer than 1.9; None for anything else (a bot's tag)."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?", text or "")
    return tuple(int(x or 0) for x in m.groups()) if m else None


def app_folder():
    """The folder this app runs from, or None when it is not the packed app."""
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else None


def ask(url, opener=urllib.request.urlopen):
    return opener(urllib.request.Request(url, headers={"User-Agent": "Strikefish-Play"}), timeout=30)


def newer(opener=urllib.request.urlopen):
    """{version, url, size, sha256} of a newer app, or None: also without internet, since nobody asked."""
    try:
        with ask(f"https://api.github.com/repos/{REPO}/releases/latest", opener) as r:
            rel = json.loads(r.read(2 ** 22))
        n = number(rel["tag_name"])
        if n is None or n <= number(VERSION):
            return None
        version = rel["tag_name"].removeprefix("v")
        a = next(a for a in rel["assets"] if a["name"] == f"Strikefish-Play-{version}.zip")
        how, _, sha = a["digest"].partition(":")
        if how != "sha256":
            return None
        return dict(version=version, url=a["browser_download_url"], size=int(a["size"]), sha256=sha)
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None


def download(new, to, say=lambda text: None, opener=urllib.request.urlopen):
    """The new app's zip at `to`, checked against the SHA-256 GitHub gives for it."""
    h, got, shown = hashlib.sha256(), 0, -1
    try:
        with ask(new["url"], opener) as r, open(to, "wb") as f:
            while part := r.read(2 ** 20):
                got += len(part)
                if got > new["size"]:
                    break
                h.update(part)
                f.write(part)
                if (now := got * 100 // new["size"]) != shown:
                    shown = now
                    say(f"Downloading version {new['version']}... {now}%")
    except (OSError, http.client.HTTPException) as e:
        raise UpdateError("The new version could not be downloaded. Check your internet and disk space, and try again.") from e
    if got != new["size"] or h.hexdigest() != new["sha256"]:
        raise UpdateError("The download was damaged. Try again; this version still works.")


def unpack(zipped, to):
    """The app's folder out of its zip."""
    try:
        with zipfile.ZipFile(zipped) as z:
            if any(not n.startswith(NAME + "/") or ".." in n.split("/") for n in z.namelist()) or sum(i.file_size for i in z.infolist()) > MOST:
                raise UpdateError("The download is not this app.")
            z.extractall(to)
    except zipfile.BadZipFile as e:
        raise UpdateError("The download is not this app.") from e
    except OSError as e:
        raise UpdateError("The new version could not be unpacked. Is the disk full?") from e
    if not all((to / NAME / x).exists() for x in OURS[:2]):
        raise UpdateError("The download is not this app.")
    return to / NAME


def prepare(new, data, folder, say=lambda text: None, opener=urllib.request.urlopen):
    """Everything that can go wrong before the app closes. Returns the unpacked new app."""
    try:
        t = folder / "update.test"
        t.touch()
        t.unlink()
    except OSError as e:
        raise UpdateError(f"Windows does not let the app change its own folder. Move the folder somewhere else, or get the new version by hand: {PAGE}") from e
    if min(shutil.disk_usage(p).free for p in (folder, data)) < 2 * 2 ** 30:
        raise UpdateError("The update needs 2 GB of free disk space for a moment.")
    at = data / "update"
    shutil.rmtree(at, ignore_errors=True)
    at.mkdir(parents=True, exist_ok=True)
    download(new, at / "app.zip", say, opener)
    say("Unpacking...")
    app = unpack(at / "app.zip", at / "new")
    (at / "app.zip").unlink()
    return app


def fresh():
    """The environment for another copy of the app: PyInstaller's own notes about this one do not go along."""
    return {k: v for k, v in os.environ.items() if not k.startswith("_PYI")} | {"PYINSTALLER_RESET_ENVIRONMENT": "1"}


def hand_over(app, folder, popen=subprocess.Popen):
    """Start the new version from where it was unpacked; it waits for this one to close."""
    popen([str(app / EXE), "--replace", str(folder), str(os.getpid())], cwd=app.parent, env=fresh(), creationflags=HIDDEN, close_fds=True)


def wait_for(pid, most=60.):
    """Until that program has ended (or was gone already)."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x00100000, False, pid)                 # SYNCHRONIZE
    if h:
        k.WaitForSingleObject(ctypes.c_void_p(h), int(most * 1000))
        k.CloseHandle(ctypes.c_void_p(h))


def _again(job, most):
    """A virus scanner may hold a file for a moment."""
    end = time.monotonic() + most
    while True:
        try:
            return job()
        except OSError:
            if time.monotonic() > end:
                raise
            time.sleep(.3)


def swap(app, folder, patience=15.):
    """The new version's files into `folder`. If that fails, the old ones are put back and OSError is raised."""
    old = folder / "old version"
    shutil.rmtree(old, ignore_errors=True)
    old.mkdir(exist_ok=True)
    moved, put = [], []
    try:
        for x in OURS:
            if (folder / x).exists():
                _again(lambda: os.replace(folder / x, old / x), patience)
                moved.append(x)
        for x in OURS:
            if (app / x).exists():
                put.append(x)
                (shutil.copytree if (app / x).is_dir() else shutil.copy2)(app / x, folder / x)
    except OSError:
        for x in put:
            if (folder / x).is_dir():
                shutil.rmtree(folder / x, ignore_errors=True)
            else:
                (folder / x).unlink(missing_ok=True)
        for x in moved:
            _again(lambda: os.replace(old / x, folder / x), patience)
        shutil.rmtree(old, ignore_errors=True)
        raise
    shutil.rmtree(old, ignore_errors=True)


def replace(folder, pid, then=(), popen=subprocess.Popen):
    """What the new version does when it is started with --replace. `then`: arguments for the app it starts at the end."""
    folder, app = Path(folder), app_folder()
    wait_for(int(pid))
    try:
        swap(app, folder)
    except OSError as e:
        ctypes.windll.user32.MessageBoxW(None, f"The update did not work, so the version you had was kept.\n\n{e}\n\nYou can also get the new version by hand:\n{PAGE}",
                                         NAME, 0x30)
    popen([str(folder / EXE), *then], cwd=folder, env=fresh(), close_fds=True)


def clean(data):
    """Afterwards: what the update left behind. The helper may still be closing: then the next start does it."""
    shutil.rmtree(Path(data) / "update", ignore_errors=True)
