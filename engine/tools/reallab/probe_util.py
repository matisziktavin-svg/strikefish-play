import json
import time
from pathlib import Path
from . import lab
TRACES = Path(__file__).resolve().parent / 'traces'

def probe(name, setup_lua, seconds, steps_lua='{}', every_lua='nil'):
    path = (TRACES / f'{name}.jsonl').as_posix()
    lab.lua(f'local X=LABX; local c=assert(X.ctx())\n{setup_lua}\nreturn X.probe([[{path}]], {seconds}, {steps_lua}, {every_lua})')
    time.sleep(seconds + 0.5)
    for _ in range(50):
        if not lab.lua("return LABX.recording() and 'yes' or 'no'") == 'yes':
            break
        time.sleep(0.1)
    return load(name)

def load(name):
    rows = [json.loads(l) for l in open(TRACES / f'{name}.jsonl')]
    t0 = rows[0]['t']
    for r in rows:
        r['t'] -= t0
    return rows

def speed(v):
    return (v[0] ** 2 + v[1] ** 2) ** 0.5

def events(rows):
    return [(round(r['t'], 3), e) for r in rows for e in r.get('ev', [])]
