"""The bots on this PC, and newer ones from the app's GitHub releases (tag bot-N: bot.json and bot-N.zip)."""
import hashlib
import io
import json
import os
import re
import shutil
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import ENGINE, REPO

FILES = {"settings.json", "latest.pt", "draft.pt", "styles.jsonl"}
MOST = 200 * 2 ** 20                        # no bot is this big: a wrong file is not read to its end


class BotError(RuntimeError):
    """Its text is shown to the player."""


def get(url, most=MOST, opener=urllib.request.urlopen):
    try:
        with opener(urllib.request.Request(url, headers={"User-Agent": "Strikefish-Play"}), timeout=30) as r:
            data = r.read(most + 1)
    except urllib.error.HTTPError as e:
        raise BotError("GitHub asks to wait a while before looking again." if e.code in (403, 429) else f"GitHub answered {e.code}. Try again later.") from e
    except OSError as e:
        raise BotError("No connection to GitHub. Check your internet and try again.") from e
    if len(data) > most:
        raise BotError("The download is not a bot.")
    return data


class Bots:
    def __init__(self, folder, get=get, check=lambda folder: None):
        """folder: where the bots are kept; check(folder): None if the match engine can play that bot, else why not."""
        self.folder, self.get, self.check = Path(folder), get, check
        self.list = self.folder / "bots.json"

    def _read(self):
        try:
            d = json.loads(self.list.read_text(encoding="utf-8"))
            return [m for m in d if (self.folder / f"bot-{m['n']}" / "latest.pt").is_file()]
        except (OSError, ValueError, KeyError, TypeError):
            return []

    def now(self):
        """The bot to play with ({n, date, ...}), or None."""
        have = self._read()
        return have[0] if have else None

    def path(self):
        return self.folder / f"bot-{self.now()['n']}"

    def newest(self):
        """The newest bot's bot.json on GitHub, with its zip's address; None if there is none."""
        try:
            rel = json.loads(self.get(f"https://api.github.com/repos/{REPO}/releases?per_page=50"))
            tags = {int(m[1]): r for r in rel if not r.get("draft") and (m := re.fullmatch(r"bot-(\d+)", r["tag_name"]))}
            if not tags:
                return None
            at = {a["name"]: a["browser_download_url"] for a in tags[max(tags)]["assets"]}
            m = json.loads(self.get(at["bot.json"]))
            return dict(n=int(m["n"]), date=str(m["date"]), needs=int(m["needs"]), sha256=str(m["sha256"]), url=at[m["file"]])
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            raise BotError("GitHub's answer could not be read. Try again later.") from e

    def update(self):
        """Get the newest bot if it is newer. Returns what to tell the player."""
        new, old = self.newest(), self.now()
        if new is None and old is None:
            raise BotError("No bot has been published yet.")
        if new is None or (old and new["n"] <= old["n"]):
            return "You already have the newest bot."
        if new["needs"] > ENGINE:
            raise BotError("There is a newer bot, but it needs a newer version of this app. Update the app first, then press Update bot again.")
        self.add(self.get(new["url"]), new)
        return f"New bot from {new['date']} is ready."

    def add(self, data, m):
        """Unpack beside the old one, check it, and only then make it the bot to play with. The one before is kept."""
        if hashlib.sha256(data).hexdigest() != m["sha256"]:
            raise BotError("The download was damaged. Try again; your present bot is still there.")
        new, final = self.folder / f"bot-{m['n']}.new", self.folder / f"bot-{m['n']}"
        shutil.rmtree(new, ignore_errors=True)
        new.mkdir(parents=True)
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if not {"settings.json", "latest.pt"} <= set(z.namelist()) <= FILES or sum(i.file_size for i in z.infolist()) > MOST:
                    raise BotError("The download is not a bot.")
                z.extractall(new)
            why = self.check(new)
            if why:
                raise BotError(why)
        except BaseException as e:
            shutil.rmtree(new, ignore_errors=True)
            if isinstance(e, zipfile.BadZipFile):
                raise BotError("The download is not a bot.") from e
            raise
        have = [x for x in self._read() if x["n"] != m["n"]]
        shutil.rmtree(final, ignore_errors=True)
        os.replace(new, final)
        keep = [dict(n=m["n"], date=m["date"])] + have[:1]
        tmp = self.list.with_suffix(".tmp")
        tmp.write_text(json.dumps(keep), encoding="utf-8")
        os.replace(tmp, self.list)
        for d in self.folder.glob("bot-*"):
            if d.is_dir() and d.name not in {f"bot-{x['n']}" for x in keep}:
                shutil.rmtree(d, ignore_errors=True)
