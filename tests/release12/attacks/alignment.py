"""Follow up two mixed outcomes in development across nine input alignments."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from score import measure, read


def capture(root, work, exe, panel):
    data, _ = read(root / panel)
    sha = json.loads((root / panel / 'capture.json').read_text())['play_sha256']
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == sha
    out = root / 'alignment'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, (out / (panel + '.csv.gz')).open('wb') as raw:
        with gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as f:
            f.write(b'case,offset,sample,tracked,hz,target_hz,clarity,rms\n')
            for case in ('d000', 'd050'):
                row = data[case]
                assert row['a4'] == '440' and row['sr'] == '44100'
                pcm = (work / (case + '.f32')).read_bytes()
                assert hashlib.sha256(pcm).hexdigest() == row['pcm_sha256']
                for pad in range(0, 2049, 256):
                    path = Path(tmp) / 'shift.f32'
                    path.write_bytes(bytes(pad * 4) + pcm)
                    block = subprocess.check_output([exe, '44100', 'strong', path, 'mic'])
                    for line in block.splitlines()[1:]:
                        f.write(f'{case},{pad},'.encode() + line + b'\n')


def score(root):
    records = {}
    for tag, panel in (('old_', 'baseline'), ('new_', 'candidate')):
        inputs, trials = read(root / panel)
        grouped = {}
        with gzip.open(root / 'alignment' / (panel + '.csv.gz'), 'rt') as f:
            for row in csv.DictReader(f):
                k = row['case'], int(row['offset'])
                grouped.setdefault(k, []).append([float(row[x]) for x in ('sample', 'tracked', 'hz', 'target_hz', 'clarity', 'rms')])
        assert set(grouped) == {(case, n) for case in ('d000', 'd050') for n in range(0, 2049, 256)}
        for (case, pad), rows in sorted(grouped.items()):
            frames = np.array(rows)
            if pad == 0:
                assert np.array_equal(frames, trials[case, 'strong'])
            r = inputs[case]
            m = measure(dict(r, onset=int(r['onset']) + pad), frames)
            dest = records.setdefault((case, pad), dict(case=case, mode='strong', offset=pad))
            dest.update({tag + k: v for k, v in m.items()})
    file = io.StringIO(newline='')
    w = csv.DictWriter(file, fieldnames=list(next(iter(records.values()))))
    w.writeheader()
    w.writerows(records.values())
    return file.getvalue().encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--old', type=Path)
    parser.add_argument('--new', type=Path)
    args = parser.parse_args()
    out = args.root / 'alignment' / 'trials.csv'
    if args.work:
        if not (args.old and args.new):
            parser.error('Supply both --old and --new executables for replay')
        capture(args.root, args.work, args.old, 'baseline')
        capture(args.root, args.work, args.new, 'candidate')
        out.write_bytes(score(args.root))
    else:
        assert out.read_bytes() == score(args.root)
