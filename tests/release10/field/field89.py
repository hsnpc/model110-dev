"""Continuous host replay and diagnostic scoring of the private v0.0.9 chromaharp clip."""
import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
TESTS = HERE.parents[1]
DATA = TESTS.parent / 'validation' / 'v010' / 'field'
sys.path.insert(0, str(TESTS / 'motion9' / 'field'))
import replay  # Reuse the same host driver and logging format as clips 86–88.

BANDS = ['sample'] + [f'h{i}_{k}' for i in range(1, 5)
                      for k in ('tracked', 'hz', 'cents', 'confidence')]


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def write(path, data):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, list(data[0]))
        w.writeheader()
        w.writerows(data)


def verify(root):
    for line in (root / 'baseline.sha256').read_text().splitlines():
        digest, path = line.split()
        if replay.sha(root / path) != digest:
            raise ValueError(f'Frozen input changed: {path}')
    return rows(root / 'manifest.csv')[0]


def capture(a, meta):
    pcm = a.pcm / '89.f32'
    replay.verify_pcm(pcm, meta)
    archive = a.build / 'core.a'
    driver = TESTS / 'real' / 'play.cpp'
    if replay.sha(driver) != json.loads((a.root/'baseline_build.json').read_text())['driver_sha256']:
        raise ValueError('Playback driver differs from v0.0.9')
    target = a.out / 'replay'
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        exe = replay.capture_bands(a.cpp, driver, archive, Path(d))
        def play(mode):
            name = target / f'89-{mode}'
            with name.with_suffix('.csv').open('w') as main, \
                    Path(str(name)+'-bands.csv').open('w') as bands:
                print(','.join(BANDS), file=bands, flush=True)
                subprocess.run([exe, '48000', mode, pcm, 'mic'], stdout=main, stderr=bands, check=True)
        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            list(pool.map(play, replay.MODES))
    write(a.out/'capture.csv', [dict(core_sha256=replay.sha(archive),
                                     pcm_sha256=meta['pcm_sha256'], driver_sha256=replay.sha(driver))])
    return target


def load(path, mode):
    key = path / ('89-' + mode)
    x = np.loadtxt(key.with_suffix('.csv'), delimiter=',', skiprows=1)
    b = np.loadtxt(str(key)+'-bands.csv', delimiter=',', skiprows=1)
    if x.shape != (8650, 6) or b.shape != (8650, 17):
        raise ValueError(f'Missing data: {key}')
    if not np.array_equal(x[:, 0], b[:, 0]) or not np.all(np.diff(x[:, 0]) > 0):
        raise ValueError(f'Misaligned data: {key}')
    if not np.isfinite(x).all() or not np.isfinite(b).all():
        raise ValueError(f'Invalid data: {key}')
    return x, b[:, 1:].reshape(-1, 4, 4)


def runs(mask):
    changes = np.diff(np.r_[0, mask.astype(int), 0])
    return np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)


def longest(mask):
    begin, end = runs(mask)
    return int((end-begin).max(initial=0))


def offsets(freq, ref):
    err = np.full(len(freq), np.nan)
    good = freq > 0
    err[good] = 1200*np.log2(freq[good]/ref[good])
    return err


def score(ts, err, start):
    ab = np.abs(err)
    near = ab <= 50
    off = ab > 50
    begin, end = runs(near)
    first = begin[end-begin >= 3]
    valid = ab[np.isfinite(ab)]
    return dict(n=len(ts), near=near.sum(), off=off.sum(), missing=np.isnan(ab).sum(),
                above200=(err > 200).sum(), below200=(err < -200).sum(),
                triple=(np.abs(err-1200*np.log2(3)) <= 50).sum(),
                third=(np.abs(err+1200*np.log2(3)) <= 50).sum(),
                first3_ms=round((ts[first[0]]-start)*1000, 2) if len(first) else '',
                max_near_run=longest(near), max_off_run=longest(off),
                max_missing_run=longest(np.isnan(ab)), max_non_near_run=longest(~near),
                median_abs_c=round(np.median(valid), 3) if len(valid) else '',
                p95_abs_c=round(np.percentile(valid, 95), 3) if len(valid) else '')


