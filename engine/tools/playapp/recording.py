import json
import zipfile
from pathlib import Path

def pack(raw, trace, out, info):
    parts = sorted(Path(raw).glob(f'{trace}_*.jsonl'))
    parts = [p for p in parts if p.stat().st_size > 0]
    if not parts:
        return None
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    done, new = (out / f'{trace}.osbmatch', out / f'{trace}.part')
    with zipfile.ZipFile(new, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr('match.json', json.dumps(info, indent=1))
        for p in parts:
            z.write(p, p.name[len(trace) + 1:])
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
