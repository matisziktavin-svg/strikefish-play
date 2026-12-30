import json
from pathlib import Path

def own_aim(sizes):
    return {k for k in sizes if str(k).startswith('own_aim')}

def check_bot(folder):
    folder = Path(folder)
    newer = 'This bot needs a newer version of the app.'
    try:
        settings = json.loads((folder / 'settings.json').read_text(encoding='utf-8'))
        game, pool = (settings.get('game') or {}, settings.get('pool') or [])
    except (OSError, ValueError, AttributeError):
        return "This bot's settings are missing or damaged. Download it again."
    if not (folder / 'latest.pt').is_file():
        return "This bot's brain file is missing. Download it again."
    from osbot.sim import parse_game
    from osbot.strikers import IDS
    try:
        parse_game([f'{k}={v}' for k, v in game.items()])
    except (ValueError, AttributeError):
        return newer
    if not pool or any((str(p).partition(':')[0] not in IDS for p in pool)):
        return newer
    import pickle
    import torch
    from osbot import team_model
    from osbot.team_model import load_team
    try:
        brain = torch.load(folder / 'latest.pt', map_location='cpu', weights_only=True)
        if own_aim(brain['sizes']) - set(getattr(team_model, 'OWN_AIM_KEYS', ())):
            return newer
        load_team(str(folder / 'latest.pt'), 'cpu')
    except (pickle.UnpicklingError, EOFError, OSError):
        return "This bot's brain file is damaged. Download it again."
    except Exception:
        return newer
    return None
