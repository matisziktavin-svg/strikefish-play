"""Builds the app: dist/Strikefish Play/ (a folder) and dist/Strikefish-Play-<version>.zip. Run with the build environment's Python:

    .venv-build/Scripts/python.exe build.py

engine/ (made from the private Strikefish repo by its tools.playapp.build_engine) and first_bot/ (made by tools.playapp.pack_bot) go in as they are."""
import ast
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from osbotplay import VERSION

ROOT = Path(__file__).resolve().parent
NAME = "Strikefish Play"
OWN = {"osbot", "tools", "osbotplay"}
LEAVE_OUT = ("matplotlib", "PIL", "IPython", "pytest", "lupa", "tensorboard", "pandas", "scipy", "torchvision", "torchaudio")


def imports(folder):
    """Every module the engine's sources name: PyInstaller does not see them, because the engine is packed as plain files."""
    out = set()
    for f in Path(folder).rglob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                out |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                out.add(n.module)
    return sorted(m for m in out if m.split(".")[0] not in OWN)


def main():
    for need in ("engine/tools/playapp/play.py", "engine/tools/reallab/mod/OsBotLab/Scripts/release.lua", "first_bot/bot.json"):
        if not (ROOT / need).is_file():
            sys.exit(f"missing: {need}")
    for p in (ROOT / "engine").rglob("__pycache__"):
        shutil.rmtree(p)
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", NAME, "--log-level", "WARN",
           "--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build"),
           "--add-data", f"{ROOT / 'engine'};engine", "--add-data", f"{ROOT / 'first_bot'};first_bot", "--paths", str(ROOT)]
    needed = imports(ROOT / "engine")
    if set(LEAVE_OUT) & {m.split(".")[0] for m in needed}:
        sys.exit("LEAVE_OUT holds something the engine needs")
    for m in needed:
        cmd += ["--hidden-import", m]
    for m in LEAVE_OUT:
        cmd += ["--exclude-module", m]
    subprocess.run([*cmd, str(ROOT / "run.py")], check=True, cwd=ROOT, creationflags=0x08000000)
    folder = ROOT / "dist" / NAME
    for f in folder.rglob("opencv_videoio_ffmpeg*.dll"):      # video reading: not used here, 30 MB
        f.unlink()
    for f in ("LICENSE", "README.md"):
        if (ROOT / f).is_file():
            shutil.copy(ROOT / f, folder / (f if "." in f else f + ".txt"))
    out = ROOT / "dist" / f"Strikefish-Play-{VERSION}.zip"
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files:
            z.write(p, Path(NAME) / p.relative_to(folder))
    print(f"{folder}: {len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.0f} MB; zip {out.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
