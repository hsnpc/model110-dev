"""Read low notes at fixed times using acoustic references independent of both engines."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import argparse
import gzip
import math
import os

import numpy as np

from reference import CORE, batches, ident, read, rings, write
from compare import suite
from displacements import score
import bass

TICKS = (300, 500, 700, 900)
WINDOWS = ((100, 160), (360, 500))
BUCKETS = ('family', 'instrument', 'rate', 'route', 'mode', 'panel')


def acoustic(clip, pcm):
    c = suite.catalog[clip]
    available = round(float(c['available_ms'])*48)
    samples = np.fromfile(pcm/(clip+'-48000-direct'), dtype='<f4')
    x = samples[24000:24000+available].astype(float)
    nominal = 440*2**((int(c['midi'])-69)/12)
    for tick in TICKS:
        n = tick*48
        for short, long in WINDOWS:
            if n+24*long > len(x):
                continue
            p, q = (bass.lines(x[n-24*span:n+24*span], nominal) for span in (short, long))
            good = {k: math.sqrt(p[k][0]*q[k][0]) for k in sorted(p.keys() & q.keys())
                    if nominal*k*short >= 7000 and abs(score.cents(p[k][0], q[k][0])) <= 5}
            upper = [hz for k, hz in good.items() if k > 1]
            mid = median(upper) if upper else 0
            agreed = [f for f in upper if abs(score.cents(f, mid)) <= 3]
            yield dict(id=clip, note=c['note'], tick=tick, windows=f'{short}/{long}',
                       orders=' '.join(map(str, good)), agree=len(agreed), root=good.get(1, ''),
                       upper=median(agreed) if len(agreed) >= 3 else '')


def prepare(root):
    chosen = sorted(k for k, c in suite.catalog.items() if int(c['midi']) < 48)
    assert len(chosen) == 572
    guides = [g for clip in chosen for g in acoustic(clip, root/'lab/pcm')]
    write(root/'compact/bass-grid-references.csv', guides)
    print('Low-note references', len(chosen), len(guides), flush=True)


def estimates(row, raw, references):
    values = {int(t[0]): float(t[2]) for t in
              (b.split(b',') for b in raw.splitlines()[1:])}
    rate, pad = int(row['rate']), int(row['pad'])
    hop = 1050 if rate == 44100 else 1144
    for tick in TICKS:
        when = rate//2 + pad + tick*rate//1000
        sample = min(values, key=lambda s: abs(s-when))
        if not references.get(tick):
            continue
        assert 2*abs(when-sample) <= hop
        for span, kind, ref in references[tick]:
            hz = values[sample]
            yield tick, sample, span, kind, hz, ref


def scan(root, cache, reference):
    folder = root/'compact'
    cases = defaultdict(lambda: defaultdict(list))
    for r in read(folder/'bass-grid-references.csv'):
        for k in ('root', 'upper'):
            if r[k]:
                cases[r['id']][int(r['tick'])].append((r['windows'], k, float(r[k])))
    table = root/('base/bank' if reference else 'results')/'runs.csv.gz'
    deltas = defaultdict(dict)
    if not reference:
        for e in read(folder/'changed.csv'):
            deltas[ident(e)][int(e['sample'])] = float(e['dev9_hz']), float(e['dev10_hz'])
    edited = []
    totals = defaultdict(Counter)
    clips, instruments, starts = set(), set(), 0
    for name, rows in batches(table):
        selected = [int(suite.catalog[r['id']]['midi']) < 48 for r in rows]
        if not any(selected):
            continue
        blocks = gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
        for row, raw, active in zip(rows, blocks, selected, strict=True):
            if not active:
                continue
            assert rings.sha(raw) == row['sha']
            starts += 1
            clips.add(row['id'])
            instruments.add(row['instrument'])
            outcomes = defaultdict(Counter)
            changes = deltas[ident(row)]
            for tick, sample, span, kind, hz, ref in estimates(row, raw, cases[row['id']]):
                c = outcomes[span, kind]
                c['probes'] += 1
                if not hz:
                    c['missing'] += 1
                    continue
                prior, after = changes.get(sample, (hz, hz))
                assert hz == after and prior > 0
                x, y = score.cents(prior, ref), score.cents(after, ref)
                if x != y:
                    meta = {k: row[k] for k in (*rings.KEY, 'instrument', 'note')}
                    edited.append(meta | dict(tick=tick, sample=sample, windows=span,
                                             guide=kind, guide_hz=ref, dev9_c=x, dev10_c=y))
                c.update(tracked=1, changed=int(x!=y), closer=int(abs(x)>abs(y)), farther=int(abs(y)>abs(x)))
                for ver, err in [('dev9', x), ('dev10', y)]:
                    c[ver+'_within1'] += abs(err) <= 1
                    c[ver+'_within5'] += abs(err) <= 5
                    c[ver+'_outside50'] += abs(err) > 50
                    if abs(err) <= 50:
                        c[ver+'_abs'] += abs(err)
                        c[ver+'_sum'] += err
            groups = [('total', 'all'), ('register', 'A0-B1' if row['band']=='A0-B1' else 'C2-B2')]
            groups += [(k, row[k]) for k in BUCKETS]
            for span, kind in ((f'{a}/{b}', k) for a,b in WINDOWS for k in ('root','upper')):
                val = outcomes[span,kind]
                val.update(starts=1, supported_starts=int(bool(val['probes'])))
                for axis, value in groups:
                    totals[axis, value, span, kind].update(val)
    assert (len(clips), len(instruments), starts) == (572, 28, 11520)
    result = []
    for (axis, value, span, kind), c in sorted(totals.items()):
        assert c['probes'] == c['tracked'] + c['missing']
        row = dict(axis=axis, value=value, windows=span, guide=kind)
        row.update({k: c[k] for k in ['starts','supported_starts','probes','missing','tracked']})
        for ver in (['dev9'] if reference else ['dev9','dev10']):
            for m in ('within1','within5','outside50'):
                row[ver+'_'+m] = c[ver+'_'+m]
            n = c['tracked']-c[ver+'_outside50']
            for field, key in [('mae50','abs'),('bias50','sum')]:
                row[ver+'_'+field] = c[ver+'_'+key]/n if n else ''
        if not reference:
            row.update({k: c[k] for k in ['changed','closer','farther']})
        if axis == 'total':
            print(row, flush=True)
        result.append(row)
    if reference:
        write(root/'bass-dev9.csv', result)
    else:
        check = root/'bass-dev9.csv'
        if check.exists():
            for fixed, observed in zip(read(check), result, strict=True):
                assert all(v == str(observed[key]) for key,v in fixed.items())
        write(folder/'bass-grid.csv', result)
        fields = [*rings.KEY,'instrument','note','tick','sample','windows','guide','guide_hz','dev9_c','dev10_c']
        write(folder/'bass-grid-changes.csv', edited, fields)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=['prepare','baseline','compare'])
    p.add_argument('--reference-cache',type=Path)
    args = p.parse_args()
    root = Path(os.environ['SCRATCH'])/'next'
    if args.stage == 'prepare':
        prepare(root)
    elif args.stage == 'baseline':
        scan(root, args.reference_cache/CORE, True)
    else:
        scan(root, root/'lab/cache'/rings.sha((root/'native/core.a').read_bytes()), False)
