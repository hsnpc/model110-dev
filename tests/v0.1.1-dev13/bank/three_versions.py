"""Combine independently measured recognition and stability tables for all three versions."""
from pathlib import Path
import csv
import sys


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def table(dest):
    archive = Path(__file__).resolve().parents[3] / 'validation'
    counts = 'lock empty bad_run oct_run by_150 by_250 by_500 continuous_note late_wrong_run late_octave_run late_blank_run'.split()
    motions = 'step_1 step_3 step_5 excursion_1 excursion_3 excursion_5'.split()
    combined = {}
    for tag, folder in [('dev11', archive/'v0.1.1-dev11/bank'), ('dev12', archive/'v0.1.1-dev12/bank'), ('dev13', dest)]:
        stability = {(r['axis'], r['value']): r for r in read(folder/'stability.csv')}
        summary = read(folder/'instrument-pairs.csv')
        labels = set()
        for r in summary:
            axis = r['axis']
            if axis not in ('total', 'family', 'instrument'):
                continue
            family = r['family']
            value = r['value'] if axis == 'instrument' else 'all' if axis == 'total' else family
            key = (axis, family, value)
            assert key not in labels
            labels.add(key)
            m = stability[axis, value]
            assert r['starts'] == m['starts']
            base = dict(axis=axis, family=family, value=value, clips=r['clips'], starts=r['starts'],
                        scored_frames=r['frames'], followup=r['fixed_followup'], pairs=m['steps'], triples=m['triples'])
            current = combined.setdefault(key, base.copy())
            assert all(current[k] == v for k, v in base.items())
            for metrics, item in [(counts, r), (motions, m)]:
                for metric in metrics:
                    column = tag + '_' + metric
                    current[column] = item[column]
        assert len(labels) == 80 and labels == set(combined)
    return sorted(combined.values(), key=lambda r: (['total','family','instrument'].index(r['axis']), r['family'], r['value']))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    rows = table(dest)
    with (dest / 'three-versions.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
