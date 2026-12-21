"""Additional upper octave attacks from source-separated instrument clips."""
import argparse
import hashlib
import csv
from fractions import Fraction
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import resample_poly
from phase import save, sha

DEV = Path(__file__).resolve().parents[3]
BASE = DEV / 'validation/v014/legacy/controls'
sys.path.insert(0, str(DEV / 'tests/release12/attacks'))
from stimuli import read_index, load
from run import binary


def variants(audio):
    seen = set()
    for group in ['main', 'extra']:
        with (BASE / group / 'inputs.csv').open() as f:
            for row in csv.DictReader(f):
                seen.update(v for k, v in row.items() if k.startswith('sha'))
    banks = read_index(audio)
    families = ('FluteNonVibrato', 'FluteVibrato', 'Oboe', 'ViolinArco',
                'Harp', 'PsalteryPluck', 'Marimba', 'Xylophone', 'Piano', 'PipeOrgan')
    for i, name in enumerate(families):
        key = 69 if i in [0, 3] else 72
        pitches = []
        for midi in (key, key + 12):
            notes = [r for r in banks[name] if r['origin'] not in seen]
            best = min(notes, key=lambda r: (abs(int(r['midi']) - midi), r['id']))
            assert abs(int(best['midi']) - midi) <= 2
            pitches.append(best)
            seen.add(best['origin'])
        for j, cents in enumerate((0, -16, 21, 30)):
            sr = (48000, 44100)[(i + j) % 2]
            ref = (440, 490, 435, 390)[j]
            lead_ms = (545, 685, 530, 620)[j]
            level = (3, -3, 0, 6)[j]
            low = 460. if key == 69 else 515.
            onset = round(sr * (.08 + lead_ms * .001))
            end = onset + round(.56 * sr)
            mix = np.zeros(end)
            hz = []
            for k, r in enumerate(pitches):
                data, rate = load(audio / r['clip'], r['clip_sha256'])
                goal = low if not k else 2 * low * 2 ** (cents / 1200)
                scale = Fraction(sr / rate * float(r['line_hz']) / goal).limit_denominator(512)
                pcm = resample_poly(data[int(r['onset_clip_sample']):], scale.numerator, scale.denominator)
                pcm[-round(.025*sr):] *= np.linspace(1, 0, round(.025*sr))
                pcm *= .026 / np.sqrt(np.mean(pcm[:round(.14*sr)]**2))
                pcm *= np.exp(-np.arange(len(pcm)) / (sr * (2.4 if k else .77)))
                start = onset if k else round(.08*sr)
                n = min(len(pcm), end - start)
                mix[start:start+n] += pcm[:n] * (10**(level/20) if k else 1.)
                hz.append(float(r['line_hz']) * sr / (rate * float(scale)))
            row = dict(case=f'{name}-{j}', family=name, low_id=pitches[0]['id'],
                       upper_id=pitches[1]['id'], low_source=pitches[0]['origin'],
                       upper_source=pitches[1]['origin'], rate=sr, a4=ref, lead_ms=lead_ms,
                       upper_db=level, offset_cents=cents, onset=onset, prior_hz=hz[0], guide_hz=hz[1])
            yield row, (mix * min(1., .68 / np.max(np.abs(mix)))).astype('<f4')


def capture(args):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / 'jobs.cpp').symlink_to(args.jobs_cpp.resolve())
        (work / 'core.a').symlink_to((args.build / 'core.a').resolve())
        driver, digest = binary(work, args.cpp, work)
        rows, jobs = [], []
        for row, data in variants(args.audio):
            f = work / (row['case'] + '.f32')
            data.tofile(f)
            for index, mode in enumerate(('standard', 'strong')):
                rows.append(dict(**row, mode=mode, pcm_sha256=sha(f)))
                jobs.append(f"{index} {row['rate']} {row['a4']} 0\t{f}\n")
        blocks = subprocess.check_output([driver], input=''.join(jobs).encode()).decode().strip().split('\n\n')
        for row, block in zip(rows, blocks, strict=True):
            seq, prev, ms = '', '', []
            for frame in csv.DictReader(io.StringIO(block)):
                t = (int(frame['sample']) - row['onset']) / row['rate']
                pitch = float(frame['hz']) * int(frame['tracked'])
                def close(key):
                    return pitch > 0. and abs(1200 * np.log2(pitch / row[key])) <= 50
                label = 'H' if close('guide_hz') else 'L' if close('prior_hz') else 'X' if pitch else '-'
                if -.15 <= t < 0:
                    prev += label
                if 0 <= t < .5:
                    seq += label
                    ms.append(round(t * 1000, 3))
            i = seq.find('HHH')
            row.update(previous=prev, track=seq, before_ok=int('LLL' in prev), hit=int(i>=0),
                       stable_ms=ms[i+2] if i>=0 else '', stream_sha256=hashlib.sha256(block.encode()).hexdigest())
        save(args.out, rows)
        args.out.with_suffix('.json').write_text(json.dumps(dict(
            core_sha256=sha(work / 'core.a'), driver_sha256=digest,
            table_sha256=sha(args.out), runs=len(rows)), indent=2) + '\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('build', 'jobs-cpp', 'audio', 'cpp', 'out'):
        cli.add_argument('--' + name, type=Path, required=True)
    capture(cli.parse_args())
