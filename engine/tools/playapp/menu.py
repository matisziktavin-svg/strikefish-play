import json
from pathlib import Path
STRIKERS = ('Luna', 'Juliette', 'Estelle', 'Dubu')
POSITIONS = {'Goalie': 'G', 'Midfield': 'M', 'Forward': 'B'}
LEAVE_KEY = 'F8'
RECORDING = 'Records the match inputs and movements, not video, and only on your own PC. To share your replays with Trademark, send the files in the Discord server.'
FIRST = dict(striker='Luna', position='Forward', record=False)

def trained(pool):
    from osbot.strikers import PLAYABLE
    out = set()
    for entry in pool:
        name, _, roles = str(entry).partition(':')
        out |= {(name, p) for p, r in POSITIONS.items() if r in (roles or PLAYABLE.get(name, ''))}
    return out

def spec(last, pool, news=''):
    last, known, places = ({**FIRST, **last}, trained(pool), list(POSITIONS))
    return dict(title='Strikefish Play', news=news, start='START MATCH', foot=f'{LEAVE_KEY} leaves a match and comes back here.   Offline practice only.', warning='The bots have not practised with a striker in that position: they may play oddly.', warn={f'{s}/{p}': True for s in STRIKERS for p in places if (s, p) not in known}, rows=[dict(label='Striker', options=list(STRIKERS), at=STRIKERS.index(last['striker']) + 1), dict(label='Position', options=places, at=places.index(last['position']) + 1), dict(label='Record match', options=['Off', 'On'], at=2 if last['record'] else 1, help=RECORDING)])

def chosen(at):
    return dict(striker=STRIKERS[at[0] - 1], position=list(POSITIONS)[at[1] - 1], record=at[2] == 2)

def lua(v):
    if isinstance(v, dict):
        return '{' + ', '.join((f'[{json.dumps(k)}] = {lua(x)}' for k, x in v.items())) + '}'
    if isinstance(v, (list, tuple)):
        return '{' + ', '.join(map(lua, v)) + '}'
    return json.dumps(v)

def load(path):
    try:
        d = json.loads(Path(path).read_text(encoding='utf-8'))
        if d['striker'] in STRIKERS and d['position'] in POSITIONS and isinstance(d['record'], bool):
            return {k: d[k] for k in FIRST}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return dict(FIRST)
