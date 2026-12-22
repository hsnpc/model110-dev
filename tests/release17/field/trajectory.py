"""Sample the recorded chromaharp component near a real movement and measure endpoint coverage."""
import numpy as np

RATE = 48000
FFT = 16384
HALF = 990
STEP = 1200
WIDTH = 2 * HALF


def trajectories(p, folder):
    """Follow the strongest eligible line under the frozen v014 movement protocol."""
    from scipy.signal import find_peaks, resample_poly
    path = folder / '2608.f32'
    assert p.digest(path) == p.SOURCES['2608']['pcm_sha256']
    x = np.fromfile(path, dtype='<f4')
    y = np.pad(resample_poly(x, 1, 4), HALF)
    frames = np.arange(0, x.size, STEP)
    edges, shifts = np.array(p.SOURCES['2608']['clock_offsets']).T
    clock = frames + shifts[np.searchsorted(edges, frames, 'right') - 1]
    taper = np.hanning(WIDTH)

    def peaks(at):
        segment = y[at//4:at//4+WIDTH]
        amplitude = abs(np.fft.rfft(segment * taper, FFT)) * (2 / HALF)
        indices = find_peaks(amplitude[75:6700])[0] + 75
        indices = indices[np.argsort(-amplitude[indices])[:30]]
        a, b, c = 20 * np.log10(np.stack([amplitude[indices + k] for k in (-1, 0, 1)]) + 1e-12)
        delta = .5 * (a - c) / (a + c - 2*b)
        return (indices + delta) * 12000 / FFT, b - .25 * (a - c) * delta

    rows = []
    for spec in p.field.TURNS:
        f, g = float(spec['from_hz']), float(spec['to_hz'])
        pad = max(.02 * f, .2 * abs(g - f))
        first, last = [round(float(spec[k]) * RATE) for k in ('begin_s', 'end_s')]
        order = int(spec['component'])
        local, passed = [], []
        for j in np.flatnonzero((clock >= first) & (clock < last)):
            hz, db = peaks(frames[j])
            hits = np.flatnonzero((hz > (min(f,g)-pad)*order) &
                                  (hz < (max(f,g)+pad)*order) & (db > -64))
            guide = hz[hits[0]] / order if len(hits) else 0.
            side = (guide - np.sqrt(f*g)) * np.sign(g-f) > 0
            passed.append(side and min(f,g) - 1.1*abs(g-f) <= guide <= max(f,g) + 1.1*abs(g-f))
            margin = db[hits[0]] - db[hits[1]] if len(hits) > 1 else None
            reliable = bool(guide and (margin is None or margin >= 6))
            local.append(dict(turn=int(spec['turn']), tick=int(clock[j]), order=order, goal_hz=g,
                              guide_hz=round(float(guide), 5) if guide else '',
                              level=round(float(db[hits[0]]), 3) if guide else '',
                              margin_db=round(float(margin), 3) if margin is not None else '',
                              usable=int(reliable), terminal=int(last-clock[j] <= .30*RATE), dip=0))
        cross = np.flatnonzero(np.convolve(passed, np.ones(3), 'valid') == 3)[0]
        assert local[cross]['tick'] == int(spec['cross_tick'])
        for j, row in enumerate(local):
            if not row['usable']:
                continue
            before = [z['level'] for z in local[max(0, j-10):j] if z['usable']]
            after = [z['level'] for z in local[j+1:j+11] if z['usable']]
            if before and after and min(max(before), max(after)) >= row['level'] + 6:
                row['dip'] = 1
        rows.extend(local)
    return rows


def measure(p, pairs, rows, output):
    results = []
    for (clip, mode, pad), (time, a, b) in pairs.items():
        if clip != '2608':
            continue
        for spec in p.field.TURNS:
            part = [r for r in rows if r['turn'] == spec['turn']]
            gs = np.array([float(r['guide_hz'] or 0) for r in part])
            good = np.array([bool(int(r['usable'])) for r in part])
            dip = np.array([bool(int(r['dip'])) for r in part])
            end = np.array([bool(int(r['terminal'])) for r in part])
            ts = np.array([int(r['tick']) for r in part])
            indexes = np.searchsorted(time, ts/RATE)
            indexes -= (time[indexes]*RATE - ts > ts - time[indexes-1]*RATE)
            assert len(indexes) == len(np.unique(indexes))
            assert np.max(abs(time[indexes]*RATE - ts)) <= p.cap.HOP/2 + 1e-5
            goal = float(spec['to_hz'])
            goal_near = abs(1200*np.log2(np.maximum(.001, gs) / goal)) <= 5
            steady = int((good & end & goal_near).sum() >= .75 * end.sum())
            for name, mask in [('all', good), ('dip', dip), ('end', good & end), ('stable_end', good & end & bool(steady))]:
                idx = indexes[mask]
                row = dict(mode=mode, pad=pad, turn=spec['turn'], subset=name, samples=len(idx),
                           end_stable=steady, end_points=int(end.sum()))
                for suffix, data in [('_16', a), ('_17', b)]:
                    hz = data[idx, 2]
                    error = abs(1200 * np.log2(np.maximum(.001, hz) / gs[mask]))
                    row['blank' + suffix] = int((hz == 0).sum())
                    for n in (1, 5, 50):
                        row['within' + str(n) + suffix] = int((error <= n).sum())
                    row['on_goal' + suffix] = int(steady and name == 'stable_end' and
                        (abs(1200*np.log2(np.maximum(.001, hz) / goal)) <= 5).sum() >= .75 * end.sum())
                results.append(row)
    summary = []
    for mode in p.MODES:
        for subset in ('all', 'dip', 'end', 'stable_end'):
            part = [r for r in results if r['mode'] == mode and r['subset'] == subset]
            rec = dict(mode=mode, subset=subset, turns=len({r['turn'] for r in part if r['samples']}),
                       trials=sum(r['samples'] > 0 for r in part), samples=sum(r['samples'] for r in part))
            for k in ('blank', 'within1', 'within5', 'within50', 'on_goal'):
                for suffix in ['_16', '_17']:
                    rec[k+suffix] = sum(r[k+suffix] for r in part)
            summary.append(rec)
    p.save(output / 'trajectory.csv', summary)
    changed = [r for r in results if any(r[k] != r[k[:-3] + '_17'] for k in r if k.endswith('_16'))]
    if changed:
        p.save(output / 'trajectory_changed.csv', changed)
