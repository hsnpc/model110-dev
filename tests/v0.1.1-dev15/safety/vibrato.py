"""Measure amplitude and phase of held vibrato and residual steps as vibrato tapers."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from collections import defaultdict
from statistics import median
import numpy as np
import os,sys,io
from legacy import read,save,file_hash
from mirror import settle
import scenes


def replay(q,exe,known,core):
    wave,t,trajectory,_=scenes.render(q)
    assert trajectory.shape[0]==1
    frequency=(2.2,4.6,5.2,6.3)[q['index']%4]
    omega=2*np.pi*frequency
    result=[]
    for mode,pcm,digest,a in settle.c.traces(exe,wave,q['rate'],q['ref']):
        expected=known[q['index'],q['shape'],mode]
        assert expected['sha']==digest and expected['pcm']==pcm
        x=(a[:,0]-q['lead'])/q['rate']
        y=1200*np.log2(np.maximum(a[:,2],1.)/q['hz'])
        valid=a[:,1]==1
        target=np.interp(x,t,trajectory[0])
        err=y-target
        label=a[:,3]
        # Final steady cycles after programmed travel and initial response.
        for section,lo,hi in [('handoff',.620,1.013),('steady',1.02,2.10)]:
            scheduled=(x>=lo)&(x<hi)
            voiced=scheduled&valid
            pair=voiced[:-1]&voiced[1:]
            delta=np.diff(err)
            same=pair&(label[:-1]==label[1:])
            steps=np.diff(y)
            triple=same[:-1]&same[1:]
            opposed=triple&(steps[1:]*steps[:-1]<0)
            out=dict(index=q['index'],shape=q['shape'],mode=mode,section=section,frequency=frequency,
                     hz=q['hz'],rate=q['rate'],ref=q['ref'],pcm=pcm,stream=digest,core=core,
                     scheduled=int(scheduled.sum()),voiced=int(voiced.sum()),pairs=int(pair.sum()),
                     triples=int(triple.sum()),absolute=float(np.abs(err[voiced]).sum()),
                     variation=float(np.abs(delta[pair]).sum()))
            for c in [1,3,5]:
                out['residual'+str(c)]=int((abs(delta[pair])>c).sum())
                out['excursion'+str(c)]=int((opposed&(abs(steps[1:])>c)&(abs(steps[:-1])>c)).sum())
            amplitude=lag=error=''
            if section=='steady' and q['shape']=='vibrato' and voiced.sum()>=24:
                angle=omega*x[voiced]+q['phase']
                basis=np.column_stack((np.sin(angle),np.cos(angle),np.ones(len(angle))))
                s,c,b=np.linalg.lstsq(basis,y[voiced],rcond=None)[0]
                amplitude=float(np.hypot(s,c))
                lag=float(-1000*np.arctan2(c,s)/omega)
                error=float(np.mean(abs(basis@np.array((s,c,b))-y[voiced])))
                src=np.linalg.lstsq(basis,target[voiced],rcond=None)[0]
                assert abs(np.hypot(*src[:2])-14)<.001
            out.update(amplitude=amplitude,lag_ms=lag,fit_mae=error)
            result.append(out)
    return result


def run(dst,base,arm,app,lib):
    known={(int(r['index']),r['shape'],r['mode']):r for r in read(base/arm/'expanded.csv')if r['window']=='full'}
    src=[q for q in scenes.inputs() if q['shape']in ('vibrato','release')]
    assert len(src)==96
    core=file_hash(lib)
    with TemporaryDirectory()as temp,ThreadPoolExecutor(int(os.environ.get('JOBS',2)))as pool:
        exe=settle.c.driver(app,lib,Path(temp))
        records=[r for group in pool.map(lambda q:replay(q,exe,known,core),src)for r in group]
    assert len(records)==576
    save(dst/(arm+'.csv'),records)
    print(arm,'288 vibrato and release stream hashes confirmed')


def gather(rows):
    groups=defaultdict(list)
    for r in rows:
        for axis in ('all','mode','frequency'):
            groups[r['shape'],r['section'],axis,r.get(axis,'all')].append(r)
    for (shape,section,axis,value),group in groups.items():
        item=dict(shape=shape,section=section,axis=axis,value=value,count=len(group))
        for field in list(group[0])[list(group[0]).index('scheduled'):list(group[0]).index('amplitude')]:
            cast=float if field in ('variation','absolute')else int
            item[field]=sum(cast(r[field]) for r in group)
        item['mae']=item['absolute']/item['voiced'] if item['voiced'] else ''
        fits=[r for r in group if r['amplitude']]
        item['supported']=len(fits)
        for name in ('amplitude','lag_ms','fit_mae'):
            values=[float(r[name])for r in fits]
            item['median_'+name]=median(values)if values else ''
            item['mean_'+name]=float(np.mean(values))if values else ''
            item['mean_abs_'+name]=float(np.mean([abs(v-(14 if name=='amplitude' else 0))for v in values]))if values else ''
        yield item


def score(folder,arms):
    data={v:read(folder/(v+'.csv')) for v in arms}
    stats=[dict(arm=v,**r)for v in arms for r in gather(data[v])]
    save(folder/'summary.csv',stats)
    deltas=[]
    for base in arms[:2]:
        for tag in arms:
            if base==tag:continue
            for a,b in zip(data[base],data[tag],strict=True):
                assert all(a[k]==b[k]for k in ('index','shape','mode','section','pcm','scheduled'))
                if a['stream']==b['stream']:continue
                delta={k:float(b[k])-float(a[k]) if a[k]and b[k] else '' for k in list(a)[list(a).index('voiced'):]}
                deltas.append(dict(base=base,arm=tag,**{k:a[k]for k in ('index','hz','shape','mode','section')},**delta))
    if deltas:save(folder/'deltas.csv',deltas)


if __name__=='__main__':
    if sys.argv[1]=='score':score(Path(sys.argv[2]),sys.argv[3:])
    else:run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]),Path(sys.argv[5]))
