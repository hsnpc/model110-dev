"""Cross-check the reported frequency of each recovered reading in the strict run panel."""
import math
import os
import numpy as np

from check import O, R, cases, catalog, digest, key, read, run, save
from functools import lru_cache
import soundfile as sf


@lru_cache(maxsize=None)
def original(ident):
    row = catalog[ident]
    source = R / row['clip']
    assert digest(source.read_bytes()) == row['clip_sha256']
    x, sr = sf.read(source)
    return (x[sr // 2:], sr)


def peak(ident, time, nominal, span):
    x, sr = original(ident)
    width = round(span * 0.001 * sr)
    start = max(0, min(len(x) - width, round(0.001 * time * sr) - width // 2))
    y = x[start:start + width]
    size = 1 << (len(y) * 8 - 1).bit_length()
    mag = abs(np.fft.rfft((y - y.mean()) * np.hanning(len(y)), size))
    mid = nominal * size / sr
    lo, hi = (math.floor(mid * 0.95), math.ceil(mid * 1.05))
    i = lo + np.argmax(mag[lo:hi + 1])
    if i in (lo, hi):
        return (0.0, -120.0)
    l, m, r = np.log(np.maximum(mag[i - 1:i + 2], 1e-15))
    hz = (i + 0.5 * (r - l) / max(1e-10, 2 * m - l - r)) * sr / size
    return (hz, 20 * math.log10(max(1e-09, mag[i] / mag.max())))


def main():
    label = os.environ['LABEL']
    rows = []
    for r, entry in zip(cases, read(O / (label + '-runs.csv')), strict=True):
        if '+' not in entry['trace']:
            continue
        _, (t, hz, sha) = run(key(r))
        assert sha == entry['sha']
        keep = (t >= max(500, float(r['start']) - 0.001)) & (t < float(r['stop']) - 0.001)
        ref = float(entry['truth_hz'])
        for at, f, m in zip(t[keep], hz[keep], entry['trace'], strict=True):
            if m != '+':
                continue
            x, a = peak(r['id'], at, ref, 100.0)
            y, b = peak(r['id'], at, ref, 160.0)
            good = int(min(a, b) > -14 and abs(1200 * math.log2(x / y)) <= 5)
            err = round(1200 * math.log2(f / y), 4) if good else ''
            rows.append(dict(index=entry['index'], id=r['id'], time_ms=round(at, 4),
                    measured_hz=round(f, 6), near100=round(x, 6),
                    near160=round(y, 6), rel100=round(a, 3), rel160=round(b, 3),
                    eligible=good, error_cents=err))
    save(O / (label + '-precision.csv'), rows)
    errors = np.array([abs(r['error_cents']) for r in rows if r['eligible']])
    print('positions, usable, within5, median, p90', len(rows), len(errors), sum(errors <= 5), np.median(errors), np.percentile(errors, 90))


if __name__ == '__main__':
    main()