def compare(a, meta, candidate):
    anchor = rows(a.root/'anchors.csv')
    ui = np.loadtxt(a.root/'replay/89.ui.csv', delimiter=',', skiprows=1, usecols=(0,2))
    summary, shifts, screens, whole, diffs, harmonic = [], [], [], [], [], []
    for mode in replay.MODES:
        x, b = load(a.root/'replay/009', mode)
        y, c = load(candidate, mode)
        if not np.array_equal(x[:, 0], y[:, 0]):
            raise ValueError(f'Sample count mismatch for {mode}')
        t = x[:, 0]/48000 + float(meta['audio_start_s'])
        old, new = x[:, 1]*x[:, 2], y[:, 1]*y[:, 2]
        annotated = np.zeros(len(t), bool)
        for r in anchor:
            start, end = float(r['start_s']), float(r['end_s'])
            z = (t >= start) & (t < end)
            if np.any(annotated & z):
                raise ValueError('Overlapping windows')
            annotated |= z
            xx, yy = np.array([p.split(':') for p in r['offset_s_hz_pairs'].split()], float).T
            ref = np.interp(t[z]-start, xx, yy)
            e0, e1 = offsets(old[z], ref), offsets(new[z], ref)
            label = dict(window=r['window'], role=r['role'], start_s=start, end_s=end)
            for version, err, bands in [('009', e0, b[z]), ('evaluated', e1, c[z])]:
                summary.append(dict(mode=mode, **label, version=version, **score(t[z], err, start)))
                for j in range(4):
                    v = bands[:, j, :]
                    valid = (v[:, 0] == 1) & (v[:, 1] > 0)
                    hz = v[valid, 1]
                    dev = 1200*np.log2(hz/np.median(hz)) if len(hz) else []
                    jumps = np.diff(1200*np.log2(np.maximum(1, v[:, 1])))[valid[:-1] & valid[1:]]
                    harmonic.append(dict(mode=mode, window=r['window'], version=version,
                        band=j+1, tracked=valid.sum(), n=len(v),
                        median_hz=round(np.median(hz), 5) if len(hz) else '',
                        p90_p10_c=round(np.ptp(np.percentile(dev, [10,90])), 4) if len(dev) else '',
                        max_adjacent_c=round(np.max(np.abs(jumps)), 4) if len(jumps) else ''))
            ok0, ok1 = np.abs(e0)<=50, np.abs(e1)<=50
            miss0, miss1 = np.isnan(e0), np.isnan(e1)
            bad0, bad1 = np.abs(e0)>50, np.abs(e1)>50
            shifts.append(dict(mode=mode, **label, n=z.sum(),
                old_near=ok0.sum(), new_near=ok1.sum(), gain=(~ok0 & ok1).sum(),
                loss=(ok0 & ~ok1).sum(), old_off=bad0.sum(), new_off=bad1.sum(),
                old_missing=miss0.sum(), new_missing=miss1.sum(),
                off_to_missing=(bad0 & miss1).sum(), missing_to_off=(miss0 & bad1).sum(),
                changed_bands=np.any(b[z]!=c[z], axis=(1,2)).sum()))
            if mode == 'standard':
                tu, hu = ui[(ui[:, 0] >= start) & (ui[:, 0] < end)].T
                er = offsets(hu, np.interp(tu-start, xx, yy))
                screens.append(dict(**label, samples=len(tu), within50=(np.abs(er)<=50).sum(),
                    above200=(er>200).sum(), below200=(er < -200).sum(), blank=np.isnan(er).sum(),
                    shown_median_hz=round(np.median(hu[hu > 0]), 2) if np.any(hu > 0) else ''))
        changed = np.any(x != y, axis=1)
        band_changed = np.any(b != c, axis=(1,2))
        whole.append(dict(mode=mode, n=len(t), annotated=annotated.sum(),
            old_tracked=(old>0).sum(), new_tracked=(new>0).sum(), changed_native=changed.sum(),
            changed_bands=band_changed.sum(), changed_any=(changed|band_changed).sum(),
            changed_outside_anchors=((changed|band_changed)&~annotated).sum(),
            gained_tracking=((old==0)&(new>0)).sum(), lost_tracking=((old>0)&(new==0)).sum()))
        for i in np.flatnonzero(changed|band_changed):
            diffs.append(dict(mode=mode, sample=int(x[i, 0]), video_s=round(t[i], 6),
                old_hz=old[i], new_hz=new[i], old_target_hz=x[i,3], new_target_hz=y[i,3],
                native=int(changed[i]), bands=int(band_changed[i]), annotated=int(annotated[i])))

    totals = []
    for mode in replay.MODES:
        for role in [*sorted({r['role'] for r in anchor}), 'all']:
            subset = [r for r in shifts if r['mode'] == mode and (role == 'all' or r['role'] == role)]
            keys = list(subset[0])[5:]
            sums = {k:sum(int(r[k]) for r in subset) for k in keys}
            for prefix in ('old_', 'new_'):
                if sums['n'] != sum(sums[prefix+k] for k in ('near','off','missing')):
                    raise ValueError('Incomplete score partition')
            if sums['new_near']-sums['old_near'] != sums['gain']-sums['loss']:
                raise ValueError('Paired hit accounting error')
            totals.append(dict(mode=mode,role=role,**sums))
    for name, data in [('windows',summary), ('paired', shifts), ('screen',screens), ('roles',totals),
                       ('whole',whole), ('bands',harmonic)]:
        write(a.out/(name+'.csv'), data)
    diff_path = a.out/'changed.csv'
    if diffs:
        write(diff_path, diffs)
    else:
        diff_path.unlink(missing_ok=True)
    for row in totals:
        if row['role']=='all':
            print(row)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=DATA)
    p.add_argument('--pcm', type=Path, help='Private directory with 89.f32')
    p.add_argument('--videos', type=Path, help='Optionally decode a supplied original into --pcm')
    p.add_argument('--build', type=Path, help='Host core directory')
    p.add_argument('--cpp', type=Path, help='Matching native header directory')
    p.add_argument('--candidate', type=Path, help='Previously captured replay directory')
    p.add_argument('--jobs', type=int, choices=[1,2], default=1)
    p.add_argument('--out', type=Path, required=True)
    a=p.parse_args()
    meta=verify(a.root)
    if a.videos:
        if not a.pcm:
            p.error('Specify a private --pcm directory')
        replay.decode(a.videos,a.pcm,{89:meta},[89])
    if a.build and (a.candidate or not a.cpp or not a.pcm):
        p.error('Use --build with --cpp and --pcm, independently of --candidate')
    if a.out.resolve().is_relative_to((a.root/'replay').resolve()):
        p.error('Choose an output folder outside frozen replay data')
    a.out.mkdir(parents=True,exist_ok=True)
    candidate = capture(a, meta) if a.build else a.candidate or a.root/'replay/009'
    compare(a, meta, candidate)


if __name__=='__main__':
    main()
