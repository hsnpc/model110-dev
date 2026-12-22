"""Replay the frozen upper-harmonic and recovery review panel with a native core."""
import csv
import hashlib
import math
import os
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
D = here.parents[2]
R = Path(os.environ['R'])
W = Path(os.environ['W'])
A = Path(os.environ['A'])
C = A / 'app/src/main/cpp'
B = Path(os.environ['B'])
O = Path(os.environ['O'])
O.mkdir(exist_ok=True, parents=True)


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def digest(d):
    return hashlib.sha256(d).hexdigest()


cases = read(here.parent / 'prestudy/results/late-queue.csv')
protected = read(here.parent / 'prestudy/results/adverse-traces.csv')
catalog = {r['id']: r for r in read(R / 'catalog.csv')}
assert len(cases) == 60 and len(protected) == 19


def key(r):
    return r['id'], int(r['rate']), r['mode'], r['route'], int(r.get('pad', 0))


def prepare(k):
    import soundfile as sf
    from scipy.signal import resample_poly

    ident, sr, mode, path, pad = k
    row = catalog[ident]
    f = R / row['clip']
    assert digest(f.read_bytes()) == row['clip_sha256']
    x, rate = sf.read(f)
    g = math.gcd(rate, sr)
    data = resample_poly(x, sr // g, rate // g, window=('kaiser', 8.6))
    if path == 'mic':
        data *= 10 ** (-42 / 20)
    return bytes(4 * pad) + data.astype('<f4').tobytes()


def build():
    template = (D / 'tests/real/play.cpp').read_text()
    assert template.count('strong ? -68.0 : -66.0;') == 1
    for nm in ['play', 'pro']:
        src = B / (nm + '.cpp')
        src.write_text(template if nm == 'play' else
                       template.replace('strong ? -68.0 : -66.0;', '-66.0;'))
        subprocess.run(['g++', '-O3', '-std=c++17', '-I' + str(C), src,
                        B / 'core.a', '-pthread', '-o', B / nm], check=True)


def run(k):
    ident, sr, mode, path, pad = k
    temp = W / 'pcm' / '-'.join(map(str, k))
    if not temp.exists():
        temp.write_bytes(prepare(k))
    exe = B / ('pro' if mode == 'prostrong' else 'play')
    pr = subprocess.run([exe, str(sr), 'standard' if mode == 'standard' else 'strong',
                         temp, path], capture_output=True, check=True)
    raw = pr.stdout.strip()
    a = np.loadtxt(raw.splitlines(), delimiter=',', skiprows=1, ndmin=2)
    times = (a[:, 0] - sr // 2 - pad) * 1000 / sr
    return k, (times, a[:, 2], digest(raw))


def main():
    (W / 'pcm').mkdir(exist_ok=True, parents=True)
    label = os.environ.get('LABEL', 'candidate')
    keys = sorted(set(key(r) for r in cases + protected))
    with ThreadPoolExecutor(int(os.getenv("TAIL_WORKERS", "2"))) as pool:
        results = dict(pool.map(run, keys))
    if label == 'v017':
        refs = {(*f.name.split('-')[:3], r['id']): r['sha']
                for f in (D / 'validation/v017/decay').glob('*-17.csv') for r in read(f)}
    rows = []
    for j, r in enumerate(cases):
        ident, sr, mode, path, pad = key(r)
        times, hz, sha = results[key(r)]
        if label == 'v017':
            assert sha == refs[str(sr), path, mode, ident]
        m = (times >= max(500, float(r['start']) - .001)) & (times < float(r['stop']) - .001)
        assert m.sum() == int(r['late_count']), (ident, m.sum(), r)
        base = 440 * 2 ** ((int(catalog[ident]['midi']) - 69) / 12)
        e = 1200 * np.log2(np.maximum(hz[m], 1e-6) / base)
        matched = np.abs(e) < 50
        upper = np.abs(e - 1200 * np.log2(int(r['order']))) <= 50
        if label == 'v017':
            assert upper.sum() == int(r['matched_order_hops'])
        marks = ''.join('+' if ok else '-' if f == 0 else 'u' if up else 'x'
                        for f, ok, up in zip(hz[m], matched, upper))
        rows.append(dict(index=j, id=ident, mode=mode, rate=sr, route=path,
                         group='initial' if r['stage'] == 'unestablished' else 'prior',
                         truth_hz=round(base, 5), start_ms=r['start'], order=r['order'],
                         hops=len(marks), correct=marks.count('+'), blank=marks.count('-'),
                         other=marks.count('x'), upper=marks.count('u'),
                         persistent=int('uuu' in marks), trace=marks, sha=sha))
    save(O / (label + '-runs.csv'), rows)
    for group in ['prior', 'initial']:
        g = [r for r in rows if r['group'] == group]
        fields = ('hops', 'correct', 'upper', 'other', 'blank', 'persistent')
        print(label, group, {k: sum(r[k] for r in g) for k in fields})
    rows = []
    for j, r in enumerate(protected):
        times, hz, sha = results[key(r)]
        i = np.argmin(abs(times - float(r['ms'])))
        assert abs(times[i] - float(r['ms'])) < .001
        if label == 'v017':
            assert abs(hz[i] - float(r['hz'])) < 1e-4
        ref = float(r['source'])

        def mark(f):
            return '-' if not f else '+' if abs(1200 * math.log2(f / ref)) < 50 else 'x'

        rows.append(dict(index=j, id=r['id'], mode=r['mode'], rate=r['rate'],
                         route=r['route'], pad=r['pad'], ms=r['ms'], source_hz=ref,
                         before=mark(float(r['hz'])), after=mark(hz[i]),
                         hz=round(hz[i], 6), sha=sha))
    save(O / (label + '-extensions.csv'), rows)
    print(label, Counter((r['before'], r['after']) for r in rows))


if __name__ == '__main__':
    build()
    main()
