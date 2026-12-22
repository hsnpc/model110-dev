"""Check source separation and verify archived metrics from the sparse candidate deltas."""
import argparse
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from capture import DEV, HERE, ROSTER_SHA, read, save, schedule, sha
from score import evaluate, load, summary
from center import evaluate as centers, paired, summarize
from troughs import evaluate as troughs, summarize as trough_summary


def verify_roster(audio):
    root = DEV/'validation'
    files = ['v0.1.0/motion/rec/manifest', 'v0.1.0/motion/long/panel',
             'v0.1.1-dev1/travel/plan', 'v0.1.1-dev2/reversals/plan',
             'v0.1.1-dev2/reversals/confirm/plan', 'v0.1.1-dev2/bank/local-clips']
    dig = {r['id']: r['sha256'] for r in read(audio/'sources.csv')}
    prior = {dig[z['id']] for file in files for z in read(root/(file+'.csv')) if z['id'] in dig}
    assert len(prior) == 504
    frozen = read(HERE/'roster.csv')
    current = {r['upstream_sha256'] for r in frozen}
    assert len(current) == 43 and not (prior & current)
    assert sha((HERE/'roster.csv').read_bytes()) == ROSTER_SHA
    plan, catalog = schedule(audio)
    assert len({r['upstream'] for r in plan}) == 103
    for r in plan:
        assert sha((audio/catalog[r['id']]['clip']).read_bytes()) == r['clip_sha']
    for panel in ('frozen', 'reed'):
        rows = [r for r in plan if r['panel'] == panel]
        assert len({r['align'] for r in rows}) == 9
        assert len({r['rate'] for r in rows}) == 2
        assert len({r['ref'] for r in rows}) == 8
        assert len({r['off'] for r in rows}) == 8
        assert len({r['amp'] for r in rows}) == 20
    print('Verified 504 prior upstream hashes, 43 frozen sources and 61 within-source clips.')
    return plan


def verify_table(file, rows):
    with TemporaryDirectory() as folder:
        candidate = Path(folder)/'reconstructed.csv'
        save(candidate, rows)
        source = gzip.decompress(file.read_bytes()) if file.suffix == '.gz' else file.read_bytes()
        assert candidate.read_bytes() == source, file.name


def verify_outputs(old, out):
    plan = read(old/'plan.csv')
    obs = load(old)
    assert len(obs) == 2646
    current = {k: v.copy() for k, v in obs.items()}
    seen = set()
    for r in read(out/'changed-frames.csv'):
        k = '_'.join(r[f] for f in ('key', 'mode', 'path'))
        idx = int(r['idx'])
        assert (k, idx) not in seen
        seen.add((k, idx))
        assert obs[k][0, idx]*1000 == float(r['at_ms'])
        for i, before, after in [(1, 'dev2', 'dev3'), (2, 'target2', 'target3'), (7, 'rms2', 'rms3')]:
            np.testing.assert_equal(obs[k][i, idx], float(r[before] or 'nan'))
            current[k][i, idx] = float(r[after] or 'nan')
    first, second = read(old/'streams.csv'), read(out/'dev3-streams.csv')
    assert len(first) == len(second) == 2646
    raw_changed = set()
    for a, b in zip(first, second, strict=True):
        if a.pop('raw_sha') != b.pop('raw_sha'):
            raw_changed.add('_'.join(a[f] for f in ('key', 'mode', 'path')))
        assert a == b
    assert {k for k, _ in seen} <= raw_changed
    rows = evaluate(plan, current, obs)
    verify_table(out/'dev3.csv.gz', rows)
    verify_table(out/'dev3-summary.csv', summary(rows))
    controls = paired(centers(plan, obs, obs), centers(plan, current, obs))
    verify_table(out/'center.csv.gz', controls)
    verify_table(out/'center-summary.csv', summarize(controls))
    minima = troughs(plan, obs, current)
    verify_table(out/"troughs.csv.gz", minima)
    verify_table(out/"troughs-summary.csv", trough_summary(minima))
    print('Verified sparse reconstruction and paired inputs.', len(seen), 'changed callback rows.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audio', type=Path)
    p.add_argument('--dev2', type=Path)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    if args.audio:
        plan = verify_roster(args.audio)
        if args.dev2:
            verify_table(args.dev2/'plan.csv', plan)
    if args.out:
        assert args.dev2
        verify_outputs(args.dev2, args.out)
    assert args.audio or args.out
