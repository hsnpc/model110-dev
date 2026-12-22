"""Verify all dev1 input PCM and archived full-stream hashes before comparison."""
import csv
import gzip
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

DEV = Path(__file__).resolve().parents[3]
BASE = DEV/'validation/v0.1.1-dev1'
def digest(buf):
    return hashlib.sha256(buf).hexdigest()


def verify(audio, work, base_cache, manifest):
    with (DEV/'validation/v016/range/range/catalog.csv').open() as fd:
        clips = list(csv.DictReader(fd))
    assert len(clips) == 3247
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(filename=str(manifest), mode='wb', mtime=0) as out:
        out.write(b'file,sha256\n')
        for c in clips:
            path = audio/c['clip']
            assert digest(path.read_bytes()) == c['clip_sha256']
            x, sr = sf.read(path)
            assert sr == int(c['sr'])
            for rate in (44100, 48000):
                g = math.gcd(rate, sr)
                y = resample_poly(x, rate//g, sr//g, window=('kaiser', 8.6))
                for route, amp in [('direct', 1.), ('mic', 10**(-42/20))]:
                    expected = (y*amp).astype('=f4').tobytes()
                    file = work/'pcm'/f"{c['id']}-{rate}-{route}"
                    assert file.read_bytes() == expected
                    out.write(f'{file.name},{digest(expected)}\n'.encode())
    print('All 12,988 PCM buffers match their source and transform.', flush=True)
    if base_cache == '-':
        return
    cache = Path(base_cache)/json.loads((BASE/'controls/probes/run.json').read_text())['core_sha256']
    count = 0
    rows = defaultdict(list)
    with gzip.open(BASE/'bank/runs.csv.gz','rt') as fd:
        for r in csv.DictReader(fd):
            rows['-'.join(r[k] for k in ('panel','rate','route','mode'))].append(r['sha'])
    for group, hashes in rows.items():
        for start in range(0, len(hashes), 20):
            raw = gzip.decompress((cache/f'{group}-{start}.gz').read_bytes()).strip().split(b'\n\n')
            assert [digest(block) for block in raw] == hashes[start:start+20]
            count += len(raw)
    assert count == 69390
    print('All 69,390 archived dev1 stream digests match the host cache.', flush=True)


if __name__ == '__main__':
    verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
