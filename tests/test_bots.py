import hashlib
import io
import json
import zipfile

import pytest

from osbotplay import ENGINE
from osbotplay.bots import Bots, BotError


def bot(**files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, t in {"settings.json": "{}", "latest.pt": "brain", **{k.replace("__", "."): v for k, v in files.items()}}.items():
            z.writestr(n, t)
    return b.getvalue()


class Web:
    """GitHub with some bots: {n: (zip, bot.json changes)}."""

    def __init__(self, bots):
        self.at, rel = {}, [dict(tag_name="v1.0", assets=[])]
        for n, (data, change) in bots.items():
            m = dict(n=n, date=f"2026-12-{n:02d}", needs=1, file=f"bot-{n}.zip", sha256=hashlib.sha256(data).hexdigest()) | change
            self.at |= {f"u/{n}.json": json.dumps(m).encode(), f"u/{n}.zip": data}
            rel.append(dict(tag_name=f"bot-{n}", assets=[dict(name="bot.json", browser_download_url=f"u/{n}.json"),
                                                        dict(name=f"bot-{n}.zip", browser_download_url=f"u/{n}.zip")]))
        self.rel = json.dumps(rel).encode()

    def __call__(self, url, **k):
        return self.rel if "api.github.com" in url else self.at[url]


def test_first_then_newer_then_nothing_new(tmp_path):
    b = Bots(tmp_path, Web({2: (bot(), {})}))
    assert b.now() is None
    assert "2026-12-02" in b.update() and b.now()["n"] == 2 and (b.path() / "latest.pt").read_text() == "brain"
    assert "already" in b.update()
    b.get = Web({2: (bot(), {}), 10: (bot(), {}), 9: (bot(), {})})                                 # 10 is newer than 9: numbers, not text
    b.update()
    assert b.now()["n"] == 10 and (tmp_path / "bot-2").is_dir()                                    # the one before is kept
    b.get = Web({11: (bot(), {})})
    b.update()
    assert {p.name for p in tmp_path.iterdir() if p.is_dir()} == {"bot-11", "bot-10"}


@pytest.mark.parametrize("data, change, why", [
    (bot(), dict(sha256="0"), "damaged"), (bot(), dict(needs=ENGINE + 1), "newer version of this app"), (b"no zip", {}, "not a bot"),
    (bot(evil__exe="x"), {}, "not a bot"),
])
def test_a_bad_bot_leaves_the_old_one(tmp_path, data, change, why):
    b = Bots(tmp_path, Web({1: (bot(), {})}))
    b.update()
    b.get = Web({2: (data, change)})
    with pytest.raises(BotError, match=why):
        b.update()
    assert b.now()["n"] == 1 and [p.name for p in tmp_path.iterdir() if p.is_dir()] == ["bot-1"]


def test_a_bot_the_engine_cannot_play_is_not_taken(tmp_path):
    b = Bots(tmp_path, Web({1: (bot(), {})}), check=lambda f: "This bot needs a newer version of the app.")
    with pytest.raises(BotError, match="newer version"):
        b.update()
    assert b.now() is None and not list(tmp_path.glob("bot-*"))


def test_a_damaged_list_or_a_deleted_bot_is_no_bot(tmp_path):
    b = Bots(tmp_path, Web({1: (bot(), {})}))
    b.update()
    (tmp_path / "bot-1/latest.pt").unlink()
    assert b.now() is None and "ready" in b.update() and b.now()["n"] == 1
    (tmp_path / "bots.json").write_text("{")
    assert b.now() is None


def test_unreadable_answers(tmp_path):
    for answer in (b"<html>", b'{"message": "x"}', b"[]"):
        b = Bots(tmp_path, lambda url, answer=answer, **k: answer)
        if answer == b"[]":
            with pytest.raises(BotError, match="published"):
                b.update()
        else:
            with pytest.raises(BotError, match="could not be read"):
                b.update()
