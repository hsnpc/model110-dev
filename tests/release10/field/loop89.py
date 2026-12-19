"""Optional v009-only diagnostic. Capture the pre-publication quadrature loop."""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from field89 import DATA, TESTS, replay, verify

sys.path.insert(0, str(TESTS/'motion9'/'field'/'loop'))
from capture import build, fields


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=DATA)
    p.add_argument('--cpp', type=Path, required=True, help='Original v009 native headers and source')
    p.add_argument('--archive', type=Path, required=True, help='Original v009 core.a')
    p.add_argument('--pcm', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.play = TESTS/'real'/'play.cpp'
    meta = verify(a.root)
    pcm = a.pcm/'89.f32'
    replay.verify_pcm(pcm, meta)
    with TemporaryDirectory() as d:
        exe = build(Path(d), a)
        run = subprocess.run([exe, '48000', 'standard', pcm, 'mic'], capture_output=True, check=True)
    if run.stdout != (a.root/'replay/009/89-standard.csv').read_bytes():
        raise ValueError('Instrumented build differs from the reference capture')
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out/'89-tracking.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['input_samples', 'time_s', *fields])
        for row in csv.reader(io.StringIO(run.stderr.decode())):
            ts = int(row[0])/48000 + float(meta['audio_start_s'])
            w.writerow([row[0], f'{ts:.6f}', *row[1:]])
