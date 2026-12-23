"""Relate measured dev8 fit margins to paired changes and neighboring inputs."""
import csv
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

from boundary import save


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def assess(report, scratch):
    rows = read(report / 'pairs.csv')
    probes = read(report / 'offsets-dev8.csv')
    trials = {r['id']: r for r in rows if r['guide'] in ('dry', 'component')}
    assert len(trials) == 1044
    groups = defaultdict(list)
    margin = []
    for r in probes:
        d2, d3 = abs(float(r['d2'])), abs(float(r['d3']))
        far = max(d2, d3)
        near = min(d2, d3)
        variance = float(r['norm2'])
        strength = min(float(r[k]) for k in ('second_level', 'third_level')) / float(r['gate'])
        low_spread = max(float(r[k]) for k in ('fresh_spread', 'root_spread'))
        high_spread = max(float(r[k]) for k in ('second_spread', 'third_spread'))
        # Evaluate the new condition on the dev8 trajectory. This is a
        # counterfactual check. The later dev9 state can follow a different path.
        extra = (r['dev8_checks_plateau'] == '0' and not float(r['recent']) and
                 near < 1 and variance < 2 and low_spread < .6 and high_spread < 1 and strength > 3)
        bracket = ('below_0.99' if far < .99 else '0.99_to_1.01' if far <= 1.01
                   else 'above_1.01_below_sqrt2' if far < np.sqrt(2) else 'sqrt2_and_above')
        p = trials[r['id']]
        row = dict(id=r['id'], ms=r['ms'], bracket=bracket, near=near, far=far,
                   ratio=strength, norm2=variance, candidate_extra=int(extra), changed=int(p['changed']),
                   more_loss=int(p['more_loss']), less_loss=int(p['less_loss']))
        margin.append(row)
        groups[bracket].append(row)
    save(report / 'margins.csv', margin)
    save(report / 'coverage.csv', [
        dict(bracket=k, visits=len(z), trials=len({q['id'] for q in z}),
             extra=sum(q['candidate_extra'] for q in z), changed=sum(q['changed'] for q in z),
             worse=sum(q['more_loss'] for q in z), better=sum(q['less_loss'] for q in z))
        for k, z in sorted(groups.items())])

    # A small input change near one cent can move the first crossing by
    # an entire callback. Compare adjacent shifts on the same dry guide.
    zero = {}
    cohorts = defaultdict(dict)
    for r in trials.values():
        if r['scene'] != 'recorded':
            continue
        key = r['source'], r['align'], r['mode']
        if r['order'] == '0':
            zero[key] = r
        else:
            cohorts[key + (r['order'],)][float(r['shift'])] = r
    edges = []
    captures = {i: np.load(scratch / ('dev' + i + '.npz')) for i in ('8', '9')}
    for key, g in cohorts.items():
        g[0.] = zero[key[:3]]
        assert len(g) == 17
        shifts = sorted(g)
        for x, y in zip(shifts, shifts[1:]):
            a, b = g[x], g[y]
            entry = dict(source=key[0], align=key[1], mode=key[2], order=key[3], left=x, right=y,
                         width=y-x, id_left=a['id'], id_right=b['id'])
            for i in ('8', '9'):
                f = 'down_ms_dev' + i
                assert a[f] and b[f]
                ka, kb = 'arr_' + a['id'], 'arr_' + b['id']
                clock, left = captures[i][ka][:2]
                u, right = captures[i][kb][:2]
                np.testing.assert_array_equal(clock, u)
                mask = (clock >= .25) & (clock < 1.10)
                assert np.all(np.isfinite(left[mask]) & np.isfinite(right[mask]))
                entry['peak' + i] = np.max(abs(left[mask] - right[mask]))
                entry['crossing_gap_ms' + i] = abs(float(b[f]) - float(a[f]))
            edges.append(entry)
    for c in captures.values():
        c.close()
    assert len(edges) == 576
    save(report / 'neighbors.csv', edges)


if __name__ == '__main__':
    assess(*map(Path, sys.argv[1:]))
