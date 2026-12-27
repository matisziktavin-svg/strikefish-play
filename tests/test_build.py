import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402


def test_the_engines_imports_are_found(tmp_path):
    (tmp_path / "a.py").write_text("import torch.nn as nn\nfrom osbot import sim\nfrom . import b\ndef f():\n    import cv2\n    from ctypes import wintypes\n")
    assert build.imports(tmp_path) == ["ctypes", "cv2", "torch.nn"]


def test_nothing_needed_is_left_out():
    if (ROOT / "engine").is_dir():
        assert not set(build.LEAVE_OUT) & {m.split(".")[0] for m in build.imports(ROOT / "engine")}
