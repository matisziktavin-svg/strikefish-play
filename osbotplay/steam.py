"""Finds Omega Strikers through Steam's own library list, on whichever drive it is."""
import re
import winreg
from pathlib import Path

APP_ID = 1869590
EXE = Path("OmegaStrikers/Binaries/Win64/OmegaStrikers-Win64-Shipping.exe")


def steam_root():
    """Steam's folder as Windows knows it, or None."""
    for hive, key, name in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
        try:
            with winreg.OpenKey(hive, key) as k:
                root = Path(winreg.QueryValueEx(k, name)[0])
        except OSError:
            continue
        if root.is_dir():
            return root
    return None


def _values(path, name):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [v.replace("\\\\", "\\") for v in re.findall(rf'"{name}"\s+"([^"]*)"', text)]


def find_game(root=None):
    """The game's folder, or None if Steam or the game is not installed."""
    root = root or steam_root()
    if root is None:
        return None
    for library in [root, *map(Path, _values(root / "steamapps/libraryfolders.vdf", "path"))]:
        for name in _values(library / f"steamapps/appmanifest_{APP_ID}.acf", "installdir"):
            game = library / "steamapps/common" / name
            if (game / EXE).is_file():
                return game
    return None


def as_game(folder):
    """The game's folder for one the player picked (itself or a folder inside it), or None."""
    for f in (folder, *folder.parents):
        if (f / EXE).is_file():
            return f
    return None
