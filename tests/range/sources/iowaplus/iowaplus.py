#!/usr/bin/env python3
"""Rebuild the additional Iowa subset from its pinned, segmented CSV.

These are chromatic-scale AIFF files from University of Iowa Electronic Music
Studios. Each source file has multiple single-note ranges. Download each file
once and reuse it for all referenced ranges in the manifest.
"""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import re
import tempfile
import time
import urllib.parse
import urllib.request

COLUMNS = 'id,source,instrument,midi,dynamic,path,url,sha256,channel,start_s,end_s'.split(',')
HOST = 'https://theremin.music.uiowa.edu/sound%20files/MIS/'


def digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def validate(rows):
    by_path = {}
    ranges = {}
    if not rows or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Expected one or more unique iop_ identifiers')
    for row in rows:
        url, path, sha = (row[k] for k in ('url', 'path', 'sha256'))
        name = Path(path).name
        if not (re.fullmatch(r'[A-Za-z0-9_.]+\.aiff?', name)
                and path == 'audio/' + name
                and (url.startswith(HOST) or url == 'https://theremin.music.uiowa.edu/' + name)
                and urllib.parse.urlsplit(url).path.endswith('/' + name)
                and row['source'] == 'Iowa' and row['channel'] == '0'
                and row['dynamic'] in ('pp', 'mf', 'ff')
                and '.' + row['dynamic'] + '.' in name
                and 12 <= int(row['midi']) <= 108
                and re.fullmatch(r'[a-f0-9]{64}', sha)):
            raise ValueError('Bad Iowa reference ' + row['id'])
        if by_path.setdefault(path, (url, sha)) != (url, sha):
            raise ValueError('Conflicting records ' + path)
        start, end = float(row['start_s']), float(row['end_s'])
        if not (0 <= start < end and end - start >= 0.5):
            raise ValueError('Invalid time range ' + row['id'])
        ranges.setdefault(path, []).append((start, end))
    for path, intervals in ranges.items():
        intervals.sort()
        if any(b > c for (_, b), (c, _) in zip(intervals, intervals[1:])):
            raise ValueError('Overlapping time ranges ' + path)
    return by_path


def fetch(path, url, sha, offline):
    if path.is_file():
        if digest(path) != sha:
            raise ValueError('Wrong digest for existing file ' + str(path))
        return
    if offline:
        raise FileNotFoundError(path)
    for attempt in range(3):
        try:
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                part = Path(tmp, 'download')
                with urllib.request.urlopen(url, timeout=120) as src, part.open('wb') as dst:
                    while chunk := src.read(1024 * 1024):
                        dst.write(chunk)
                        if dst.tell() > 128 * 1024**2:
                            raise ValueError('File exceeds download bound')
                if digest(part) != sha:
                    raise ValueError('Unexpected upstream file ' + url)
                part.replace(path)
                return
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path, help='CSV with original source rows')
    parser.add_argument('out', type=Path, help='Recording directory')
    parser.add_argument('--offline', action='store_true', help='Verify local files only')
    parser.add_argument('--jobs', type=int, choices=range(1, 5), default=3)
    args = parser.parse_args()
    with args.reference.open(encoding='utf-8-sig', newline='') as f:
        rows = [row for row in csv.DictReader(f) if row['id'].startswith('iop_')]
    files = validate(rows)
    (args.out / 'audio').mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = [pool.submit(fetch, args.out / path, url, sha, args.offline)
                for path, (url, sha) in files.items()]
        for job in jobs:
            job.result()
    dest = args.out / 'manifest.csv'
    if dest.resolve() != args.reference.resolve():
        with dest.open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, COLUMNS, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
    print('Checked', len(files), 'AIFF files for', len(rows), 'isolated Iowa events')


if __name__ == '__main__':
    main()
