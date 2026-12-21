"""Check changed 2594 treble handoffs against a causal spectrum of the original recording."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import performances as f

RATE = 48000
WIDTH = round(.060 * RATE)
WINDOW = np.hanning(WIDTH)


def band_error(hz, line):
    return round(1200 * np.log2(hz / line), 4) if hz else ''


def locate(a, b):
    old, new = a[:, 2], b[:, 2]
    changed = (np.maximum(old, new) >= 1800) & ~f.field.near(old, np.maximum(new, .001))
    # Include a change to or from silence as well as a change of treble pitch.
    return np.flatnonzero(changed)


def transitions(sources, pcm, measured=None):
    rows = []
    for (clip, mode, pad), (time, a, b) in sources.items():
        if clip != '2594':
            continue
        for i in locate(a, b):
            end = int(a[i,0]) - pad
            assert WIDTH <= end
            if pcm is None:
                line = int(measured[len(rows)]['peak_hz'])
            else:
                magnitude = np.abs(np.fft.rfft(pcm[end-WIDTH:end] * WINDOW, RATE))
                line = 1800 + int(np.argmax(magnitude[1800:4551]))
            assert 1800 <= line <= 4550
            row = dict(mode=mode, pad=pad, sample=int(a[i,0]), end_s=float(time[i]), peak_hz=line)
            for tag, x in [('_15',a),('_16',b)]:
                hz, partial, target = x[i,2], x[i,6], x[i,3]
                row['hz'+tag] = hz
                row['cents'+tag] = band_error(hz, line)
                row['near'+tag] = int(f.field.near(hz,line))
                row['gap10'+tag] = int(hz > 0 and partial > 0 and target > 0 and
                                        abs(1200*np.log2(hz/partial)) > 10)
            rows.append(row)
    return rows


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--out', type=Path, required=True)
    args.add_argument('--pcm', type=Path, help='Folder with 2594.f32 for a fresh spectrum')
    args.add_argument('--verify', action='store_true')
    a = args.parse_args()
    assert __debug__
    src = f.restore(a.out, f.references())
    result = a.out / 'review_lines.csv'
    old = f.read(result) if a.verify else None
    pcm = None
    if a.pcm:
        path = a.pcm / '2594.f32'
        assert f.digest(path) == f.SOURCES['2594']['pcm_sha256']
        pcm = np.fromfile(path, '<f4')
    else:
        assert a.verify
    rows = transitions(src, pcm, old)
    if a.verify:
        assert len(rows) == len(old)
        with TemporaryDirectory() as tmp:
            temp = Path(tmp) / result.name
            f.save(temp, rows)
            assert temp.read_bytes() == result.read_bytes()
    else:
        f.save(result, rows)
    print('Local peak comparison',len(rows),'hops, compatible readings',
          sum(r['near_15'] for r in rows),'and',sum(r['near_16'] for r in rows))


if __name__ == '__main__':
    main()
