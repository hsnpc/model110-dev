#!/usr/bin/env python3
"""Compare matching MONO trials to a frozen baseline without averaging out regressions."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

import gzip
from summarize import read
from prepare import write

BASE=Path(__file__).resolve().parents[2]/'validation/real'
KEY=('id','stage','rate','mode')


def key(r):
    return tuple(r[x] for x in KEY)


def trials(d):
    rows=read(d/'trials.csv')
    data={key(r):r for r in rows}
    if not rows or len(data)!=len(rows):
        raise ValueError('Missing or duplicate trials')
    return data


def digest(d):
    by_key={}
    with gzip.open(d/'frames.csv.gz','rb') as f:
        header=f.readline()
        if header.split(b',')[:4]!=[s.encode() for s in KEY]:
            raise ValueError('Unexpected frame schema')
        for row in f:
            fields=tuple(x.decode() for x in row.split(b',',4)[:4])
            if fields not in by_key:
                by_key[fields]=hashlib.sha256(header)
            by_key[fields].update(row)
    return {k:v.hexdigest() for k,v in by_key.items()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--exact',action='store_true',help='Require all trial and native frame fields to match')
    a=p.parse_args()
    if a.run.resolve()==a.base.resolve():
        p.error('Choose a new run directory')
    def manifest(folder):
        return json.loads((folder/'run.json').read_text())['manifest_sha256']
    if manifest(a.base)!=manifest(a.run):
        p.error('The two runs have different clips.csv manifests')
    old=trials(a.base)
    new=trials(a.run)
    if not new.keys()<=old.keys():
        p.error('Found trials absent from the reference')
    if a.exact:
        if old!=new:
            p.error('Trial keys or fields differ')
        frames=digest(a.run)
        if frames.keys()!=old.keys() or frames!=digest(a.base):
            p.error('At least one native frame stream differs')
        print('All trial records and frame streams match exactly')
    excluded={r['id'] for r in read(a.base/'review.csv')}
    pairs=[]
    counts=Counter()
    for k,r in sorted(new.items()):
        b=old[k]
        if any(b[field]!=r[field] for field in ('note','midi','source','instrument','dynamic')):
            raise ValueError('Recording metadata changed')
        item={h:r[h] for h in (*KEY,'source','instrument','note','dynamic')}
        item['screened']=int(r['id'] not in excluded)
        item['acquisition']={'00':'both_miss','11':'both_hit','10':'lost','01':'recovered'}[b['stable']+r['stable']]
        for field in ('stable','no_output','wrong_only','any_wrong','any_octave','late_correct','late_n','first_ok_ms'):
            item['base_'+field]=b[field]
            item['new_'+field]=r[field]
        item['first_hit_delta_ms']=round(float(r['first_ok_ms'])-float(b['first_ok_ms']),3) if r['first_ok_ms'] and b['first_ok_ms'] else ''
        pairs.append(item)
        if item['screened']:
            counts[(r['stage'],r['rate'],r['mode'],item['acquisition'])]+=1
    write(a.run/'comparison.csv',pairs)
    for k,n in sorted(counts.items()):
        print(*k,n)
    print('Compared',len(pairs),'of',len(old),'baseline trials, including review cases')


if __name__=='__main__':
    main()
