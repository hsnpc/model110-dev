"""Compare a candidate to the frozen baseline on matched signals and frames."""
import argparse
from pathlib import Path
import numpy as np
from score import read,save,q

def compare(old,new,out):
    base=read(old/'manifest.csv')
    changed=read(new/'manifest.csv')
    totals={}
    for a,b in zip(base,changed,strict=True):
        assert {k:v for k,v in a.items() if k!='stream_sha256'} == {
            k:v for k,v in b.items() if k!='stream_sha256'}
    for a,b in zip(read(old/'trials.csv'),read(new/'trials.csv'),strict=True):
        for k in ('index','seed','mode','strings','path','anchor','rate','amount','group'):
            assert a[k]==b[k]
        for by,g in [('group',a['group']),('scene',a['strings']+'-'+a['path']),
                     ('mode',a['group']+'-'+a['mode'])]:
            for k in ('missing','outside5','outside50','outside5_run','pre_lock','step5',
                     'end_blank','envelope_held5','strict','hold1','hold5','hit','exit',
                     'paired_strict','paired_5','mid_ms','settle_ms'):
                if not (a[k] and b[k]):continue
                totals.setdefault((by,g,k),[]).append((float(a[k]),float(b[k])))
    rows=[]
    for (by,g,name),pairs in totals.items():
        a,b=np.array(pairs).T
        pairs_ms=name.endswith('_ms')
        rows.append(dict(by=by,value=g,metric=name,common=len(a),up=sum(b>a),down=sum(b<a),
            baseline=q(a) if pairs_ms else int(sum(a)),candidate=q(b) if pairs_ms else int(sum(b)),
            median_shift_ms=q(b-a) if pairs_ms else '',p90_shift_ms=q(b-a,.90) if pairs_ms else ''))
    save(out,rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('baseline','candidate','out'):p.add_argument(key,type=Path)
    a=p.parse_args()
    compare(a.baseline,a.candidate,a.out)
