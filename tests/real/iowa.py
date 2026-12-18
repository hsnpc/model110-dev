#!/usr/bin/env python3
"""Recreate an Iowa MIS corpus from a pinned v0.0.6 manifest.

Source: Lawrence Fritts, University of Iowa Electronic Music Studios
https://theremin.music.uiowa.edu/mis.html
https://theremin.music.uiowa.edu/MISpiano.html (Steinway & Sons Model B)
https://theremin.music.uiowa.edu/MIS-Pitches-2012/ (other instruments)

Supply the reference CSV first and a separate local corpus directory second.
The optional FFT audit uses NumPy and the left channel of these stereo AIFF
files. It is an independent diagnostic, not a label correction or tuner score.
"""
import argparse
import concurrent.futures
import csv
import hashlib
import math
from pathlib import Path
import re
import struct
import time
import urllib.parse
import urllib.request

HEADER = 'id,source,instrument,midi,dynamic,path,url,sha256,channel,start_s,end_s'.split(',')
CHROMATIC = 'C Db D Eb E F Gb G Ab A Bb B'.split()


def validate(row):
    name = row['path'].split('/')[-1]
    url = urllib.parse.urlsplit(row['url'])
    note = re.fullmatch(r'[A-Za-z.]+\.(pp|mf|ff)(?:\.sul[A-Za-z]+)?\.([A-G]b?)([0-8])(?:\.stereo)?\.aiff?', name)
    if (row['path'] != 'audio/' + name or not note or
            url.scheme != 'https' or url.netloc != 'theremin.music.uiowa.edu' or
            not url.path.startswith('/sound%20files/MIS') or
            url.path.split('/')[-1] != name or
            not re.fullmatch('[a-f0-9]{64}', row['sha256']) or
            note[1] != row['dynamic'] or int(row['channel']) != 0 or
            CHROMATIC.index(note[2]) + 12 * (1 + int(note[3])) != int(row['midi'])):
        raise ValueError('Unexpected Iowa manifest entry: ' + row['id'])


def obtain(row, out, offline):
    path = out / row['path']
    if path.is_file():
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f'{path}: existing file has the wrong SHA-256')
        return
    if offline:
        raise FileNotFoundError(path)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(row['url'], timeout=90) as src:
                raw = src.read(32 * 1024 * 1024)
            if not raw.startswith(b'FORM') or hashlib.sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('Server content does not match the pinned SHA-256')
            break
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))
    part = path.with_suffix(path.suffix + '.part')
    part.write_bytes(raw)
    part.replace(path)


def channel_zero(path):
    # Narrow reader for pinned 44.1 kHz 16/24-bit stereo AIFF originals.
    import numpy as np
    data = path.read_bytes()
    if data[8:12] != b'AIFF':
        raise ValueError(path)
    chunks = {}
    pos = 12
    while pos + 8 <= len(data):
        key, size = struct.unpack_from('>4sI', data, pos)
        chunks[key] = memoryview(data)[pos + 8:pos + 8 + size]
        pos += size + 8 + size % 2
    nch, count, bits, exp, mantissa = struct.unpack_from('>HIHHQ', chunks[b'COMM'])
    rate = math.ldexp(mantissa, exp - 16383 - 63)
    if rate != 44100 or nch != 2 or bits not in (16, 24):
        raise ValueError(f'{path}: unexpected AIFF format {rate}, {nch}, {bits}')
    body = chunks[b'SSND']
    offset = struct.unpack_from('>I', body)[0] + 8
    if len(body) - offset < count * nch * (bits // 8):
        raise ValueError(f'{path}: truncated audio')
    count = min(count, 8 * int(rate))
    if bits == 16:
        return np.frombuffer(body, '>i2', count * 2, offset)[::2].astype(float) / 32768
    u = np.frombuffer(body, 'u1', count * 6, offset).reshape(-1, 6)
    high = u[:, 0].view('i1').astype('i4')
    pcm = (high << 16) | (u[:, 1].astype('i4') << 8) | u[:, 2]
    return pcm.astype(float) / 8388608


def inspect(row, out):
    import numpy as np
    x = channel_zero(out / row['path'])
    # Use 10 ms blocks and ignore DC for this diagnostic only.
    x -= x.mean()
    rms = np.mean(x[:len(x)//441*441].reshape(-1, 441)**2, axis=1)**.5
    onset = int(np.argmax(rms >= rms.max() * .12)) * 441
    segment = x[onset:onset + 33075]
    spec = np.abs(np.fft.rfft(segment * np.hanning(len(segment))**.65, n=65536))
    peaks = np.flatnonzero((spec[1:-1] > spec[:-2]) & (spec[1:-1] > spec[2:])) + 1
    peaks = peaks[np.argsort(-spec[peaks])]
    freq = peaks * 44100 / 65536
    nominal = 440 * 2 ** ((int(row['midi']) - 69) / 12)
    harmonic = np.maximum(1, np.rint(freq / nominal))
    cents = 1200 * np.log2(freq / (nominal * harmonic))
    fraction = np.sum(spec[peaks][abs(cents) < 70]**2) / np.sum(spec[peaks]**2)
    return dict(id=row['id'], midi=row['midi'], onset_s=round(onset/44100, 3),
                nominal_hz=round(nominal, 2), peak_hz=round(freq[0], 2),
                peak_harmonic=int(harmonic[0]), peak_offset_cents=round(cents[0], 1),
                peak_energy_fraction_within_70c=round(fraction, 4),
                six_peaks_hz=' '.join(f'{p:.2f}' for p in freq[:6]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path, help='Released source manifest')
    parser.add_argument('out', type=Path, help='Local Iowa corpus directory')
    parser.add_argument('--offline', action='store_true', help='Verify previously acquired source files only')
    parser.add_argument('--audit', action='store_true', help='Write a separate NumPy FFT cross-check to audit.csv')
    parser.add_argument('--jobs', type=int, choices=range(1, 9), default=4)
    parser.add_argument('--ids', nargs='+', help='Restrict to named Iowa IDs. Use a separate output directory.')
    args = parser.parse_args()
    dest = args.out / 'manifest.csv'
    if args.ids and dest.resolve() == args.reference.resolve():
        parser.error('Choose a separate output directory for a subset')
    with args.reference.open(encoding='utf-8-sig', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['source'] == 'Iowa'
                and (not args.ids or r['id'] in args.ids)]
    if not rows or (args.ids and set(args.ids) != {r['id'] for r in rows}):
        parser.error('No Iowa matches or unknown IDs')
    if any(len({r[k] for r in rows}) != len(rows) for k in ('id', 'path')):
        parser.error('Duplicate Iowa IDs or paths')
    for row in rows:
        validate(row)
    (args.out / 'audio').mkdir(parents=True, exist_ok=True)
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = {pool.submit(obtain, r, args.out, args.offline): r for r in rows}
        for task in concurrent.futures.as_completed(jobs):
            try:
                task.result()
            except (OSError, ValueError) as err:
                failures += 1
                print(jobs[task]['id'], str(err))
    if failures:
        raise SystemExit(f'{failures} failed. Rerun to resume. No manifest updated.')
    if dest.resolve() != args.reference.resolve():
        with dest.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, HEADER, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
    print(f'Verified {len(rows)} Iowa originals')
    if args.audit:
        results = [inspect(r, args.out) for r in rows]
        with (args.out / 'audit.csv').open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, list(results[0]))
            writer.writeheader()
            writer.writerows(results)


if __name__ == '__main__':
    main()
