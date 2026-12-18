#!/usr/bin/env python3
"""Import the nine CC0 FreePats banks used in this cross-instrument evaluation."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import shutil
import urllib.parse
import urllib.request
import zipfile

# Source repository, Git commit, manifest instrument, ID abbreviation.
BANKS = (
    ('bagpipe', '496f2f6e82f226d650e270c0f0ad5febbebec249', 'Bagpipe', 'bag'),
    ('button-accordion-HN', 'd70d16456fd99305d1c24c612b205ab38846eb0f', 'ButtonAccordion', 'acc'),
    ('electric-bass-YR', '8dcb7ea9116f417273ef8c030d15e7b3aa654301', 'ElectricBass', 'bas'),
    ('electric-guitar-FSBS-clean', '192cf0d9bf2c4ba6ead8e3524ba3f78818e4fe91', 'ElectricGuitar', 'eg'),
    ('glass', '8b2fd2c0dfc334b6c16eaac418c8e73020be1105', 'WaterGlass', 'gla'),
    ('hang-D-minor', 'fdeca2ec981ab374607f250bccb1452b531ac13a', 'Hang', 'han'),
    ('ocarina1', '241bdfde388624d9ea598ac183c3e50071c89924', 'Ocarina', 'oca'),
    ('spanish-classical-guitar', '6f4eb1b092acc88f5448cea1a0001bd07b971af8', 'ClassicalGuitar', 'cg'),
    ('ukulele1', '86d345f6f7b79a106ace98eca0da19b087786dba', 'Ukulele', 'uke'),
)
HEADER = 'id,source,instrument,midi,dynamic,path,url,sha256,channel,start_s,end_s'
NAMES = 'C C# D D# E F F# G G# A A# B'.split()


def get_archive(folder, bank, commit):
    archive = folder / (bank + '.zip')
    if not archive.exists():
        url = 'https://codeload.github.com/freepats/' + bank + '/zip/' + commit
        tmp = archive.with_suffix('.part')
        with urllib.request.urlopen(url, timeout=180) as src, tmp.open('wb') as dst:
            shutil.copyfileobj(src, dst)
        with zipfile.ZipFile(tmp) as z:
            if z.comment.decode() != commit:
                raise ValueError('Unexpected archive revision for ' + bank)
        tmp.replace(archive)
    return archive


def regions(text):
    # Resolve only the opcodes used for finding original notes. Ignore loops,
    # pitch correction, envelope, gain and all other sampler processing.
    for group in text.split('<group>')[1:]:
        group_head, *body = group.split('<region>')
        if 'trigger=release' in group_head:
            continue
        for r in body:
            if 'body-tap' in r or 'chuck.' in r:
                continue
            file = re.search(r'sample=([^\r\n]+?\.flac)', r)
            root = re.search(r'\b(?:pitch_keycenter|key)=(\d+)', group_head + r)
            if file is None or root is None:
                raise ValueError('Unknown region ' + r)
            yield file[1], int(root[1])


def check_name(tag, sample, key):
    stem = Path(sample).stem.replace('Bb', 'A#')
    # This accordion bank names middle C as C5, with SFZ root MIDI 60.
    expect = NAMES[key % 12] + str(key // 12 - int(tag != 'acc'))
    if tag == 'bas' and key != 40:
        expect = expect[:-1]
    value = stem.removeprefix('drone_').removeprefix('Button Accordion HN ')
    if value.split('_')[0].split('-')[0] != expect:
        raise ValueError(f'Check SFZ key {key} against {sample} (expected {expect})')


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    hashes = set()
    for repo, commit, instrument, tag in BANKS:
        base = f'https://raw.githubusercontent.com/freepats/{repo}/{commit}/'
        n = 0
        with zipfile.ZipFile(get_archive(folder, repo, commit)) as z:
            if z.comment.decode() != commit:
                raise ValueError('Unpinned source ' + repo)
            prefix = z.namelist()[0]
            for sfz in sorted(z.namelist()):
                if not sfz.endswith('.sfz') or 'small' in sfz.lower():
                    continue
                for sample, key in regions(z.read(sfz).decode('utf-8-sig')):
                    # Omit guitar range extensions below open E2 or beyond
                    # conservative upper fret limits. Cap repeated glass takes.
                    if tag == 'cg' and not 40 <= key <= 83:
                        continue
                    if tag == 'eg' and not 40 <= key <= 85:
                        continue
                    if tag == 'gla' and int(Path(sample).stem.split('_')[-1]) > 3:
                        continue
                    check_name(tag, sample, key)
                    data = z.read(prefix + sample)
                    digest = hashlib.sha256(data).hexdigest()
                    if not data.startswith(b'fLaC') or digest in hashes:
                        raise ValueError('Check sample ' + sample)
                    hashes.add(digest)
                    dynamic = 'unknown'
                    if tag == 'eg':
                        dynamic = 'soft' if '_soft_' in sample else 'regular'
                    n += 1
                    uid = f'plk_{tag}_{key:03d}_{n:03d}'
                    rel = f'audio/{uid}.flac'
                    (folder / 'audio').mkdir(exist_ok=True)
                    (folder / rel).write_bytes(data)
                    rows.append([uid, 'FreePats', instrument, key, dynamic, rel,
                                 base + urllib.parse.quote(sample), digest, 0, 0, ''])
        print(instrument, n)
    return sorted(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    p.add_argument('--reference', type=Path, help='Compare to an existing source manifest')
    args = p.parse_args()
    rows = run(args.out)
    if args.reference:
        with args.reference.open(encoding='utf-8-sig') as f:
            old = list(csv.reader(f))
        if old != [HEADER.split(',')] + [[str(x) for x in r] for r in rows]:
            raise ValueError('Manifest changed')
    with (args.out / 'manifest.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(HEADER.split(','))
        w.writerows(rows)
    print(len(rows), 'distinct files')


if __name__ == '__main__':
    main()
