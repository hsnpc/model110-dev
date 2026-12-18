#!/usr/bin/env python3
"""Paired late-window diagnostics on the 657 original recordings."""
from collections import defaultdict
import argparse, csv, gzip
from pathlib import Path

BASE=Path(__file__).resolve().parents[2]/'validation/real'
CODES=('correct','missing','down1','down2','up1','up2','other')
def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))

def write(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def results(root,keep):
    cases=defaultdict(list)
    with gzip.open(root/'frames.csv.gz','rt') as stream:
        for r in csv.DictReader(stream):
            if r['id'] not in keep or not 500<=float(r['ms'])<1000:
                continue
            key=(r['stage'],r['rate'],r['mode'],r['id'])
            cases[key].append((r['sample'],r['status']))
    return cases

def run(out):
    review={r['id'] for r in read(BASE/'review.csv')}
    clips={r['id'] for r in read(BASE/'clips.csv') if float(r['available_ms'])>=1000} - review
    old=results(BASE,clips)
    new=results(out/'real',clips)
    assert set(old)==set(new) and len(old)==8*len(clips)
    rows=[]
    groups=defaultdict(list)
    for k in sorted(old):
        assert [x[0] for x in old[k]]==[x[0] for x in new[k]]
        row=dict(zip(['stage','rate','mode','id'],k))
        row['frames']=len(old[k])
        for tag,data in [('v006',old),('v007',new)]:
            seq=[x[1] for x in data[k]]
            assert set(seq)<=set(CODES)
            row[tag+'_correct']=seq.count('correct')
            row[tag+'_missing']=seq.count('missing')
            row[tag+'_wrong']=len(seq)-seq.count('correct')-seq.count('missing')
            row[tag+'_octave']=sum(x in CODES[2:6] for x in seq)
            row[tag+'_all_correct']=int(len(seq)==seq.count('correct'))
            row[tag+'_any_wrong']=int(row[tag+'_wrong']>0)
            row[tag+'_any_octave']=int(row[tag+'_octave']>0)
        rows.append(row)
        groups[k[:3]].append(row)
    totals=[]
    for k,group in groups.items():
        rec=dict(stage=k[0],rate=k[1],mode=k[2],clips=len(group))
        for name in list(group[0])[4:]:
            rec[name]=sum(r[name] for r in group)
        totals.append(rec)
    write(out/'real/decay-trials.csv',rows)
    write(out/'real/decay.csv',totals)
    print(len(clips),'screened clips with one second of recorded input')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',required=True,type=Path)
    run(ap.parse_args().out)
