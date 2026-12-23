"""Count adjacent changes over the full bank for dev8, dev9 and dev12."""
import gzip
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from reference import REF, batches, ident, read, rings, write


def restore(current, deltas, version):
    """Reverse a list of frequency-only edits and verify both native stream digests."""
    before, after = ('dev9', 'dev12') if version == 12 else ('dev8', 'dev9')
    swaps = defaultdict(dict)
    for row in read(deltas/'changed.csv'):
        swaps[ident(row)][row['sample'].encode()] = (
            float(row[before+'_hz']), float(row[after+'_hz']))
    digests = {ident(r): r for r in read(deltas/'changed-streams.csv')}
    assert set(swaps) == set(digests)

    def previous(key, block):
        if key not in swaps:
            return block
        changes, hashes = swaps.pop(key), digests.pop(key)
        assert rings.sha(block) == hashes[after]
        lines = block.splitlines()
        for i, line in enumerate(lines):
            sample, *fields = line.split(b',')
            if sample in changes:
                old, new = changes.pop(sample)
                assert fields[0] == b'1' and float(fields[1]) == new
                fields[1] = format(old, '.17g').encode()
                lines[i] = b','.join([sample, *fields])
        assert not changes
        result = b'\n'.join(lines)
        assert rings.sha(result) == hashes[before]
        return result

    for key, block in current:
        yield key, previous(key, block)
    assert not swaps and not digests


def count(block):
    """Return supported step and triple counts, then threshold exceedances."""
    steps = triples = s1 = s3 = s5 = e1 = e3 = e5 = 0
    last_key = last_step = None
    for line in block.splitlines()[1:]:
        _, valid, value, target, *_ = line.split(b',')
        if valid != b'1':
            last_key = None
            last_step = None
            continue
        hz = float(value)
        if last_key == target:
            step = 1200*math.log2(hz/last_hz)
            steps += 1
            s1 += abs(step) > 1
            s3 += abs(step) > 3
            s5 += abs(step) > 5
            if last_step is not None:
                triples += 1
                if step*last_step < 0:
                    beyond = min(abs(step), abs(last_step))
                    e1 += beyond > 1
                    e3 += beyond > 3
                    e5 += beyond > 5
            last_step = step
        else:
            last_step = None
        last_hz, last_key = hz, target
    return steps, triples, s1, s3, s5, e1, e3, e5


def transitions(row, streams):
    """Resolve changed threshold crossings at the same sample on all three builds."""
    states = []
    for buf in streams:
        frames = []
        for line in buf.splitlines()[1:]:
            sample, valid, value, target, *_ = line.split(b',')
            frames.append((int(sample), float(value), target if valid == b'1' else None))
        states.append(frames)
    assert all([(n, t) for n, v, t in state] == [(n, t) for n, v, t in states[0]]
               for state in states[1:])
    for i, (sample, _, target) in enumerate(states[0]):
        if not target or not i or states[0][i-1][2] != target:
            continue
        meta = {k: row[k] for k in (*rings.KEY, 'family', 'instrument', 'note')}
        elapsed = 1000*((sample-int(row['pad']))/int(row['rate']) - .5)
        for kind in ('step', 'excursion'):
            if kind == 'excursion' and (i+1 == len(states[0]) or states[0][i+1][2] != target):
                continue
            detail = meta | dict(sample=sample, ms=round(elapsed, 5), kind=kind)
            metrics = []
            for ver, state in enumerate(states, 8):
                value = state[i][1]
                x = 1200*math.log2(value/state[i-1][1])
                metric = abs(x)
                if kind == 'excursion':
                    y = 1200*math.log2(state[i+1][1]/value)
                    metric = min(abs(x), abs(y)) if x*y < 0 else 0.
                metrics.append(metric)
                detail['dev%d_hz' % (12 if ver==10 else ver)] = value
                detail['dev%d_c' % (12 if ver==10 else ver)] = metric
            for threshold in (1, 3, 5):
                crossed = [int(m > threshold) for m in metrics]
                if len(set(crossed)) > 1:
                    yield dict(detail, threshold=threshold,
                               dev9_change=crossed[1]-crossed[0],
                               dev12_change=crossed[2]-crossed[1],
                               net=crossed[2]-crossed[0])


def measure(root, dest, core):
    totals = defaultdict(Counter)
    moved = []
    cache = root/'lab/cache'/core
    baseline = iter(read(root/'base/bank/runs.csv.gz'))
    metrics = ['step_1','step_3','step_5','excursion_1','excursion_3','excursion_5']
    entries = {}
    after = {}

    def current():
        for name, rows in batches(root/'results/runs.csv.gz'):
            blocks = gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
            for row, block in zip(rows, blocks, strict=True):
                key = ident(row)
                assert key not in entries and rings.sha(block) == row['sha']
                entries[key] = row
                after[key] = block
                yield key, block
        assert not entries and not after

    middle = {}
    def old():
        for key, block in restore(current(), dest, 12):
            base = next(baseline)
            assert key == ident(base) and rings.sha(block) == base['sha']
            middle[key] = block
            yield key, block
        assert not middle and next(baseline, None) is None

    for key, v8 in restore(old(), REF, 9):
        row, v9, v12 = entries.pop(key), middle.pop(key), after.pop(key)
        observations = {buf: count(buf) for buf in {v8, v9, v12}}
        if len(observations) > 1:
            moved.extend(transitions(row, (v8, v9, v12)))
        values = Counter(starts=1)
        for version, buf in [('dev8', v8), ('dev9', v9), ('dev12', v12)]:
            steps, triples, *exceed = observations[buf]
            assert (steps, triples) == observations[v12][:2]
            values.update({version+'_'+k: v for k, v in zip(metrics, exceed, strict=True)})
        values['steps'], values['triples'] = steps, triples
        totals['total', 'all'].update(values)
        for field in ['family','instrument','mode','rate']:
            totals[field, row[field]].update(values)

    assert totals['total', 'all']['starts'] == 69390
    if (dest/'neighbor-summary.csv').exists():
        for row in read(dest/'neighbor-summary.csv'):
            group = totals[row['axis'], row['value']]
            for metric in metrics:
                assert (group['dev12_'+metric] - group['dev9_'+metric] ==
                        int(row[metric+'_added']) - int(row[metric+'_avoided']))
    rows = [dict(axis=axis, value=value, **group)
            for (axis, value), group in sorted(totals.items())]
    write(dest/'stability.csv', rows)
    write(dest/'stability-deltas.csv', moved)
    total = totals['total','all']
    for metric in metrics:
        subset = [r for r in moved if r['kind']+'_'+str(r['threshold']) == metric]
        for before, after, change in [('dev8', 'dev9', 'dev9_change'),
                                      ('dev9', 'dev12', 'dev12_change'),
                                      ('dev8', 'dev12', 'net')]:
            assert total[after+'_'+metric] - total[before+'_'+metric] == sum(r[change] for r in subset)
    print('Stability', totals['total', 'all'], flush=True)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    measure(root, root/'compact', rings.sha((root/'native/core.a').read_bytes()))
