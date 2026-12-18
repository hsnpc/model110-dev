#!/usr/bin/env python3
"""Controlled MONO pitch sweeps, beating and phase continuity at the native frame boundary."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
KEYS = {'E1': 28, 'A2': 45, 'A4': 69, 'C6': 84, 'G#7': 104}
# Piecewise-linear pitch paths from onset, expressed in seconds and cents.
MOTION = {
    'still': [(0, 0)],
    'slow': [(0, -40), (0.8, -40), (2.2, 0)],
    'fast': [(0, 25), (1.15, 25), (1.4, -5)],
    'fine': [(0, -2), (0.95, -2), (2.15, 2)],
    'return': [(0, -9), (0.9, -9), (1.4, 4), (1.65, 4), (2.1, 0)],
    'boundary': [(0, 42), (1.0, 42), (1.8, 58)],
}
LEAD, END = 0.5, 3.35
BEAT = 0.94
SCENES = ('clear', 'decay', 'valley', 'strings')


def matrix():
    for key in KEYS:
        for scene in SCENES:
            for motion in MOTION:
                yield key, scene, motion, 48000, 440
    # Paired rates and extreme reference settings on two contrasting notes.
    for key in ('A2', 'C6'):
        for scene in ('clear', 'valley'):
            for motion in ('still', 'fine'):
                for sr, ref in ((44100, 440), (48000, 390), (48000, 490)):
                    yield key, scene, motion, sr, ref


def prepare(key, scene, motion, sr, ref):
    base = ref * 2 ** ((KEYS[key] - 69) / 12)
    t = np.arange(round(END * sr) + 1) / sr
    curve = np.interp(t, *zip(*MOTION[motion]))
    hz = base * np.exp2(curve / 1200)
    phase = np.r_[0., np.cumsum((hz[1:] + hz[:-1]) * (math.pi / sr))]
    signal = np.zeros_like(t)
    for n in range(1, 8):
        if n * (max(hz[0], hz[-1], base * 1.04) + BEAT) > 0.42 * sr:
            break
        part = np.sin(n * phase + 0.33 * (n - 1)) / n**1.2
        # Exact sum of two equally weighted harmonic series with symmetric spacing.
        if scene == 'strings':
            part *= np.cos(n * math.pi * BEAT * t)
        signal += part
    signal *= 0.18 * (1 - np.exp(-t / 0.006))
    if scene in ('decay', 'valley'):
        signal *= np.exp(-t * math.log(10) * 42 / (20 * END))
    if scene == 'valley':
        signal *= (1 + 0.95 * np.cos(2 * math.pi * BEAT * t)) / 1.95
    assert np.max(np.abs(signal)) < 0.99
    audio = np.pad(signal[:-1], (round(LEAD * sr), 0)).astype('=f4').tobytes()
    return base, curve, phase, audio


def compile_driver(app, lib, temp):
    cpp = app.resolve() / 'app/src/main/cpp'
    listing = (cpp / 'core_sources.cmake').read_text()
    sources = [cpp / f for f in re.findall(r'^\s*([\w/]+\.cpp)\s*$', listing, re.M)]
    if len(sources) < 2 or len(sources) != len(set(sources)):
        raise RuntimeError('Check core_sources.cmake')
    cxx = os.environ.get('CXX', 'g++')
    flags = ['-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror', '-I'+str(cpp)]
    executable = temp / 'probe'
    subprocess.run([cxx, *flags, HERE/'probe.cpp', *([lib] if lib else sources),
                    '-pthread', '-o', executable], check=True)
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    files = sorted(set(sources) | set(cpp.rglob('*.hpp')) | {cpp/'core_sources.cmake'})
    return executable, dict(compiler=subprocess.check_output([cxx, '--version'],text=True).splitlines()[0],
        python=platform.python_version(), numpy=np.__version__,
        core_archive_sha256=digest(lib) if lib else None,
        sources={str(f.relative_to(cpp)):digest(f) for f in files},
        driver_sha256=digest(HERE/'probe.cpp'))


def run(args):
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, gzip.open(args.out/'frames.csv.gz','wt',newline='') as dest:
        driver, info = compile_driver(args.app_root, args.core_lib, Path(temp))
        records = csv.writer(dest)
        records.writerow('key scene motion sr ref mode ms reference_c measured_c target_c ring_c confidence phase_rad phase_error_rad valley'.split())
        n = 0
        for key, scene, motion, sr, ref in matrix():
            base, curve, phase, audio = prepare(key, scene, motion, sr, ref)
            lead = round(LEAD * sr)
            for mode in ('standard','strong'):
                prev = None
                result = subprocess.run([driver,str(sr),str(ref),mode], input=audio,
                                        check=True, stdout=subprocess.PIPE)
                data = np.loadtxt(io.BytesIO(result.stdout), delimiter=',')
                if not np.isfinite(data).all() or np.any(np.diff(data[:,0]) <= 0):
                    raise ValueError('Invalid native output')
                for sample,tracked,hz,target,ring,conf,angle,ring_c in data:
                    i = int(sample) - lead
                    if i < 0:
                        continue
                    t = i / sr
                    measured = 1200 * math.log2(hz/base) if tracked else None
                    label = 1200 * math.log2(target/base) if tracked else None
                    valid = (tracked and ring and conf >= .48 and abs(measured - curve[i]) < 50)
                    residual = None
                    if valid and prev and prev[2] == target and scene != 'strings':
                        j, a, _ = prev
                        expected = phase[i] - phase[j] - 2 * math.pi * target * (i-j)/sr
                        residual = math.remainder(angle - a - expected, 2 * math.pi)
                    prev = (i,angle,target) if valid else None
                    valley = int(scene in ('valley','strings') and abs((t * BEAT)%1 - .5) < .1 * BEAT)
                    def fmt(v):
                        return round(float(v),7) if v is not None else ''
                    records.writerow([key,scene,motion,sr,ref,mode,fmt(t*1000),fmt(curve[i]),
                                      fmt(measured),fmt(label),fmt(ring_c) if ring else '',
                                      fmt(conf),fmt(angle) if ring else '',fmt(residual),valley])
                n += 1
            if n % 24 == 0:
                print(n,'trials',flush=True)
        info['trials'] = n
        (args.out/'run.json').write_text(json.dumps(info,indent=2)+'\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root', required=True, type=Path)
    ap.add_argument('--core-lib', type=Path, help='Optional verified prebuilt host archive')
    ap.add_argument('--out', required=True, type=Path)
    run(ap.parse_args())
