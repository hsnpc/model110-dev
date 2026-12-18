#!/usr/bin/env python3
"""Rebuild the VSCO2 subset from its released manifest and original SFZ region map."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path
import re
import tempfile
import time
import urllib.parse
import urllib.request

AUDIO = '440300901dfe9275fd84e0b7763af1f8443ae62e'
MAP = '6dd651d55dde97fd4028699be9d4481f26917891'
RAW = 'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/'
UP = {'Piccolo','Glockenspiel','Xylophone','TubularBells'}


def read_rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        result = {}
        for r in csv.DictReader(f):
            if not r['id'].startswith('orch_') or r['id'] in result:
                raise ValueError('Invalid or duplicate ID ' + r['id'])
            result[r['id']] = r
    if not result:
        raise ValueError('Empty table')
    return result


def install(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(content)
    Path(f.name).replace(path)


def fetch(job):
    path,url,git_digest,sha256,offline = job

    def valid(data):
        blob = hashlib.sha1(('blob %d\0' % len(data)).encode() + data).hexdigest()
        return blob == git_digest and (not sha256 or hashlib.sha256(data).hexdigest() == sha256)

    if path.is_file() and valid(path.read_bytes()):
        return
    if offline:
        raise ValueError('Missing or damaged ' + str(path))
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=60) as response:
                data = response.read()
            if not valid(data):
                raise ValueError('Failed digest check for ' + url)
            install(path,data)
            return
        except (OSError,ValueError):
            if attempt==2:
                raise
            time.sleep(2**attempt)


def parse_map(path):
    sfz = path.read_text(encoding='utf-8-sig')
    directory = re.search('default_path=(.+)',sfz)[1].strip().replace('\\','/')
    rows = set()
    for entry in sfz.split('<region>')[1:]:
        name = re.search(r'sample=(.*?\.wav)',entry,re.I)[1]
        root,lo,hi = [re.search(tag + r'=(\d+)',entry)[1] for tag in ('pitch_keycenter','lovel','hivel')]
        rows.add(((directory+name).lower(),root,lo,hi))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',type=Path,help='Original VSCO2 manifest.csv')
    p.add_argument('out',type=Path,help='Destination directory')
    p.add_argument('--regions',type=Path,help='Original regions.csv beside the manifest by default')
    p.add_argument('--jobs',type=int,default=4,choices=range(1,9))
    p.add_argument('--offline',action='store_true',help='Verify previously downloaded WAV and SFZ files only')
    args=p.parse_args()
    regions=read_rows(args.regions or args.reference.with_name('regions.csv'))
    rows=read_rows(args.reference)
    if rows.keys()!=regions.keys():
        p.error('IDs differ between input tables')
    wavs=[]
    maps={}
    for key,r in rows.items():
        a=regions[key]
        sfz=a['sfz']
        if not re.fullmatch(r'[A-Za-z0-9_-]+\.sfz',sfz):
            raise ValueError(sfz)
        if r['source']!='VSCO2' or not re.fullmatch(r'files/[a-f0-9]{40}\.wav',r['path']):
            raise ValueError(key)
        if not r['url'].startswith(RAW+AUDIO+'/') or Path(r['path']).stem!=a['wav_git_blob']:
            raise ValueError('Invalid audio reference ' + key)
        if r['midi']!=a['midi'] or int(r['midi'])!=int(a['keycenter'])+12*(r['instrument'] in UP):
            raise ValueError('Unexpected pitch map ' + key)
        maps[sfz]=(args.out/'sfzs'/sfz,RAW+MAP+'/'+sfz,a['sfz_git_blob'],None,args.offline)
        wavs.append((args.out/r['path'],r['url'],a['wav_git_blob'],r['sha256'],args.offline))
    for folder in ['sfzs','files']:
        (args.out/folder).mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(fetch,maps.values()))
        zones={name:parse_map(job[0]) for name,job in maps.items()}
        for key,r in rows.items():
            a=regions[key]
            src=urllib.parse.unquote(r['url'][len(RAW+AUDIO+'/'):])
            if Path(src).name.lower()!=a['wav'].lower() or (src.lower(),a['keycenter'],a['lovel'],a['hivel']) not in zones[a['sfz']]:
                raise ValueError('SFZ region mismatch ' + key)
        print('Verified',len(maps),'SFZ maps',flush=True)
        for i,_ in enumerate(pool.map(fetch,wavs),1):
            if i%100==0:
                print(i,'of',len(rows),'recordings',flush=True)
    dest=args.out/'manifest.csv'
    if dest.resolve()!=args.reference.resolve():
        install(dest,args.reference.read_bytes())
    print('Verified',len(rows),'recordings')


if __name__=='__main__':
    main()
