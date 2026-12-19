"""Post-freeze diagnostic for sparse neighboring lines above a common divisor."""
import argparse
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from run import write_csv
from score import measure
from stimuli import finish, start


def cases():
    for i, (fundamental, order) in enumerate(((21.54, 12), (29.23, 14), (33.61, 11),
                                              (41.15, 16), (54.62, 13), (66.73, 10))):
        sr = (44100, 48000)[i % 2]
        for kind in ('false_bass', 'true_bass', 'missing_1f'):
            r, rng, n = start(0, 280 + i, kind, 'diagnostic', (481, 723, 940)[i % 3], 0, 440, sr)
            r['case'] = f'{kind}_{i}'
            r['order'] = order
            second = r['onset']
            if kind != 'false_bass':
                # The two upper sounds continue as a lower note arrives 217 ms later.
                r['onset'] += round(.217 * sr)
                n = np.arange(r['onset'] + round(.56 * sr))
            t = (n - r['first']) / sr
            u = (n - second) / sr
            phase = rng.uniform(0., 2 * np.pi, 16)
            a, b = order * fundamental, (order + 1) * fundamental
            if i % 2:
                a, b = b, a
            y = rng.normal(0, .000008, len(n))

            def tone(hz, k):
                return np.sin(2 * np.pi * hz * t + phase[k])

            def env(s):
                x = np.maximum(0., s)
                return (1 - np.exp(-x * 320)) * np.exp(-x / 1.5)

            y += .056 * env(t) * (tone(a, 0) + .024 * tone(a * 2, 1))
            y += .066 * env(u) * (tone(b, 2) + .017 * tone(b * 2, 3))
            goal = b
            if kind != 'false_bass':
                goal = fundamental
                for h, amp in enumerate((1., .79, .64, .48, .42, .31, .24, .16, .11), 1):
                    if h == 1 and kind == 'missing_1f':
                        continue
                    y += .072 * amp * env((n - r['onset']) / sr) * tone(h * fundamental, 4 + h)
                a = b
            yield finish(r, y, a, goal, lower=fundamental)


def main(old, new, out):
    summary = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'order.f32'
        for r, audio in cases():
            audio.tofile(path)
            for mode in ('standard', 'strong'):
                row = dict(**r, mode=mode)
                for tag, exe in (('old', old), ('new', new)):
                    block = subprocess.check_output([exe, str(r['sr']), mode, path, 'mic'])
                    row[tag + '_sha256'] = hashlib.sha256(block).hexdigest()
                    m = measure(r, np.loadtxt(io.BytesIO(block), delimiter=',', skiprows=1))
                    row.update({tag + '_' + k: v for k, v in m.items()})
                summary.append(row)
    write_csv(out, summary)
    for mode in ('standard', 'strong'):
        for kind in ('false_bass', 'true_bass', 'missing_1f'):
            rows = [r for r in summary if r['kind'] == kind and r['mode'] == mode]
            print(mode, kind, {k: [sum(r[tag + '_' + k] for r in rows) for tag in ('old', 'new')]
                               for k in ('hit', 'fast', 'correct', 'divisor', 'sub190', 'blank')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old', type=Path)
    parser.add_argument('new', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    main(args.old, args.new, args.out)
