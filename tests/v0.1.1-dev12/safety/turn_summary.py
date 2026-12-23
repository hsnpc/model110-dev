"""Score mirrored turns by common response, and retain single-voice measurements separately."""
import sys
from pathlib import Path
from collections import defaultdict
from legacy import read,save
MAG=(.25,1.,2.,5.)
def grouped(rows):
    index=defaultdict(list)
    for q in rows:index[int(q['index']),q['shape'],float(q['amount'])].append(q)
    return index

def totals(folder,arms):
    summary=[]
    ref=read(folder/'dev10.csv')
    assert len(ref)==136
    for tag in arms:
        rows=read(folder/(tag+'.csv'))
        for a,b in zip(ref,rows,strict=True):
            assert all(a[k]==b[k] for k in ('index','shape','amount','start','pcm','n'))
        idx=grouped(read(folder/(tag+'-frames.csv')))
        samples={int(q['index']) for q in rows}
        assert len(samples)==8 and len(idx)==136
        for j in samples:
            assert len({r['prefix']for r in rows if int(r['index'])==j})==1
        for r in rows:
            trace=idx[int(r['index']),r['shape'],float(r['amount'])]
            assert len(trace)==int(r['n']) and sum(not q['pitch']for q in trace)==int(r['missing'])
        for shape in ('one','all'):
            for value in (None,*MAG):
                keys=[(j,a) for j in sorted(samples) for a in MAG if value in (None,a)]
                for lo,hi in ((0,.1),(.1,.24),(.24,.45)):
                    q=dict(arm=tag,shape=shape,amount=value or 'pooled',from_ms=int(lo*1000),to_ms=int(hi*1000),
                           matched=0,requested=0,opposite=0,guide_sum=0.,observed_sum=0.,absolute_error=0.,over1=0,over5=0)
                    for j,a in keys:
                        for up,dn in zip(idx[j,shape,a],idx[j,shape,-a],strict=True):
                            assert up['time']==dn['time']
                            ti=float(up['time'])
                            if not lo<=ti<hi:continue
                            q['requested']+=1
                            if not up['pitch'] or not dn['pitch']:continue
                            q['matched']+=1
                            target=min(1.,ti/.075)*a
                            actual=(float(up['pitch'])-float(dn['pitch']))/2
                            q['observed_sum']+=actual
                            q['guide_sum']+=target
                            q['opposite']+=int(actual<0.)
                            q['absolute_error']+=abs(actual-target)
                            q['over1']+=int(abs(actual-target)>1.)
                            q['over5']+=int(abs(actual-target)>5.)
                    q['mean_response']=q['observed_sum']/q['matched'] if q['matched'] else ''
                    q['mae']=q['absolute_error']/q['matched'] if q['matched'] else ''
                    if shape=='one':
                        for k in ('mae','over1','over5','absolute_error'):q[k]=''
                    summary.append(q)
    return summary

if __name__=='__main__':
    folder=Path(sys.argv[1])
    rows=totals(folder,sys.argv[2:])
    save(folder/'summary.csv',rows)
    for r in rows:
        if r['amount']=='pooled':print(*(r[k] for k in 'arm shape from_ms matched requested mean_response mae opposite'.split()))
