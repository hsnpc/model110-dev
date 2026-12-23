"""Count edited callbacks and threshold crossings directly against both references."""
from pathlib import Path
import sys,gzip
import numpy as np
from legacy import read,save

def compare(work,dest,arms):
    cases={}
    for arm in arms:
        f=work/arm/'beats'
        m=read(f/'manifest.csv')
        frames=np.frombuffer(gzip.open(f/'frames.f64.gz','rb').read(),dtype='<f8').reshape(-1,30)
        cases[arm]=(m,np.split(frames,np.cumsum([int(r['frames'])for r in m])[:-1]))
    records=[]
    for base in arms[:2]:
        for candidate in arms:
            if candidate==base:continue
            m,a=cases[base]
            q,b=cases[candidate]
            for r,ref,test,meta in zip(m,a,b,q,strict=True):
                if r['stream_sha256']==meta['stream_sha256']:
                    np.testing.assert_array_equal(ref,test)
                    continue
                assert ref.shape==test.shape
                t=(ref[:,0]-int(r['lead_samples']))/int(r['rate'])
                pitch=lambda z:1200*np.log2(np.maximum(1.,z[:,2])/float(r['hz']))
                step=lambda z:abs(np.diff(pitch(z)))
                mask=(t>=1.01)&(t<=1.51)
                ctr=(ref[:,1]==1)&(test[:,1]==1)&mask
                valid=ctr[:-1]&ctr[1:]
                row=dict(baseline=base,arm=candidate,index=r['index'],mode=r['mode'],strings=r['strings'],
                         path=r['path'],hz=r['hz'],tracked_change=sum(ref[:,1]!=test[:,1]),
                         pitch_change=sum(ref[:,2]!=test[:,2]),harmonic_change=sum((ref[:,6:]!=test[:,6:]).any(axis=1)),
                         other_change=sum(np.delete(ref!=test,2,axis=1).any(axis=1)),tail_pairs=sum(valid))
                for k,cut in [('01',.1),('1',1.),('5',5.)]:
                    x=step(ref)[valid]>cut
                    y=step(test)[valid]>cut
                    row['added'+k]=sum(y&~x)
                    row['removed'+k]=sum(x&~y)
                records.append(row)
    save(dest/'direct.csv',records)
if __name__=='__main__':compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
