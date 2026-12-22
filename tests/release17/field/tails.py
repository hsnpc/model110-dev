"""Independent acoustic support samples in the longer piano and kalimba windows."""
from math import gcd
from itertools import combinations
import numpy as np

RATE = 48000
FFT = 32768


def lines(y, f):
    """Identify strong local lines, retaining single roots and coprime pairs."""
    taper = np.hanning(len(y))
    spectrum = np.abs(np.fft.rfft((y - np.mean(y)) * taper, FFT)) * (2. / taper.sum())
    amp = 20. * np.log10(np.maximum(spectrum, 1e-10))
    floor = max(-72., float(amp.max()) - 24.)
    order = []
    for k in range(1, 13):
        root = f * FFT / RATE
        center = root * k
        if (k + .48) * f > 11000:
            break
        lo = int(np.ceil(center * 2**(-50 / 1200)))
        hi = int(np.floor(center * 2**(50 / 1200)))
        pos = np.arange(lo, hi+1)
        peaks = pos[(amp[pos] > amp[pos-1]) & (amp[pos] >= amp[pos+1]) & (amp[pos] >= floor)]
        if not len(peaks):
            continue
        # Compare with the noise between adjacent candidate lines.
        offsets = np.arange(round(.36 * root), round(.48 * root) + 1)
        median = np.median(amp[np.r_[round(center) + offsets, round(center) - offsets]])
        if amp[peaks].max() >= median + 12:
            order.append(k)
    return order


def evidence(p, ref, pcm):
    rows = []
    for clip, events in [('2594', p.piano.events), ('2607', p.field.LABELS)]:
        path = pcm / (clip + '.f32')
        assert p.digest(path) == p.SOURCES[clip]['pcm_sha256']
        x = np.memmap(path, dtype='<f4', mode='r')
        offset = round((ref[clip, 'standard', 0][0][0] * RATE) - p.cap.HOP)
        for ev in events:
            if clip == '2607' and (int(ev['repeat']) or not int(ev['certain'])):
                continue
            start, end = float(ev['onset_s']), float(ev['next_s'])
            f = float(ev['guide_hz'])
            # The 50 ms guard avoids measuring into a nearby annotated attack.
            stop = min(1200, round((end - start) * 1000) - 50)
            for ms in range(500, stop+1, 50):
                tick = round(start * RATE) + 48 * ms
                index = tick - offset
                width = max(round(.160 * RATE), round(9 * RATE / f))
                assert 0 < index - width < index <= len(x)
                orders = lines(x[index-width:index].astype(float), f)
                supported = 1 in orders or any(gcd(i, j) == 1 for i, j in combinations(orders, 2))
                rows.append(dict(clip=clip, note=ev['note'], onset_s=ev['onset_s'],
                                 guide_hz=ev['guide_hz'], ms=ms, tick=tick, width=width,
                                 orders=' '.join(map(str, orders)), supported=int(supported)))
    return rows


def retention(p, pairs, support, dest):
    rows = []
    for (clip, mode, pad), (t, prev, now) in pairs.items():
        if clip == '2608':
            continue
        for z in support:
            if z['clip'] != clip:
                continue
            tick = int(z['tick'])
            j = int(abs(t - tick / RATE).argmin())
            assert abs(t[j] * RATE - tick) <= p.cap.HOP / 2 + 1e-5
            start = float(z['onset_s'])
            f = float(z['guide_hz'])
            i, end = t.searchsorted([start, start + .5])
            r = dict(clip=clip, mode=mode, pad=pad, onset_s=start, note=z['note'],
                     ms=z['ms'], supported=int(z['supported']))
            for tag, data in [('_16', prev), ('_17', now)]:
                locked = p.field.longest(p.field.near(data[i:end, 2], f)) >= 3
                hz = data[j, 2]
                r['early' + tag] = int(locked)
                r['mark' + tag] = '+' if p.field.near(hz, f) else 'x' if hz else '-'
            rows.append(r)
    assert len(rows) == 27 * len(support)
    changed = [r for r in rows if r['mark_16'] != r['mark_17'] or r['early_16'] != r['early_17']]
    if changed:
        p.save(dest / 'tails_changed.csv', changed)
    summary = []
    for clip in ['2594', '2607']:
        for mode in p.MODES:
            group = [r for r in rows if r['clip'] == clip and r['mode'] == mode]
            for level in ['all', 'supported', 'supported_common']:
                sub = [r for r in group if level == 'all' or
                       (r['supported'] and (level == 'supported' or (r['early_16'] and r['early_17'])))]
                d = dict(clip=clip, mode=mode, group=level, strikes=len({z['onset_s'] for z in sub}), samples=len(sub))
                for suffix in ['_16', '_17']:
                    for label, symbol in [('correct', '+'), ('blank', '-'), ('other', 'x')]:
                        d[label + suffix] = sum(z['mark'+suffix] == symbol for z in sub)
                d['added'] = sum(z['mark_16'] != '+' and z['mark_17'] == '+' for z in sub)
                d['lost'] = sum(z['mark_16'] == '+' and z['mark_17'] != '+' for z in sub)
                d['new_other'] = sum(z['mark_16'] != 'x' and z['mark_17'] == 'x' for z in sub)
                summary.append(d)
    p.save(dest / 'tails.csv', summary)
