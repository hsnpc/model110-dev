"""Score small frequency steps and isolated excursions on full natural MONO captures."""
import gzip
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from reference import batches, ident, read, rings, write
from stability import restore


COLUMNS = 'pairs triples step_005 step_01 step_025 step_1 excursion_005 excursion_01 excursion_025 excursion_1'.split()


def count(raw):
    valid_target = previous_step = None
    pairs = triples = s005 = s01 = s025 = s1 = e005 = e01 = e025 = e1 = 0
    for line in raw.splitlines()[1:]:
        sample, valid, value, target, *_ = line.split(b',')
        if valid != b'1':
            valid_target = previous_step = None
            continue
        hz = float(value)
        if valid_target == target:
            step = 1200 * math.log2(hz / last_hz)
            size = abs(step)
            pairs += 1
            s005 += size > .05
            s01 += size > .1
            s025 += size > .25
            s1 += size > 1
            if previous_step is not None:
                triples += 1
                if step * previous_step < 0:
                    motion = min(size, abs(previous_step))
                    e005 += motion > .05
                    e01 += motion > .1
                    e025 += motion > .25
                    e1 += motion > 1
            previous_step = step
        else:
            previous_step = None
        valid_target, last_hz = target, hz
    return dict(zip(COLUMNS, (pairs, triples, s005, s01, s025, s1, e005, e01, e025, e1), strict=True))


def measure(root, destination, recover=False):
    build = json.loads((root/'native/build.json').read_text())
    core = build['core_sha256']
    assert rings.sha((root/'native/core.a').read_bytes()) == core
    cache = root/'lab/cache'/core
    def capture():
        for name, rows in batches(root/'results/runs.csv.gz'):
            blocks = gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
            for row, raw in zip(rows, blocks, strict=True):
                assert rings.sha(raw) == row['sha']
                yield ident(row), raw

    groups = defaultdict(Counter)
    folder = root/'base/bank' if recover else root/'results'
    blocks = restore(capture(), root/'compact', 12) if recover else capture()
    for r, (key, raw) in zip(read(folder/'runs.csv.gz'), blocks, strict=True):
        assert key == ident(r) and rings.sha(raw) == r['sha']
        metrics = count(raw)
        metrics.update(starts=1)
        for key in [('total','All','all'), ('family',r['family'],r['family']),
                    ('instrument',r['family'],r['instrument'])]:
            groups[key].update(metrics)
    assert len(groups) == 80 and groups['total','All','all']['starts'] == 69390
    rows = []
    for key in sorted(groups, key=lambda x: (['total','family','instrument'].index(x[0]), x)):
        axis, family, value = key
        rows.append(dict(axis=axis, family=family, value=value, **groups[key]))
    write(destination, rows)
    print('Microsteps', core, rows[0], flush=True)


def combine(root):
    dest = root/'compact'
    measure(root, root/'microsteps-dev12.csv')
    historical = root/'microsteps-dev11.csv'
    earlier = root/'microsteps-dev10.csv'
    if historical.exists() or earlier.exists():
        assert historical.read_bytes() == earlier.read_bytes()
    else:
        # The dev9, dev10 and dev11 primary streams have identical hashes.
        measure(root, historical, recover=True)
        earlier.write_bytes(historical.read_bytes())
    rows = []
    for new, old, first in zip(read(root/'microsteps-dev12.csv'), read(historical), read(earlier), strict=True):
        assert all(new[k] == old[k] for k in ('axis', 'family', 'value', 'starts', 'pairs', 'triples'))
        row = {k:v for k,v in old.items() if k not in COLUMNS[2:]}
        for label, observation in [('dev10',first),('dev11',old),('dev12',new)]:
            row.update({label+'_'+k:observation[k] for k in COLUMNS[2:]})
        rows.append(row)
    write(dest/'microsteps.csv', rows)


if __name__ == '__main__':
    if len(sys.argv) == 3:
        measure(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        combine(Path(sys.argv[1]))
