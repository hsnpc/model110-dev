#!/usr/bin/env python3
"""Fetch FreePats Upright Piano KW, CC0, recorded by Gonzalo and Roberto.
Source https://github.com/freepats/upright-piano-KW
Index the bank's recorded FLACs only, on their own SFZ root keys. No SFZ
effects, pitch shifts, loops or gain changes are rendered by this importer.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import urllib.parse
import urllib.request
import zipfile

REV = '570f6c60ed2eff67accad3b85d5b452e57a3ad28'
ARCHIVE = 'https://codeload.github.com/freepats/upright-piano-KW/zip/' + REV
RAW = 'https://raw.githubusercontent.com/freepats/upright-piano-KW/' + REV + '/'
PREFIX = 'upright-piano-KW-' + REV + '/'
HEADER = 'id,source,instrument,midi,dynamic,path,url,sha256,channel,start_s,end_s'
NOTE = {'C':0, 'D#':3, 'F#':6, 'A':9, 'B':11}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--zip', type=Path, help='Pre-downloaded commit archive')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    archive = args.zip or args.out / 'UprightKW.zip'
    if not archive.is_file() and not args.zip:
        with urllib.request.urlopen(ARCHIVE, timeout=90) as response:
            data = response.read()
        archive.write_bytes(data)
    rows = []
    with zipfile.ZipFile(archive) as src:
        sfz = src.read(PREFIX + 'UprightPianoKW-20220221.sfz').decode('utf-8')
        for reg in sfz.split('<region>')[1:]:
            midi = int(re.search(r'\b(?:key|pitch_keycenter)=(\d+)', reg)[1])
            p = re.search(r'sample=(samples/([A-G]#?)([0-8])v([HL])\.flac)', reg)
            if not p or NOTE[p[2]] + 12*(1+int(p[3])) != midi:
                raise ValueError(reg)
            name, _, _, dyn = p.groups()
            sound = src.read(PREFIX + name)
            if not sound.startswith(b'fLaC'):
                raise ValueError(name)
            path = args.out / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(sound)
            rows.append([f'kw_{midi:03}_{dyn}', 'FreePats', 'KawaiUpright', midi,
                         dyn, name, RAW + urllib.parse.quote(name),
                         hashlib.sha256(sound).hexdigest(), 0, 0, ''])
    if len(rows) != 66 or len({r[0] for r in rows}) != len(rows):
        raise ValueError('Unexpected KW source set')
    with (args.out / 'manifest.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(HEADER.split(','))
        writer.writerows(sorted(rows))
    print(f'{len(rows)} samples, {len({r[3] for r in rows})} distinct recorded keys')


if __name__ == '__main__':
    main()
