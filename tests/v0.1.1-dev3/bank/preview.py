"""Replay the 65 dev2 changes on any candidate. This is a diagnostic, never a sampling rule."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
from statistics import mean
import math
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
BASE = DEV / 'validation/v0.1.1-dev2/bank'
sys.path.insert(0, str(DEV / 'tests/v0.1.1-dev2/bank'))
import rings


def panel():
    groups = defaultdict(list)
    with (BASE / 'local.csv').open() as f:
        for r in csv.DictReader(f):
            groups[tuple(r[k] for k in rings.KEY)].append(r)
    assert len(groups) == 65 and sum(map(len, groups.values())) == 229
    return groups


def measure(groups, samples):
    rows = []
    for key, group in groups.items():
        assert [int(x['sample']) for x in group] == sorted(int(x['sample']) for x in group)
        pair = len(group) > 1 and all(x['guide_hz'] for x in (group[0], group[-1]))
        for i, r in enumerate(group):
            hz = float(samples[key][int(r['sample'])])
            t = dict(r, position=i+1, length=len(group), paired=int(pair),
                     dev3_hz=hz, e3_c='', window_e3_c='')
            for guide, error in [('guide_hz','e3_c'), ('window_hz','window_e3_c')]:
                if hz > 0 and r[guide]:
                    for i in (1, 2, 3):
                        t[error.replace('3', str(i))] = 1200 * math.log2(float(t[f'dev{i}_hz']) / float(r[guide]))
            rows.append(t)
    return rows


def summary(rows):
    for label, group in [
            ('all', rows),
            ('first', [r for r in rows if r['paired'] and r['position']==1]),
            ('last', [r for r in rows if r['paired'] and r['position']==r['length']])]:
        for scope in ['', 'window_']:
            def errors(r):
                return [r[scope + f'e{i}_c'] for i in (1,2,3)]
            valid = [[abs(float(x)) for x in errors(r)] for r in group if '' not in errors(r)]
            assert label == 'all' or len(group)==55
            assert len(group) == len([r for r in group if float(r['dev3_hz']) > 0])
            yield dict(group=label, guide=scope.rstrip('_') or 'callback',
                       total=len(group), supported=len(valid),
                       clips=len({r['id'] for r in group}),
                       changed=sum(float(r['dev2_hz'])!=float(r['dev3_hz']) for r in group),
                       **{f'dev{i}_mae_c':round(mean(x),6)
                          for i,x in enumerate(zip(*valid),1)},
                       closer=sum(b>c for a,b,c in valid),
                       farther=sum(c>b for a,b,c in valid))


def save(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def preview(a):
    groups = panel()
    a.out.mkdir(parents=True, exist_ok=True)
    player = rings.player(a.app, a.core, a.out)
    def play(key):
        panel, ident, rate, route, mode, pad = key
        file = a.pcm / f'{ident}-{rate}-{route}'
        with tempfile.TemporaryDirectory(dir=a.out) as td:
            if int(pad):
                dst = Path(td)/'input.f32'
                dst.write_bytes(bytes(4*int(pad)) + file.read_bytes())
                file = dst
            raw = subprocess.check_output([player, rate, mode, file, route])
        vals = [line.split(b',', 3) for line in raw.strip().splitlines()[1:]]
        return key, {int(n): float(hz) for n, tracked, hz, rest in vals}
    with ThreadPoolExecutor(a.jobs) as pool:
        pitches = dict(pool.map(play, groups))
    rows = measure(groups, pitches)
    save(a.out/'frozen.csv', rows)
    stats = list(summary(rows))
    save(a.out/'frozen-summary.csv', stats)
    for result in stats:
        print(result)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['app', 'core', 'pcm', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--jobs', type=int, default=1)
    preview(p.parse_args())
