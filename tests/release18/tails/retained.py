"""Replay releases changed by the previous decay patch to check retention."""
import math
import os
from concurrent.futures import ThreadPoolExecutor

from check import D, O, catalog, key, read, run, save
from collections import Counter

f = D / 'validation/v017/decay'
group = {key(r): r['new'] for r in read(f / 'start-changes.csv')}
for r in read(f / 'changed.csv'):
    ident, sr, mode, path, pad = key(r)
    z = next((x for x in read(f / f'{sr}-{path}-{mode}-17.csv') if x['id'] == ident))
    group[key(r)] = z['early'] + z['late'] + z['end']


def compare(k):
    _, (t, h, sha) = run(k)
    r = catalog[k[0]]
    ref = 440 * 2 ** ((int(r['midi']) - 69) / 12)
    labels = group[k]
    h = h[(t >= 0) & (t < float(r['available_ms']) - 1e-05)][:len(labels)]
    marks = ''.join(('-' if f == 0 else '+' if abs(1200 * math.log2(f / ref)) < 50 else 'x' for f in h))
    assert len(marks) == len(labels), (k, len(marks), len(labels), t[-1])
    a = ''.join((i if i in '+-' else 'x' for i in labels))
    pairs = Counter(zip(a, marks))
    return dict(id=k[0], rate=k[1], mode=k[2], route=k[3], pad=k[4], v017=a, new=marks,
            loss=pairs['+', '-'] + pairs['+', 'x'], fixed=pairs['x', '+'], suppressed=pairs['x', '-'],
            off=pairs['+', 'x'] + pairs['-', 'x'],
            gain=pairs['-', '+'])


with ThreadPoolExecutor(int(os.getenv('TAIL_WORKERS', '2'))) as pool:
    results = list(pool.map(compare, group))
save(O / (os.environ['LABEL'] + '-retained.csv'), results)
print(len(results), {k: sum((r[k] for r in results)) for k in ['loss', 'fixed', 'suppressed', 'off', 'gain']}, flush=True)
print(Counter((r['id'] for r in results if r['loss'] or r['off'])))
