"""Audit every frame in the 2,640-trial historical beat panel and compare all strobe scores."""
import gzip, sys, json
from pathlib import Path
from collections import Counter
import numpy as np
from legacy import ROOT, read, save, digest, file_hash

def compare(work,out,arms):
    expected=ROOT/'validation/v0.1.1-dev12/safety'
    frozen=next(r for r in read(expected/'inventory.csv')if r['panel']=='beats')
    hashes={q['table']:q for q in read(expected/'beat-tables.csv')}
    prior=ROOT/"validation/v0.1.1-dev14/safety/beats"
    published={x["arm"]:x for x in read(prior/"identity.csv")}
    reference={(x["arm"],x["table"]):x["sha256"] for x in read(prior/"tables.csv")}
    sources={}
    inventory=[]
    tables=[]
    nominal=dict(none=.91,begin=.61,middle=.76,stop=.91)
    trial_edits=[]
    changes=[]
    summaries=[]
    frames=[]
    for tag in arms:
        base=work/tag/'beats'
        m=read(base/'manifest.csv')
        assert len(m)==2640 and sum(int(q['frames'])for q in m)==207120
        core=json.loads((base/'identity.json').read_text())['core']
        inputs=digest(q['pcm_sha256']for q in m)
        streams=digest(q['stream_sha256']for q in m)
        assert inputs==frozen['inputs']
        assert core==file_hash(work/tag/'core.a')
        if tag in published:
            assert streams==published[tag]['streams'] and core==published[tag]['core']
        sources[tag]=m
        a=np.frombuffer(gzip.open(base/'frames.f64.gz','rb').read(),dtype='<f8').reshape(-1,30)
        frames.append(a)
        assert np.isfinite(a).all() and len(a)==207120
        inventory.append(dict(arm=tag,trials=len(m),frames=len(a),inputs=inputs,streams=streams,core=core))
        for name in hashes:
            table=read(base/name)
            code=file_hash(base/name)
            if tag in published:assert code==reference[tag,name]
            prev=read(work/'dev13'/'beats'/name)
            changed=sum(x!=y for x,y in zip(table,prev,strict=True))
            tables.append(dict(arm=tag,table=name,rows=len(table),sha256=code,different_vs_dev13=changed))
            if name=='trials.csv':
                for x,y in zip(prev,table,strict=True):
                    for k,v in x.items():
                        if v!=y[k]:
                            trial_edits.append(dict(arm=tag,index=x['index'],path=x['path'],mode=x['mode'],
                                field=k,dev13=v,value=y[k]))
            if name=='summary.csv':
                save(out/(tag+'-summary.csv'),table)
            if name=='strobe-summary.csv':
                save(out/(tag+'-strobe.csv'),table)
        for shape in ('fixed','all','reverse','other'):
            for window in ('full','anchor','tail'):
                z=Counter()
                i=0
                peak=0.
                for row in m:
                    n=int(row['frames'])
                    block=a[i:i+n]
                    i+=n
                    if int(row['strings'])<2:continue
                    if (row['path'] if row['path']in ('fixed','all','reverse')else 'other')!=shape:continue
                    t=(block[:,0]-int(row['lead_samples']))/int(row['rate'])
                    mask={'full':(t>=.61)&(t<=1.51),'anchor':abs(t-nominal[row['anchor']])<=.048,'tail':(t>=1.01)&(t<=1.51)}[window]
                    valid=block[:,1]==1
                    adjacent=valid[1:]&valid[:-1]&mask[1:]&mask[:-1]
                    step=abs(np.diff(1200*np.log2(np.maximum(1.,block[:,2])/float(row['hz']))))[adjacent]
                    peak=max(peak,max(step,default=0.))
                    z.update(dict(trials=1,scheduled=mask.sum(),missing=(mask&~valid).sum(),pairs=len(step),
                        step005=sum(step>.05),step01=sum(step>.1),step025=sum(step>.25),
                        step1=sum(step>1),step5=sum(step>5),variation=sum(step)))
                summaries.append(dict(arm=tag,shape=shape,window=window,peak=peak,**z))
        print('Verified',tag,len(m),'streams',flush=True)
    prior=frames[arms.index('dev13')]
    for inv,a in zip(inventory,frames):
        tag=inv['arm']
        flags=a!=prior
        inv.update(vs13_streams=sum(x['stream_sha256']!=y['stream_sha256']
            for x,y in zip(sources[tag],sources['dev13'],strict=True)),
            vs13_pitch=int(flags[:,2].sum()),vs13_nonpitch=int(np.delete(flags,2,axis=1).any(1).sum()),
            vs13_harmonics=int(flags[:,6:].any(1).sum()))
        pos=0
        for r,orig in zip(sources[tag],sources['dev13'],strict=True):
            assert all(r[k]==orig[k]for k in r if k!='stream_sha256')
            n=int(r['frames'])
            indices=np.flatnonzero(flags[pos:pos+n].any(1))
            assert bool(len(indices))==(r['stream_sha256']!=orig['stream_sha256'])
            for i in indices:
                q=pos+i
                changes.append(dict(arm=tag,index=r['index'],mode=r['mode'],path=r['path'],strings=r['strings'],
                     frame=i,time=(a[q,0]-int(r['lead_samples']))/int(r['rate']),hz=r['hz'],dev13_hz=prior[q,2],
                     observed_hz=a[q,2],nonpitch=int(np.delete(flags[q],2).any())))
            pos+=n
        print(tag,inv['vs13_streams'],inv['vs13_pitch'],inv['vs13_nonpitch'])
    for name,data in [('trial-edits',trial_edits),('identity',inventory),('tables',tables),('steps',summaries),('changes',changes)]:
        if data: save(out/(name+'.csv'),data)

if __name__=='__main__':compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
