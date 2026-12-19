"""Audit numerical attack archives, source disjointness and scorer behavior."""
import argparse
import csv
import json
from pathlib import Path
import tempfile

import numpy as np

from score import measure, report
from alignment import score as alignment_score


def exercise():
    for sr, hop in ((48000, 1144), (44100, 1050)):
        onset = 20 * hop
        cfg = dict(sr=sr, onset=onset, guide=437, prior=391, kind='bright_low', upper=2673, lower=0)
        samples = np.arange(hop, onset + round(sr * .56) + 1, hop)
        a = np.zeros((len(samples), 6))
        a[:, 0] = samples
        a[:, 1] = 1
        a[:, 2] = 391
        pos = np.flatnonzero((samples >= onset) & (samples - onset < sr * .5))
        # Two hits just before the boundary followed by a late third reading fail.
        a[pos[-2]:pos[-1] + 2, 2] = 437
        z = measure(cfg, a)
        assert z['hit'] == 0 and z['correct'] == 2 and z['previous'] == len(pos) - 2
        a[pos[-3], 2] = 437
        z = measure(cfg, a)
        assert z['hit'] == 1 and z['stable_tick'] == samples[pos[-1]] - onset and z['fast'] == 0
        a[pos[:3], 2] = 437 * 2 ** (49.9 / 1200)
        a[pos[3:6], 2] = 2673
        a[pos[6], 1] = 0
        a[pos[0] - 1, 2] = 437
        z = measure(cfg, a)
        assert z['first_ms'] == 0 and z['stable_tick'] == 2 * hop and z['fast'] == 1
        assert z['other'] == 3 and z['upper_run'] == 3 and z['blank'] == 1 and z['correct'] == 6
        assert z['pre_target'] == 1 and z['pre_stable'] == 0 and z['confirmed'] == 0 and z['reverted'] == 1
        a[pos[1], 2] = 437 * 2 ** (-50.1 / 1200)
        z = measure(cfg, a)
        assert z['fast'] == 0 and z['other'] == 4 and z['blank'] == 1


def audit(root, baseline_only):
    with tempfile.TemporaryDirectory() as tmp:
        items = {}
        for sub, n in (('', 320), ('supplement', 28)):
            panel = root / sub
            base, candidate = panel / 'baseline', panel / 'candidate'
            with (base / 'inputs.csv').open() as f:
                rows = list(csv.DictReader(f))
            assert n == len(rows)
            for r in rows:
                assert r['case'] not in items
                items[r['case']] = r
            if baseline_only:
                continue
            assert (base / 'inputs.csv').read_bytes() == (candidate / 'inputs.csv').read_bytes()
            for side in ('baseline', 'candidate'):
                info = json.loads((panel / side / 'capture.json').read_text())
                common = json.loads((root / side / 'capture.json').read_text())
                for key in ('core_sha256', 'play_sha256', 'driver_sha256'):
                    assert info[key] == common[key]
                release = root.parent / 'build.json'
                if side == 'candidate' and release.exists() and root.name == 'attacks':
                    assert info['core_sha256'] == json.loads(release.read_text())['core_sha256']
            scratch = Path(tmp) / sub
            report(base, candidate, scratch, 'both')
            for name in ('trials.csv', 'groups.csv', 'review.csv'):
                assert (scratch / name).read_bytes() == (panel / name).read_bytes()
        assert len(items) == len({r['pcm_sha256'] for r in items.values()}) == 348
        origins = []
        for split in ('development', 'holdout'):
            subset = [r for r in items.values() if r['split'] == split]
            origins.append({v for r in subset for k, v in r.items() if k.startswith('sha') and v})
            assert len(subset) == 174
            assert {r['a4'] for r in subset} == {'390', '435', '440', '465', '490'}
            assert {r['sr'] for r in subset} == {'44100', '48000'}
            for r in subset:
                if r['kind'] == 'filtered_bass':
                    b = items[r['paired_with']]
                    assert b['kind'] == 'real_bass'
                    for key in ('seed', 'split', 'onset', 'sr', 'a4', 'guide', 'prior', 'source0', 'source1'):
                        assert r[key] == b[key]
                    assert float(r['change_1f_db']) < -34 and abs(float(r['change_2f_db'])) < 1
                if r['kind'] == 'long_lead':
                    assert float(r['tail_rms_db']) > -65
        assert not origins[0].intersection(origins[1])
        print('Disjoint input origins', [len(x) for x in origins])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--baseline-only', action='store_true')
    args = parser.parse_args()
    exercise()
    audit(args.root, args.baseline_only)
    if not args.baseline_only:
        assert (args.root / "alignment/trials.csv").read_bytes() == alignment_score(args.root)
        extra = args.root / "orders.csv"
        if extra.exists():
            with extra.open() as f:
                rows = list(csv.DictReader(f))
            assert len(rows) == len({(r["case"], r["mode"]) for r in rows}) == 36
            for r in rows:
                for tag in ("old_", "new_"):
                    assert len(r[tag + "sha256"]) == 64
                    assert int(r[tag + "hops"]) == sum(int(r[tag + k]) for k in ("correct", "previous", "other", "blank"))
