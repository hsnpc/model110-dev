"""Independent bass-selection controls for the v0.0.10 MONO experiment."""
import argparse
import csv
import hashlib
import io
import itertools
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np

ROOTS = (29.14, 36.71, 41.20, 49.00)
RATES = (44100, 48000)
MODES = ('standard', 'strong')
SCENES = ('low', 'low_sparse', 'change', 'change_weak', 'upper', 'upper_resonances')
START = 1.1
END = 2.0


def render(freq, rate, scene):
    t = np.arange(int(END * rate)) / rate
    def envelope(when):
        return np.clip((t - when) / 0.005, 0, 1) * np.exp(-0.4 * np.maximum(0, t - when))
    def stack(harmonics, phase):
        return sum(weight * np.sin(phase * k + k * 0.8) for k, weight in harmonics.items())
    base = 2 * np.pi * freq * t
    low = {1:.10, 2:.33, 3:1., 4:.22, 5:.12, 6:.10, 7:.08}
    sparse = {2:.18, 3:1., 6:.25}
    upper = {1:1., 2:.44, 3:.31, 4:.38, 5:.14, 6:.12}
    if scene.startswith('low'):
        a = envelope(.3) * stack(sparse if scene=='low_sparse' else low, base)
    else:
        first = envelope(.3) * stack(upper, 3 * base)
        if scene.startswith('change'):
            # Deliberate third-dominant fundamental entering over the tail.
            new = low if scene=='change' else {2:.15, 3:1., 4:.10, 5:.08, 6:.30}
            a = first * np.exp(-25 * np.maximum(0, t - START)) + envelope(START) * stack(new, base + .47)
        else:
            # Upper note continues. In the resonance control the interfering
            # components are off-grid and have independent envelopes.
            a = first
            if scene == 'upper_resonances':
                a += .09 * np.sin(base * 2.04) * envelope(START)
                a += .05 * np.sin(base * 4.93) * envelope(START + .047)
                a += .06 * np.sin(base * 7.11) * envelope(START + .023)
    return (a * .018).astype('<f4')


def score(key, text, start, end):
    freq, rate, mode, scene = key
    frames = list(csv.DictReader(io.StringIO(text)))
    def code(r):
        hz = float(r['hz'])
        if r['tracked'] == '0' or hz <= 0:
            return '-'
        for div, letter in ((1, 'L'), (3, 'H')):
            if abs(1200 * math.log2(hz / (freq * div))) < 50:
                return letter
        return 'X'
    def codes(a,b):
        return ''.join(code(r) for r in frames if a <= int(r['sample'])/rate < b)
    prior = codes(start-.35,start)
    post = codes(start,end)
    target = 'H' if scene.startswith(('upper','field')) else 'L'
    return dict(low_hz=freq, rate=rate, mode=mode, scene=scene, target=target,
                pre=prior, after=post, acquired=int(target*3 in post), correct=post.count(target),
                wrong=len(post)-post.count(target)-post.count('-'), missing=post.count('-'),
                digest=hashlib.sha256(text.encode()).hexdigest())


def run(exe, field):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for rate,mode in itertools.product(RATES, MODES):
            cases = list(itertools.product(ROOTS,[rate],[mode],SCENES))
            paths = []
            for i,(f,sr,m,scene) in enumerate(cases):
                path = Path(tmp)/f'{i}.f32'
                render(f,sr,scene).tofile(path)
                paths.append(str(path))
            result = subprocess.check_output([exe,str(rate),mode,'-','mic'],
                        input=''.join(p+'\n' for p in paths),text=True)
            streams = result.rstrip().split('\n\n')
            for key, stream in zip(cases,streams,strict=True):
                rows.append(score(key,stream,START,END))
    if field:
        for mode in MODES:
            text=(field/f'89-{mode}.csv').read_text()
            rows.append(score((124.2/3,48000,mode,'field89'),text,98.48-1522/48000,99.28-1522/48000))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--play',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--field',type=Path,help='Directory of full 89-standard.csv and 89-strong.csv native replays.')
    args = p.parse_args()
    rows = run(args.play.resolve(), args.field)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print('scene,trials,acquired,correct,wrong,missing')
    for scene in (*SCENES,'field89'):
        group=[r for r in rows if r['scene']==scene]
        if group:
            print(scene,len(group),*(sum(r[k] for r in group) for k in ('acquired','correct','wrong','missing')),sep=',')

if __name__ == '__main__':
    main()
