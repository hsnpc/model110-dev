"""Separate absolute-pitch accuracy from short-term motion on the changed readings."""
from pathlib import Path
import argparse
from collections import defaultdict
import numpy as np
import bank18 as b

def stats(rows):
    d={'n':len(rows),'clips':len({r['id'] for r in rows})}
    for v in ['17','18']:
        e=np.abs([float(r['error'+v]) for r in rows])
        d['ok1_'+v]=int(np.sum(e<=1))
        d['ok5_'+v]=int(np.sum(e<=5))
        d['mae_'+v]=round(float(e.mean()),4)
        d['p50_'+v]=round(float(np.median(e)),4)
        d['p90_'+v]=round(float(np.percentile(e,90)),4)
    return d

def review(out):
    rows=b.read(out/'measured.csv')
    groups=defaultdict(list)
    clips=defaultdict(list)
    pairs=defaultdict(list)
    prev=None
    for r in rows:
        key=(r['id'],r['mode'],r['route'],r['rate'])
        if not (r['error17'] and r['error18'] and
                max(abs(float(r['error'+i]))for i in ('17','18'))<50):
            prev=None
            continue
        tick=int(r['sample'])
        clips[key[0]].append(r)
        for label in ['all',r['family']]:
            groups[label].append(r)
        if prev and prev[0]==key and tick-prev[1]=={'44100':1050,'48000':1144}[r['rate']]:
            last=prev[2]
            ref=1200*np.log2(float(r['near160'])/float(last['near160']))
            if abs(ref)<=1:
                pair={'id':r['id']}
                for i in ['17','18']:
                    pair['error'+i]=1200*np.log2(float(r['hz'+i])/float(last['hz'+i]))
                for label in ['all',r['family']]:
                    pairs[label].append(pair)
        prev=(key,tick,r)
    b.save(out/'common.csv',[dict(group=label,**stats(g)) for label,g in sorted(groups.items())])
    b.save(out/'quiet-motion.csv',[dict(group=label,**stats(g)) for label,g in sorted(pairs.items())])
    b.save(out/'common-clips.csv',[dict(id=k,family=g[0]['family'],instrument=g[0]['instrument'],
            note=g[0]['note'],**stats(g)) for k,g in sorted(clips.items())])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    review(p.parse_args().out)
