"""Score v012 and optionally v013 with the same generator identities and clocks."""
import argparse
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from capture import sha, write
from probes import scenes, verify


def runs(x):
    edges = np.flatnonzero(np.diff(np.r_[False, x, False]))
    lengths = edges[1::2] - edges[::2]
    return int(lengths.max(initial=0)), edges[::2][lengths >= 3]


def count(x):
    return int(np.count_nonzero(x))


def streams(root):
    manifest = json.loads((root / 'capture.json').read_text())
    inputs, frames = root / 'inputs.csv', root / 'frames.csv.gz'
    assert manifest['inputs_sha256'] == sha(inputs.read_bytes())
    assert manifest['frames_sha256'] == sha(frames.read_bytes())
    with inputs.open(newline='') as f:
        cases = list(csv.DictReader(f))
    verify(cases)
    table = defaultdict(list)
    with gzip.open(frames, 'rt', newline='') as f:
        for row in csv.DictReader(f):
            key = row['case'], row['profile'], row['mode']
            table[key].append([float(row[k]) for k in ('sample', 'tracked', 'hz', 'target_hz', 'clarity', 'rms')])
    expected = {(r['case'], profile, mode) for r in cases
                for profile in (('mic', 'pickup') if r['pickup'] == 'True' else ('mic',))
                for mode in ('standard', 'strong')}
    assert set(table) == expected and len(table) == manifest['trials'] == 332
    return {r['case']: r for r in cases}, {k: np.asarray(v) for k, v in table.items()}, manifest


