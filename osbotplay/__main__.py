"""osBot Play. Without arguments: the window. --engine play BOT | check FOLDER: the match engine (core.py starts it, hidden)."""
import sys


def engine(what, arg):
    from .core import ENGINE
    sys.path.insert(0, str(ENGINE))
    if what == "check":
        from tools.playapp.bot_check import check_bot
        print("BOT " + (check_bot(arg) or "ok"), flush=True)
    else:
        from tools.playapp import play
        sys.argv = ["play", arg]
        play.main()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        engine(*sys.argv[2:4])
    else:
        from .window import main
        main()
