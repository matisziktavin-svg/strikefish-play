"""Strikefish Play. Without arguments: the window. --engine play BOT | check FOLDER: the match engine (core.py starts it, hidden).
--replace FOLDER PID: put this version in place of the one in FOLDER (update.py)."""
import sys


def engine(what, arg):
    from osbotplay.core import ENGINE
    sys.path.insert(0, str(ENGINE))
    if what == "check":
        from tools.playapp.bot_check import check_bot
        print("BOT " + (check_bot(arg) or "ok"), flush=True)
    else:
        from tools.playapp import play
        sys.argv = ["play", arg]
        play.main()


def main():
    if sys.argv[1:2] == ["--engine"]:
        engine(*sys.argv[2:4])
    elif sys.argv[1:2] == ["--replace"]:
        from osbotplay.update import replace
        replace(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        from osbotplay.window import main as window
        window()


if __name__ == "__main__":
    main()
