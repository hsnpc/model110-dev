"""Review paired changes on individual late or early frames."""
from pathlib import Path
import argparse
from collections import Counter

from select_panel import read,save


def compare(out):
    records=[]
    meta={r['job']:r for r in read(out/'inputs.csv')}
    for a,b in zip(read(out/'v016-trials.csv'),read(out/'v017-trials.csv'),strict=True):
        assert (a['job'],a['mode'])==(b['job'],b['mode'])
        m=meta[a['job']]
        for window in ('early','late'):
            mask=m['mask'] if window=='late' and m['mask'] else '.'*len(a[window])
            for i,(x,y,u) in enumerate(zip(a[window],b[window],mask,strict=True)):
                if x==y:continue
                if a['scene']in ('mute','damp') and window=='late':
                    kind='mute'
                elif y in 'Ox' and x not in 'Ox':
                    kind='other_added'
                elif y=='P' and x!='P':
                    kind='prior_added'
                elif x=='+' and y!='+':
                    kind='lost'
                elif x!='+' and y=='+':
                    kind='gained'
                else:
                    kind='other'
                records.append(dict(job=a['job'],mode=a['mode'],scene=a['scene'],family=a['family'],id=a['id'],window=window,
                                    hop=i,prior=x,now=y,mask=u,kind=kind))
    if records:save(out/'frames.csv',records)
    else:(out/'frames.csv').write_text('job,mode,scene,family,id,window,hop,prior,now,mask,kind\n')
    print(Counter((r['kind'],r['scene'])for r in records))
    print(Counter((r['id'],r['kind'])for r in records if r['kind']!='gained'))
    print(Counter(r['id']for r in records if r['kind']=='gained'))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    compare(p.parse_args().out)
