#!/usr/bin/env python3
"""Import Meta Piano v1.0.0 CC0 upright samples directly from the WAV release.

https://github.com/facebookincubator/Meta-open-sound/releases/tag/meta-piano-v1.0.0
This importer reads the recorded WAVs and validates the index against the SFZ
map. No sampler effects, note remapping, transposition or gain changes.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import shutil
import urllib.request
import zipfile

URL = ('https://github.com/facebookincubator/Meta-open-sound/releases/download/'
       'meta-piano-v1.0.0/meta-open-sound-meta-piano-wav.zip')
SHA = '0536f29ea2342fe63571d3031e9c8edde2558f6abf7f31ebc866dee3a635bf60'
HEADER = 'id,source,instrument,midi,dynamic,path,url,sha256,channel,start_s,end_s'
NOTES = 'C Cs D Ds E F Fs G Gs A As B'.split()
LAYERS = ['pp', 'mp', 'mf', 'ff']


def verify(archive):
    h = hashlib.sha256()
    with archive.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    if h.hexdigest() != SHA:
        raise ValueError(f'Wrong SHA-256 for {archive}. Use Meta Piano WAV v1.0.0.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--zip', type=Path, help='Existing WAV release archive')
    parser.add_argument('--midi', type=int, nargs='+', help='Extract these MIDI keys only')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    archive = args.zip or args.out / 'MetaPiano.zip'
    if not archive.is_file() and not args.zip:
        tmp = archive.with_suffix('.part')
        with urllib.request.urlopen(URL, timeout=240) as response, tmp.open('wb') as out:
            shutil.copyfileobj(response, out, 1024*1024)
        verify(tmp)
        tmp.replace(archive)
    else:
        verify(archive)
    rows = []
    keys = set(args.midi) if args.midi else set(range(21, 109))
    if not keys <= set(range(21, 109)):
        parser.error('MIDI keys must be in 21..108')
    with zipfile.ZipFile(archive) as src:
        sfz = src.read('meta-piano.sfz').decode('utf-8')
        mapping = {sample: int(key) for key, sample in re.findall(
            r'<region>\s+key=(\d+)\s+sample=(\S+\.wav)', sfz)}
        sums = {name: digest for digest, name in
                (line.split() for line in src.read('SHA256SUMS').decode().splitlines() if line.strip())}
        for midi in sorted(keys):
            note = NOTES[midi % 12] + str(midi // 12 - 1)
            for i, dyn in enumerate(LAYERS, 1):
                name = f'INSPiano_Vel{i:02d}_{note}_01.wav'
                path = 'wav/' + name
                if mapping.get(name) != midi:
                    raise ValueError(f'SFZ key mismatch for {name}')
                sound = src.read(name)
                digest = hashlib.sha256(sound).hexdigest()
                if sums[name] != digest:
                    raise ValueError(f'Wrong digest for {path}')
                file = args.out / path
                file.parent.mkdir(exist_ok=True)
                file.write_bytes(sound)
                rows.append([f'meta_{midi:03}_{i}', 'MetaPiano', 'FeltUpright',
                             midi, dyn, path, URL, digest, 0, 0, ''])
    with (args.out / 'manifest.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(HEADER.split(','))
        writer.writerows(rows)
    print(f'{len(rows)} samples, {len(keys)} distinct recorded keys')


if __name__ == '__main__':
    main()
