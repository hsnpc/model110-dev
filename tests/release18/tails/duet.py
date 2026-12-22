"""Actual incoming notes close to the second and third partials of ringing sources."""
import math
import os
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from check import B, O, R, W, cases, catalog, digest, protected, read, save
from fractions import Fraction
from functools import lru_cache
import soundfile as sf
from scipy.signal import resample_poly


def select():
    hashes = {r['id']: r['sha256'] for r in read(R / 'sources.csv')}
    seen = {hashes[r['id']] for r in cases + protected}
    valid = [r for r in catalog.values() if not r['review'] and float(r['available_ms']) >= 1110 and r['line_hz']]
    panel = []
    for family in sorted({r['family'] for r in valid}):
        group = [r for r in valid if r['family'] == family]
        for j in range(8):
            order = 2 + j % 2
            target = [120, 190, 250, 335, 455, 565, 750, 1040][j]
            f = lambda r: float(r['line_hz'])
            # Once selected, both upstream recordings are excluded from later pairs.
            options = [(r, s) for r in group if hashes[r['id']] not in seen and 95 < f(r) < 1250
                    for s in group if hashes[s['id']] not in seen
                    and hashes[r['id']] != hashes[s['id']] and (0.55 < f(s) / (order * f(r)) < 1.65)]

            def distance(pair):
                a, b = pair
                return (abs(math.log(f(a) / target)) + abs(math.log(f(b) / (order * f(a)))) * 0.35
                        + (0.15 if a['instrument'] != b['instrument'] else 0))
            a, b = min(options, key=distance)
            seen.update([hashes[a['id']], hashes[b['id']]])
            panel.append((a['id'], b['id'], order, j, 44100 if j // 2 % 2 else 48000))
    assert len(panel) == 64
    return panel


@lru_cache(maxsize=16)
def audio(ident):
    row = catalog[ident]
    f = R / row['clip']
    assert digest(f.read_bytes()) == row['clip_sha256']
    x, sr = sf.read(f)
    x = x[sr // 2:]
    return (x / np.max(abs(x)), sr, float(row['line_hz']))


def render(pair):
    a, b, order, j, rate = pair
    x, sr, f = audio(a)
    y, br, g = audio(b)
    if sr != rate:
        m = math.gcd(sr, rate)
        x = resample_poly(x, rate // m, sr // m)
    lead = round(rate * (0.28 + j / 380))
    pos = round(rate * (0.41 + j % 3 * 0.055))
    n = pos + round(rate * 0.49)
    x = x[:n]
    assert len(x) == n
    out = []
    # Each voice was normalized at recording level. The weaker voice
    # may still be quieter when the two tones overlap.
    for i, (gain, cents) in enumerate(((1.0, 0.0), (0.37, 0.0), (0.78, -9.3), (0.78, 11.2))):
        hz = order * f * 2 ** (cents / 1200)
        ratio = Fraction(rate * g / (br * hz)).limit_denominator(600)
        z = resample_poly(y, ratio.numerator, ratio.denominator)
        assert len(z) >= n - pos
        mix = np.pad(x, (lead, 0))
        mix[lead + pos:] += gain * z[:n - pos]
        raw = (mix * 0.13).astype('<f4').tobytes()
        desc = dict(a=a, b=b, family=catalog[a]['family'], rate=rate, order=order,
                gain=gain, bend=cents,
                root=round(f, 5), goal=round(hz, 5),
                on=lead + pos, sha=digest(raw))
        out.append((desc, raw))
    return out


def job(pair):
    rows = []
    for k, (r, raw) in enumerate(render(pair)):
        path = W / 'duets' / (r['a'] + str(k) + '.f32')
        path.write_bytes(raw)
        rate = r['rate']
        for mode in ('standard', 'strong'):
            x = sp.check_output([B / 'play', str(rate), mode, path, 'direct'])
            data = np.loadtxt(x.splitlines(), delimiter=',', skiprows=1)
            time = (data[:, 0] - r['on']) / rate

            def mark(v):
                if v == 0:
                    return '-'
                if abs(1200 * math.log2(v / r['goal'])) < 50:
                    return '+'
                if abs(1200 * math.log2(v / r['root'])) < 50:
                    return 'l'
                return 'x'
            marks = ''.join(map(mark, data[(time >= 0) & (time <= 0.48), 2]))
            pre = ''.join(map(mark, data[(time >= -0.25) & (time < 0), 2]))
            rows.append(dict(**r, mode=mode, pre=pre,
                    trace=marks, hit=int('+++' in marks),
                    first=marks.find('+++'), correct=marks.count('+'),
                    old=marks.count('l')))
    return rows


if __name__ == '__main__':
    (W / 'duets').mkdir(exist_ok=True)
    with ThreadPoolExecutor(int(os.getenv('TAIL_WORKERS', '2'))) as pool:
        rows = [r for data in pool.map(job, select()) for r in data]
    save(O / (os.environ['LABEL'] + '-duet.csv'), rows)
    print(len(rows), sum((r['hit'] for r in rows)))
