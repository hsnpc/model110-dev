#!/usr/bin/env python3
"""Paired acquisition and native pitch continuity. Works from saved results."""
import argparse
import csv
from collections import defaultdict
import gzip
from pathlib import Path
from statistics import median

from prepare import write
from summarize import read, groups


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True,help='Summarized run with both modes')
    args=p.parse_args()
    skip={r['id'] for r in read(args.run/'review.csv')}
    rows=[r for r in read(args.run/'trials.csv') if r['id'] not in skip]
    frames=defaultdict(list)
    with gzip.open(args.run/'frames.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['id'] in skip or not 200<=float(r['ms'])<500:
                continue
            k=(r['stage'],r['rate'],r['id'],r['mode'])
            frames[k].append(r)
    grouped=defaultdict(list)
    paired=defaultdict(dict)
    evidence=[]
    for r in rows:
        k=(r['stage'],r['rate'],r['id'],r['mode'])
        late=frames[k]
        assert len(late)==int(r['late_n']) and late
        uninterrupted=all(f['status']=='correct' for f in late)
        assert uninterrupted==(int(r['late_correct'])==len(late))
        values=[float(f['cents_from_nominal']) for f in late] if uninterrupted else []
        span=round(max(values)-min(values),4) if values else ''
        step=round(max(abs(a-b) for a,b in zip(values,values[1:])),4) if len(values)>1 else ''
        evidence.append(dict(zip(('stage','rate','id','mode'),k),note=r['note'],
                        complete_200_500=int(uninterrupted),span_c=span,max_step_c=step))
        for group in groups(r):
            prefix=k[:2]+(group,)
            grouped[prefix+(r['mode'],)].append(evidence[-1])
            paired[prefix+(r['id'],)][r['mode']]=r['stable']
    write(args.run/'continuity-trials.csv',evidence)
    counts=defaultdict(lambda:dict(both=0,standard_only=0,strong_only=0,neither=0))
    for key,pair in paired.items():
        flag=pair['standard']+pair['strong']
        counts[key[:-1]][{'11':'both','10':'standard_only','01':'strong_only','00':'neither'}[flag]]+=1
    write(args.run/'paired.csv',[dict(stage=k[0],rate=k[1],group=k[2],**v)
                                 for k,v in sorted(counts.items())])
    stats=[]
    for (stage,rate,group,mode),items in sorted(grouped.items()):
        valid=[r for r in items if r['complete_200_500']]
        def mid(field):
            values=[x[field] for x in valid if x[field]!='']
            return round(median(values),4) if values else ''
        stats.append(dict(stage=stage,rate=rate,group=group,mode=mode,
              n=len(items),complete_200_500=len(valid),pct=round(100*len(valid)/len(items),2),
              median_span_c=mid('span_c'),median_max_step_c=mid('max_step_c')))
    write(args.run/'continuity.csv',stats)


if __name__=='__main__':
    main()
