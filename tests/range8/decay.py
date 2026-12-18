#!/usr/bin/env python3
"""Compare v0.0.7 and v0.0.8 between 500 ms and 1000 ms."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'release'))
from decay import BASE, results, CODES, read, write

def run(out):
    previous=BASE.parent/'v007/real'
    review={r['id'] for r in read(previous/'review.csv')}
    assert review=={r['id'] for r in read(out/'real/review.csv')}
    clips={r['id'] for r in read(BASE/'clips.csv') if float(r['available_ms'])>=1000} - review
    old=results(previous,clips)
    new=results(out/'real',clips)
    assert set(old)==set(new) and len(old)==8*len(clips)
    rows=[]
    groups=defaultdict(list)
    for k in sorted(old):
        assert [x[0] for x in old[k]]==[x[0] for x in new[k]]
        row=dict(zip(['stage','rate','mode','id'],k))
        row['frames']=len(old[k])
        for tag,data in [('v007',old),('v008',new)]:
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
