import json
import re
import zipfile
from pathlib import Path
from tools.playapp import credit

def corrected(parts, trace, info):
    try:
        number = {p: int(m[1]) for p in parts if (m := re.search('_r(\\d+)\\.jsonl$', p.name))}
        look = next((p for p in parts if p.name == f'{trace}_looks.jsonl'))
        rounds, looks = ({n: credit.load(p.read_text(encoding='utf-8')) for p, n in number.items()}, credit.load(look.read_text(encoding='utf-8')))
        goals, bars = credit.correct(rounds, looks)
        text = lambda rows: ''.join((json.dumps(r, separators=(',', ':')) + '\n' for r in rows))
        stats = dict(info.get('stats') or {})
        stats.update({k: v for k, v in (('own_goals', goals), ('own_bars', bars)) if k in stats})
        return ({p: text(rounds[n]) for p, n in number.items()} | {look: text(looks)}, info | ({'stats': stats} if stats else {}))
    except Exception:
        return ({}, info)

def pack(raw, trace, out, info):
    parts = sorted(Path(raw).glob(f'{trace}_*.jsonl'))
    parts = [p for p in parts if p.stat().st_size > 0]
    if not parts:
        return None
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    done, new = (out / f'{trace}.osbmatch', out / f'{trace}.part')
    text, info = corrected(parts, trace, info)
    with zipfile.ZipFile(new, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr('match.json', json.dumps(info, indent=1))
        for p in parts:
            z.writestr(p.name[len(trace) + 1:], text[p]) if p in text else z.write(p, p.name[len(trace) + 1:])
    new.replace(done)
    for p in parts:
        p.unlink()
    return done

def unpack(file, out, name):
    with zipfile.ZipFile(file) as z:
        info = json.loads(z.read('match.json'))
        for n in z.namelist():
            if n != 'match.json':
                if '/' in n or '\\' in n or '..' in n or (not n.endswith('.jsonl')):
                    raise ValueError(f'not a match file: {n!r}')
                (Path(out) / f'{name}_{n}').write_bytes(z.read(n))
    return info
