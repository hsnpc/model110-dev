#!/usr/bin/env python3
"""Check isolated partial swells and upward intervals on the host MONO driver."""
import argparse
import csv
import io
import itertools
import math
from pathlib import Path
import subprocess
import tempfile
import numpy as np


def probe(f, order, rate, scenario):
    t = np.arange(round(1.6 * rate)) / rate - 0.5
    angle = t * 2 * np.pi * f
    begin = np.clip(t / 0.003, 0, 1)
    rise = np.clip((t - 0.6) / 0.004, 0, 1)
    root, bright = np.sin(angle), np.sin(angle * order)
    third = np.sin(angle * 3)
    if scenario == 'harmonic_surge':
        tone = root + (0.26 + 4 * rise) * bright + 0.07 * third
    elif scenario == 'restrike':
        tone = (1 + 2 * rise) * root + (0.26 + 8 * rise) * bright + 0.09 * third
    elif scenario == 'modulated_partial':
        tone = root + (2.26 - 2 * np.cos(t * 2 * np.pi * 3.3)) * bright + 0.07 * third
    elif scenario == 'upper_attack':
        new_line = 4 * np.sin(angle * order * 1.004 + 0.3)
        upper_harmonic = 0.12 * np.sin(angle * order * 2.023)
        tone = root + 0.26 * bright + 0.07 * third + rise * (new_line + upper_harmonic)
    else:
        raise ValueError(scenario)
    return (begin * tone * 0.04).astype('=f4')


def read_track(exe, audio, mode, rate, f, order):
    result = subprocess.check_output([exe, str(rate), mode, audio], text=True)
    frames = list(csv.DictReader(io.StringIO(result)))
    def code(frame):
        hz = float(frame['hz'])
        if frame['tracked'] == '0' or hz <= 0:
            return '-'
        if abs(1200 * math.log2(hz / f)) < 50:
            return 'L'
        if abs(1200 * math.log2(hz / f / order)) < 50:
            return 'H'
        return 'X'
    prior = ''.join(code(r) for r in frames if 0.7 <= int(r['sample']) / rate < 1.1)
    track = ''.join(code(r) for r in frames if 1.1 <= int(r['sample']) / rate < 1.6)
    return prior, track


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--play', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    scenarios = ['harmonic_surge', 'restrike', 'modulated_partial', 'upper_attack']
    cases = itertools.product([625, 790, 936, 1038], [2, 4], [44100, 48000], ['standard', 'strong'], scenarios)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / 'audio.f32'
        for f, order, rate, mode, scenario in cases:
            probe(f, order, rate, scenario).tofile(audio)
            prior, track = read_track(args.play.resolve(), audio, mode, rate, f, order)
            rows.append(dict(root_hz=f, order=order, rate=rate, mode=mode, scenario=scenario,
                             prior=prior, track=track, established=int('LLL' in prior),
                             acquired=int('HHH' in track), any_high=int('H' in track),
                             low=track.count('L'), high=track.count('H'), other=track.count('X'),
                             silent=track.count('-')))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('order,scenario,n,established,acquired,any_high,other_frames,silent_frames')
    for order, scenario in itertools.product([2, 4], scenarios):
        group = [r for r in rows if r['order'] == order and r['scenario'] == scenario]
        values = [sum(r[k] for r in group) for k in ['established','acquired','any_high','other','silent']]
        print(order, scenario, len(group), *values, sep=',')


if __name__ == '__main__':
    main()
