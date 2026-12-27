import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile

import pytest

from osbotplay import update as U


def app_zip(names=(U.EXE, "_internal/a/b.dll", "README.md"), top=U.NAME + "/"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n in names:
            z.writestr(top + n, "new")
    return b.getvalue()


def web(tag="v9.1", data=b"", **change):
    a = dict(name=f"Strikefish-Play-{tag[1:]}.zip", size=len(data), digest="sha256:" + hashlib.sha256(data).hexdigest(), browser_download_url="https://x/app.zip") | change
    rel = json.dumps(dict(tag_name=tag, assets=[a])).encode()
    return lambda req, timeout: io.BytesIO(rel if "api.github.com" in req.full_url else data)


@pytest.fixture
def old(tmp_path):
    f = tmp_path / "Strikefish é Play"
    (f / "_internal").mkdir(parents=True)
    for n in (U.EXE, "_internal/gone.dll", "README.md", "my notes.txt"):
        (f / n).write_text("old")
    (tmp_path / "data").mkdir()
    return f, tmp_path / "data"


def tree(f):
    return {p.relative_to(f).as_posix(): p.read_text() for p in f.rglob("*") if p.is_file()}


def test_only_a_newer_app_is_offered(monkeypatch):
    monkeypatch.setattr(U, "VERSION", "1.9")
    assert U.newer(web("v1.10"))["version"] == "1.10"                      # numbers, not text
    assert U.newer(web("v1.9.1"))["version"] == "1.9.1"                    # a patch
    for no in (web("v1.9"), web("v1.8"), web("bot-7"), web("v2.0", name="other.zip"), web("v2.0", digest=None), web("v2.0", digest="md5:1")):
        assert U.newer(no) is None

    def off(req, timeout):
        raise OSError
    monkeypatch.setattr(U, "VERSION", "1.9.1")
    assert U.newer(web("v1.9.2")) and U.newer(web("v1.10")) and U.newer(web("v2.0"))
    assert not any(U.newer(web(v)) for v in ("v1.9", "v1.9.1", "v1.9.0", "v1.8.7", "v1.9.2.1"))
    assert U.newer(off) is None and U.newer(lambda r, timeout: io.BytesIO(b"<html>")) is None


def test_the_whole_update(old):
    f, data = old
    w, said = web(data=app_zip()), []
    new = U.prepare(U.newer(w), data, f, said.append, w)
    assert tree(f)[U.EXE] == "old" and "100%" in "".join(said)             # nothing touched yet
    U.swap(new, f)
    assert tree(f) == {U.EXE: "new", "_internal/a/b.dll": "new", "README.md": "new", "my notes.txt": "old"}
    U.clean(data)
    assert not list(data.iterdir())


@pytest.mark.parametrize("data, change, text", [(app_zip(), dict(digest="sha256:0"), "damaged"), (app_zip(), dict(size=9), "damaged"), (b"no zip", {}, "not this app"),
                                                (app_zip(top="x/"), {}, "not this app"), (app_zip(["../../evil"]), {}, "not this app"), (app_zip(["README.md"]), {}, "not this app")])
def test_a_wrong_download_changes_nothing(old, data, change, text):
    f, d = old
    before, w = tree(f), web(data=data, **change)
    with pytest.raises(U.UpdateError, match=text):
        U.prepare(U.newer(w), d, f, opener=w)
    assert tree(f) == before


def test_a_file_in_use_brings_the_old_version_back(old):
    f, data = old
    w, before = web(data=app_zip()), tree(f)
    new = U.prepare(U.newer(w), data, f, opener=w)
    with open(f / "_internal/gone.dll"), pytest.raises(OSError):
        U.swap(new, f, patience=.5)
    assert tree(f) == before


def test_a_full_disk_brings_the_old_version_back(old, monkeypatch):
    f, data = old
    w, before = web(data=app_zip()), tree(f)
    new = U.prepare(U.newer(w), data, f, opener=w)

    def full(a, b):
        b.write_text("half")
        raise OSError("disk full")
    monkeypatch.setattr(U.shutil, "copy2", full)
    with pytest.raises(OSError):
        U.swap(new, f, patience=.5)
    assert tree(f) == before


def test_it_waits_for_the_old_one_and_starts_the_new_one(old, monkeypatch):
    f, data = old
    w, started = web(data=app_zip()), []
    new = U.prepare(U.newer(w), data, f, opener=w)
    monkeypatch.setattr(U, "app_folder", lambda: new)
    monkeypatch.setitem(os.environ, "_PYI_ARCHIVE_FILE", "x")
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1)"], creationflags=U.HIDDEN)

    def popen(cmd, **k):
        assert p.poll() is not None and "_PYI_ARCHIVE_FILE" not in k["env"]
        started.append(cmd)
    U.replace(str(f), str(p.pid), popen=popen)
    assert started == [[str(f / U.EXE)]] and tree(f)[U.EXE] == "new"