def analyse(r, a):
    sr, start, stop = map(int, (r['sample_rate'], r['onset'], r['end']))
    hop = {44100: 1050, 48000: 1144}[sr]
    ticks, voiced, hz = a[:, :3].T
    assert np.array_equal(ticks, np.arange(1, int(r['samples']) // hop + 1) * hop)
    assert stop - start == sr // 2 and np.isfinite(a).all()
    assert np.array_equal(voiced, (hz > 0)) and np.all(hz >= 0)

    def near(name):
        f = float(r[name])
        if f <= 0:
            return np.zeros_like(hz, dtype=bool)
        return np.abs(1200 * np.log2(np.maximum(hz, .001) / f)) <= 50

    window = (ticks >= start) & (ticks < stop)
    late = window & (ticks >= start + sr // 5)
    prior = (ticks >= start - sr // 5) & (ticks < start)
    guide, rival, old = near('guide'), near('rival'), near('previous')
    blank = hz == 0
    # Rival has priority over residual previous-note errors on upper plucks.
    previous = old & ~guide & ~rival
    other = ~guide & ~rival & ~previous & ~blank
    assert not np.any(guide & rival)
    classes = [guide, rival, previous, other, blank]
    assert np.all(np.sum(classes, axis=0) == 1)
    pre = int(runs(guide[prior])[0] >= 3)
    prior_ok = int(runs(old[prior])[0] >= 3)
    hitrun, acquired = runs(guide[window])
    first = int(ticks[window][acquired[0]+2]) if len(acquired) else 0
    rise_ms = round(1000 * (first - start) / sr, 3) if first else ''
    endpoint = int(guide[window][-3:].all())
    late_rival = runs(rival[late])[0]
    any_wrong = runs((~guide & ~blank)[late])[0]
    hit = int(hitrun >= 3)
    return dict(hit=hit, confirmed=hit * (1-pre) if r['transition'] == 'True' else hit,
                stable_ms=rise_ms, previous_established=prior_ok, guide_preexisting=pre,
                endpoint=endpoint, late_rival_lock=int(late_rival >= 3),
                late_wrong_run=int(any_wrong >= 3), late_blank_run=int(runs(blank[late])[0] >= 3),
                hops=count(window), correct=count(guide[window]), rival_hops=count(rival[window]),
                previous=count(previous[window]), other=count(other[window]), blank=count(blank[window]),
                late_correct=count(guide[late]), late_rival=count(rival[late]), late_blank=count(blank[late]),
                late_hops=count(late), late_rival_max=late_rival,
                sequence=''.join('GRPO-'[v] for v in np.argmax(np.array(classes)[:,window], axis=0)))


def collect(root):
    cases, traces, meta = streams(root)
    rows = {}
    for key, frame in traces.items():
        case, profile, mode = key
        r = cases[case]
        rows[key] = dict(case=case, split=r['split'], group=r['group'], pair=r['pair'],
                         profile=profile, mode=mode, **analyse(r, frame))
    return rows, traces, meta


def aggregate(rows):
    grouped = defaultdict(list)
    for row in rows.values():
        for split in (row['split'], 'all'):
            for group in (row['group'], 'all'):
                grouped[row['profile'], row['mode'], split, group].append(row)
    result = {}
    for key, block in sorted(grouped.items()):
        profile, mode, split, group = key
        summed = {m: sum(r[m] for r in block) for m in block[0] if type(block[0][m]) is int and m != 'late_rival_max'}
        result[key] = dict(profile=profile, mode=mode, split=split, group=group,
                           trials=len(block), **summed, late_rival_max=max(r['late_rival_max'] for r in block))
    return result


def pairs(rows):
    groups = defaultdict(list)
    for r in rows.values():
        if r['group'] not in ('weak_root', 'damped_pluck'):
            groups[r['pair'],r['profile'],r['mode']].append(r)
    result = []
    for (pair, profile, mode), members in sorted(groups.items()):
        assert len(members) == 2 and members[0]['split'] == members[1]['split']
        a, b = sorted(members, key=lambda r: r['group'])
        assert a['group'].startswith(('missing_', 'fourth_')) and b['group'].startswith(('upper_', 'separate_'))
        result.append(dict(pair=pair, profile=profile, mode=mode, split=a['split'],
                           root_scene=a['group'], upper_scene=b['group'],
                           root_hit=a['hit'], upper_hit=b['hit'], both_hit=a['hit']*b['hit'],
                           root_end=a['endpoint'], upper_end=b['endpoint'], both_end=a['endpoint']*b['endpoint']))
    assert len(result) == 116
    return result


def inspect(path):
    rows, traces, metadata = collect(path)
    grouped = aggregate(rows)
    writes = (('trials.csv', list(rows.values())), ('groups.csv',list(grouped.values())), ('pairs.csv',pairs(rows)))
    for file, items in writes:
        write(path / file, items)
    for k, r in grouped.items():
        if k[2] == 'all' and (k[0] == 'mic' or k[-1] == 'all'):
            print(*k,'hit/end/late rival/late blank',*[r[j] for j in ('hit','endpoint','late_rival_lock','late_blank_run')], 'of',r['trials'])
    return rows, traces, metadata


def compare(before, after, root):
    old, a, old_id = before
    new, b, new_id = after
    for k in ('inputs_sha256','driver_sha256'):
        assert old_id[k] == new_id[k]
    assert old.keys() == new.keys()
    paired = []
    for key in sorted(old):
        x, y = old[key], new[key]
        changed = int(np.any(a[key] != b[key],axis=1).sum())
        assert np.array_equal(a[key][:,0], b[key][:,0])
        c = {k: x[k] for k in ('case','profile','mode','split','group')}
        c.update(changed_frames=changed, changed_classes=int(x['sequence'] != y['sequence']),
                 gain=int(x['hit'] < y['hit']), loss=int(x['hit'] > y['hit']),
                 gained_end=int(x['endpoint'] < y['endpoint']), lost_end=int(x['endpoint'] > y['endpoint']),
                 new_rival=int(x['late_rival_lock'] < y['late_rival_lock']),
                 new_wrong=int(x['late_wrong_run'] < y['late_wrong_run']),
                 new_blank=int(x['late_blank_run'] < y['late_blank_run']))
        c.update({f'delta_{j}':y[j]-x[j] for j in ('correct','rival_hops','previous','other','blank','late_correct','late_rival')})
        c.update(old_ms=x['stable_ms'], new_ms=y['stable_ms'],
                 delta_ms=round(y['stable_ms'] - x['stable_ms'],3) if x['hit'] and y['hit'] else '')
        paired.append(c)
    write(root/'paired.csv', paired)
    totals = []
    for profile in ('mic', 'pickup'):
        for mode in ('standard','strong'):
            group = [p for p in paired if p['mode']==mode and p['profile']==profile]
            totals.append(dict(profile=profile, mode=mode, trials=len(group),
                               changed_trials=sum(bool(p['changed_frames']) for p in group),
                               **{j:sum(p[j] for p in group) for j in group[0] if type(group[0][j]) is int}))
    write(root/'summary.csv', totals)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--baseline-only', action='store_true')
    cli.add_argument('--verify-pcm',action='store_true')
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    if args.verify_pcm:
        with (args.root/'v012'/'inputs.csv').open(newline='') as f:
            specs = list(csv.DictReader(f))
        assert specs == [{k:str(v) for k,v in s.row(y).items()} for s,y in scenes()]
    baseline = inspect(args.root/'v012')
    if not args.baseline_only:
        candidate = inspect(args.root/'v013')
        compare(baseline, candidate, args.root)
