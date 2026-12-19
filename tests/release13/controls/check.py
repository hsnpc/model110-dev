"""Verify the private control archive and regression accounting without touching it."""
import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from probes import scenes
from score import analyse, collect, compare, aggregate, pairs, runs, write


def self_test():
    assert runs(np.array([True, True, False, True, True, True]))[1].tolist() == [3]
    assert runs(np.array([False, True, False]))[0] == 1
    assert not runs(np.array([], dtype=bool))[0]
    for sr, hop in [(48000, 1144), (44100, 1050)]:
        at = 25*hop
        ticks = np.arange(1, 50)*hop
        config = dict(sample_rate=sr, onset=at, end=at+sr//2, samples=49*hop, guide=400,
                      rival=80, previous=320, transition='True')
        f = np.zeros(len(ticks))
        f[ticks < at] = 320.
        f[(ticks >= at) & (ticks < at+3*hop)] = 400.
        f[(ticks >= at+9*hop) & (ticks < at+13*hop)] = 80.
        f[(ticks >= at+13*hop) & (ticks < at+17*hop)] = 550.
        row = analyse(config, np.array([ticks, f>0, f]).T)
        assert row['hit'] and row['confirmed'] and not row['endpoint'] and row['late_rival_lock']
        assert row['correct'] == 3 and row['rival_hops'] == row['other'] == 4 and row['blank'] == 10
        assert row['stable_ms'] == round(2*hop*1000/sr, 3)
        assert row['previous_established'] and row['late_blank_run']
        f[ticks == at+hop] = 320.
        row = analyse(config, np.array([ticks, f>0, f]).T)
        assert row['previous'] == 1 and not row['hit'] and not row['confirmed']


def check(root, out, pcm_check):
    rows, traces, manifest = collect(root)
    if pcm_check:
        with (root / 'inputs.csv').open(newline='') as f:
            specs = list(csv.DictReader(f))
        assert specs == [{k: str(v) for k, v in s.row(y).items()} for s, y in scenes()]
    assert manifest['matched_play_checks'] == 16
    assert len(rows) == 332 and sum(len(x) for x in traces.values()) == 19870
    for r in rows.values():
        assert r['hops'] == sum(r[k] for k in ('correct','rival_hops','previous','other','blank'))
        assert len(r['sequence']) == r['hops']
        assert r['correct'] == r['sequence'].count('G') and r['hit'] == int('GGG' in r['sequence'])
        assert r['endpoint'] == int(r['sequence'].endswith('GGG'))
    for name, records in [('trials.csv', list(rows.values())), ('groups.csv', list(aggregate(rows).values())),
                          ('pairs.csv', pairs(rows))]:
        write(out / name, records)
        assert (out / name).read_bytes() == (root / name).read_bytes(), name
    return rows, traces, manifest


def verify_archive(path, baseline_only, verify_pcm):
    self_test()
    with TemporaryDirectory() as work:
        out = Path(work)
        base = check(path / 'v012', out, verify_pcm)
        if not baseline_only:
            candidate = check(path / 'v013', out, verify_pcm)
            compare(base, candidate, out)
            for name in ['paired.csv', 'summary.csv']:
                assert (out / name).read_bytes() == (path / name).read_bytes(), name
    print('Control archive verified.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with Python assertions enabled')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('path', type=Path)
    cli.add_argument('--baseline-only', action='store_true')
    cli.add_argument('--verify-pcm', action='store_true')
    verify_archive(**vars(cli.parse_args()))
