"""Turn a strong upper partial into a genuine new voice at the same pitch."""
import math
import os
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import numpy as np

from check import B, O, W, digest, save

CUES = (110.5, 148.1, 221.8, 330.0, 392.5, 528.7, 668.8, 880.0, 1066.2, 1285.5)
SCENES = ('dry', 'muted', 'overlap', 'in-tune', 'soft', 'legato', 'rise', 'early', 'solo')


def setup(args):
    base, order, scene, sr = args
    t = np.arange(round(1.48 * sr)) / sr - 0.4
    turn = 0.51 if scene != 'early' else 0.288
    phase = 2 * np.pi * t * base
    bend = 0 if scene == 'in-tune' else 6.9 if sr == 48000 else -7.1
    f1 = base * order * 2 ** (bend / 1200)
    if scene == 'solo':
        f1 = base * order
    tone = (np.sin(phase + 0.6) + 0.22 * np.sin(phase * 2 + 0.2)
            + 0.17 * np.sin(phase * 3) + 0.083 * np.sin(phase * 5 + 0.8))
    upper = np.sin(phase * order + 0.1)
    env = np.clip(t / 0.009, 0, 1) * np.exp(-1.5 * t)
    carrier = env * tone
    ringing = 0.72 * upper * np.clip(t / 0.013, 0, 1) * np.exp(-1.76 * t)
    if scene == 'rise':
        carrier *= np.maximum(0.07, 1 - np.maximum(t - turn, 0) * 6)
        ringing *= 1 + 0.9 * np.clip((t - turn) * 7, 0, 1)
    if scene == 'solo':
        carrier *= 0.0
    if scene == 'muted':
        env2 = 1 - np.clip((t - turn) / 0.017, 0, 1)
        carrier *= env2
        ringing *= env2
    x = carrier + ringing
    if scene not in ('solo', 'dry', 'rise'):
        u = t - turn
        q = 2 * np.pi * u * f1 + 1.2
        delay = 0.1 if scene == 'legato' else 0.009
        x += (np.clip(u / delay, 0, 1) * np.exp(-1.35 * u) * (0.27 if scene == 'soft' else 0.9)
              * (np.sin(q) + 0.23 * np.sin(q * 2) + 0.1 * np.sin(3 * q + 0.25)))
    else:
        f1 = base if scene != 'solo' else f1
    return (turn, f1, (x * 0.12).astype('<f4').tobytes())


def play(args):
    base, order, scene, sr = args
    turn, f1, pcm = setup(args)
    file = W / 'synthetic' / ('-'.join(map(str, args)) + '.f32')
    file.write_bytes(pcm)
    out = []
    for mode in ('standard', 'strong'):
        raw = sp.check_output([B / 'play', str(sr), mode, file, 'direct'])
        data = np.loadtxt(raw.splitlines(), delimiter=',', skiprows=1)
        t = data[:, 0] / sr - 0.4 - turn
        keep = (t >= 0) & (t <= 0.5)
        x = data[keep, 2]

        def mark(f):
            if f <= 0:
                return '-'
            if abs(1200 * math.log2(f / f1)) < 50:
                return '+'
            if abs(1200 * math.log2(f / base)) < 50:
                return 'l'
            if abs(1200 * math.log2(f / (order * base))) < 50:
                return 'h'
            return 'x'
        marks = ''.join(map(mark, x))
        delay = marks.find('+++')
        out.append(dict(base=base, order=order, scene=scene, rate=sr, mode=mode, hz=round(f1, 5), pcm=digest(pcm),
                trace=marks, hit=int(delay >= 0),
                first=delay, correct=marks.count('+'), blank=marks.count('-'),
                old=marks.count('l'),
                high=marks.count('h'), other=marks.count('x')))
    return out


if __name__ == '__main__':
    (W / 'synthetic').mkdir(exist_ok=True)
    settings = [(base, order, s, sr) for base in CUES
            for order in (2, 3, 4) if order * base <= 4150
            for s in SCENES for sr in (44100, 48000)]
    with ThreadPoolExecutor(int(os.getenv('TAIL_WORKERS', '2'))) as pool:
        rows = [r for rr in pool.map(play, settings) for r in rr]
    save(O / (os.environ['LABEL'] + '-overlap.csv'), rows)
    print(len(rows), sum((r['hit'] for r in rows)))
