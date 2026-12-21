"""Omit just the lower-line veto in a private native driver, leaving app files intact."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'release14/field'))
import build

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--app', type=Path, required=True)
parser.add_argument('--archive', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--fixed-ratio',action='store_true',help='Keep the veto but use the same 2:1 ratio on stable peaks')
args = parser.parse_args()
cpp = args.app.resolve() / 'app/src/main/cpp'
source = (cpp / 'mono/treble.cpp').read_text()
clause = """        if (p.hz >= 150.0 && p.hz < 880.0 && p.snr >= 5.0 && p.coherence >= 0.60) {
            // Two strong neighbouring tines can broaden the lower peak.
            // Trust its phase and prominence even when the shape is broad.
            const bool stable = p.snr >= 10.0 && p.coherence >= 0.80;
            if ((p.sharpness >= 0.50 || p.snr >= 10.0) &&
                p.amplitude > (stable ? 1.50 : 2.0) * best->amplitude) return nullptr;
        }"""
if source.count(clause) != 1:
    raise ValueError('Expected v0.0.15 lower-line veto once')
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=False)
probe = out / 'treble.cpp'
replacement = clause.replace('const bool stable = p.snr >= 10.0 && p.coherence >= 0.80;',
                             'const bool stable = false;') if args.fixed_ratio else ''
probe.write_text(source.replace(clause, replacement))
build.build(args.app, args.archive, out/'control')
subprocess.run([os.getenv('CXX', 'g++'), '-O3', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                '-I', cpp, out/'control.cpp', probe, args.archive, '-pthread', '-o', out/'play'], check=True)
