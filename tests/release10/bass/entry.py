"""Additional transitions after inspecting the first v0.0.10 output recheck."""
import argparse
import csv
import itertools
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from compare import score

RATE = 48000
ONSET = 1.1
END = 2.0
LOW = {
    'full': {1:.10, 2:.18, 4:.20, 5:.08, 7:.12},
    'highpass': {2:.11, 4:.22, 7:.17, 8:.10, 10:.05, 11:.13},
    'sparse': {2:.05, 4:.30, 5:.14, 7:.23, 8:.12, 11:.15},
    'bright': {4:.40, 5:.12, 7:.19, 8:.26, 10:.10, 11:.21},
    'fourth_eighth': {4:.28, 8:.22, 11:.08},
    'seventh_eleventh': {5:.10, 7:.23, 8:.10, 11:.21},
    'fifth_tenth': {4:.10, 5:.27, 7:.11, 10:.21},
    'weak_ladder': {4:.12, 5:.13, 7:.12, 8:.13, 10:.12, 11:.13}
}


def render(f, scene):
    t = np.arange(0, END, 1 / RATE)

    def env(start):
        return np.clip((t - start) / .004, 0, 1) * np.exp(-.25 * np.maximum(t - start, 0))

    def tone(root, partials, phase):
        return sum(w * np.sin(2 * np.pi * root * t * k + k * phase)
                   for k, w in partials.items())

    old = {1:1, 2:.43, 3:.31, 4:.25}
    new = {3:1, 6:.37, 9:.27, 12:.20, **LOW[scene]}
    tail = env(.25) * tone(f * 3, old, .5) * np.exp(-27 * np.maximum(0, t - ONSET))
    return (.019 * (tail + env(ONSET) * tone(f, new, .35))).astype('<f4')


def run(exe):
    keys = list(itertools.product((36.71, 41.2, 49.0), LOW))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for i, key in enumerate(keys):
            path = Path(tmp) / f'{i}.f32'
            render(*key).tofile(path)
            paths.append(str(path))
        for mode in ('standard', 'strong'):
            outputs = subprocess.check_output([exe, str(RATE), mode, '-', 'mic'],
                       text=True, input=''.join(p + '\n' for p in paths)).rstrip().split('\n\n')
            for (freq, scene), stream in zip(keys, outputs, strict=True):
                rows.append(score((freq, RATE, mode, scene), stream, ONSET, END))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--play', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    rows = run(args.play.resolve())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('w', newline='') as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print('scene,trials,acquired,correct,wrong,missing')
    for scene in LOW:
        group = [r for r in rows if r['scene'] == scene]
        print(scene, len(group), *(sum(r[k] for r in group)
              for k in ('acquired', 'correct', 'wrong', 'missing')), sep=',')


if __name__ == '__main__':
    main()
