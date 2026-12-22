"""Compare two candidate captures at the same stream keys and callback indices."""
import argparse
from pathlib import Path

import numpy as np

from trials import read, save, sha


def manifest(rows):
    return sha(''.join('\t'.join(str(r[k]) for k in ('key','mode','path','raw'))+'\n' for r in rows).encode())


def streams(folder,historical):
    rows=read(folder/'streams.csv')
    if historical:
        for r in rows:
            r['raw']=r.pop('raw_sha')
    return rows


def compare(first,final,out):
    out.mkdir(parents=True,exist_ok=True)
    summary,changes,streams_changed=[],[],[]
    for name,n in [('old',2646),('baseline',384),('confirm',384)]:
        folders=[root/name/'dev4' for root in (first,final)]
        assert (folders[0]/'plan.csv').read_bytes()==(folders[1]/'plan.csv').read_bytes()
        builds=[read(p/'build.csv')[0] for p in folders]
        assert builds[0]['generator']==builds[1]['generator']
        old,cur=[streams(p,name=='old') for p in folders]
        assert len(old)==len(cur)==n
        group='historical' if name=='old' else name
        row=dict(panel=group,streams=n,first_core=builds[0]['core'],final_core=builds[1]['core'],
                 first_digest=manifest(old),final_digest=manifest(cur),callbacks=0,
                 streams_changed=0,pitch_changed=0,tracked_changed=0,target_changed=0,rms_changed=0)
        with np.load(folders[0]/'traces.npz') as prev,np.load(folders[1]/'traces.npz') as now:
            assert set(prev)==set(now) and len(now)==n
            for a,b in zip(old,cur,strict=True):
                raw1,raw2=a.pop('raw'),b.pop('raw')
                assert a==b
                key='_'.join(a[k] for k in ('key','mode','path'))
                x,y=prev[key],now[key]
                assert len(x[0])==int(a['frames'])
                row['callbacks']+=len(x[0])
                diff=~((x==y)|(np.isnan(x)&np.isnan(y)))
                labels = [0,3,4,5,6,8,9] if name=='old' else [0,3,4,5,6,7]
                assert not np.any(diff[labels])
                if raw1==raw2:
                    assert not np.any(diff)
                    continue
                metadata={k:a[k] for k in ('key','mode','path')}
                streams_changed.append(dict(panel=group,**metadata,first=raw1,final=raw2))
                row['streams_changed']+=1
                row['pitch_changed']+=int(diff[1].sum())
                row['target_changed']+=int(diff[2].sum())
                row['tracked_changed']+=int((np.isfinite(x[1])!=np.isfinite(y[1])).sum())
                row['rms_changed']+=int(diff[7 if name=='old' else 9].sum())
                for i in np.flatnonzero(diff.any(axis=0)):
                    changes.append(dict(panel=group,**metadata,frame=i,at_ms=x[0,i]*1000,
                        first=x[1,i],final=y[1,i],target_first=x[2,i],target_final=y[2,i]))
        summary.append(row)
        print(group,row['streams_changed'],'changed streams and',row['pitch_changed'],'changed pitch callbacks')
    save(out/'freeze.csv',summary)
    for rows,file in [(streams_changed,'freeze-streams.csv'),(changes,'freeze-callbacks.csv')]:
        if rows:
            save(out/file,rows)
        else:
            (out/file).unlink(missing_ok=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('first','final','out'):
        p.add_argument('--'+name,type=Path,required=True)
    compare(**vars(p.parse_args()))
