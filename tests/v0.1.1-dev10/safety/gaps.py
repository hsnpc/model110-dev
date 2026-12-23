"""Alternate reversal gaps on 24 source files chosen without looking at engine output."""
import sys
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import tempfile
import io
import csv
import numpy as np
from probe import D,c,player,read,save,score,sha

def select(audio):
    dig={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    catalog=read(audio/'catalog.csv')
    def source_set(paths):
        return {dig[r['id']] for p in paths for r in read(D/'validation'/p) if r['id'] in dig}
    blocked=source_set(['v0.1.1-dev7/real/cases.csv','v0.1.1-dev7/transfer/plans.csv',
      'v0.1.1-dev2/reversals/plan.csv','v0.1.1-dev2/reversals/confirm/plan.csv'])
    older=source_set(['v0.1.1-dev1/travel/plan.csv','v0.1.1-dev3/holdout/plan.csv'])
    rows=[]
    for i,f in enumerate(sorted({r['family'] for r in catalog})):
        pool=[r for r in catalog if r['family']==f and float(r['available_ms'])>=1160 and not r['review']
            and abs(float(r['ref_delta_c']))<30]
        counts=Counter()
        for j in range(3):
            def merit(r):
                return (dig[r['id']] in older,counts[r['instrument']],counts[r['band']],sha(('gaps8/'+r['id']).encode()))
            z=min((r for r in pool if dig[r['id']] not in blocked),key=merit)
            counts[z['instrument']]+=1
            counts[z['band']]+=1
            sig=dig[z['id']]
            blocked.add(sig)
            row=dict(id=z['id'],family=f,instrument=z['instrument'],upstream=sig,earlier=int(sig in older),
                 split='diagnostic8',ref=(390.,415.,432.,437.6,440.,442.,463.3,490.)[(i+3*j)%8],
                 rate=(44100,48000)[(i+j)%2],off=(-13.9,11.6,-23.1,8.7,25.6,-7.2,18.3,-17.3)[(i+j*5)%8],
                 midi=int(z['midi']),band=z['band'],size=(10.,20.,30.)[(i+j)%3],notch=.35,
                 gap=(.033,.091,.173)[j],length=(.137,.193,.269)[(i+2*j)%3],shift=(i*7+5*j)%27)
            rows.append(row)
    assert len({r['upstream'] for r in rows})==len(rows)==24
    return rows,{r['id']:r for r in catalog}

def capture(r,z,paths,audio,exe,version,work):
    rate=r['rate']
    grid=r['ref']*np.exp2((r['midi']-69)/12+r['off']/1200)
    waves,lead,st,spec=c.render(r,z,audio)
    states={};rows=[]
    name=r['id']+'.npz'
    previous=None
    if version=='dev10':
        with np.load(work/'dev9'/name) as ref:previous=dict(ref)
    with tempfile.TemporaryDirectory() as temp:
        for align in [(r['shift']+shift)%27 for shift in (0,9,18)]:
            pad=round({44100:1050,48000:1144}[rate]*align/27)
            jobs=[];meta=[]
            for path,sign in [('control',0),('late',-1),('late',1)]:
                blob=bytes(pad*4)+waves[path,sign][0].tobytes()
                pcm=sha(blob)
                f=Path(temp)/str(sign)
                f.write_bytes(blob)
                for mode in c.MODES:
                    jobs.append(f"{rate} {r['ref']} {mode} mic\t{f}\n")
                    meta.append((mode,path,sign,pcm))
            raw=subprocess.check_output([exe],input=''.join(jobs).encode()).strip().split(b'\n\n')
            for (mode,path,sign,pcm),block in zip(meta,raw,strict=True):
                a=np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1)
                key=f'{align}_{mode}_{sign}'
                dry=f'{align}_{mode}_0'
                states[key]=a
                if previous is not None:np.testing.assert_array_equal(a[:,[0,1,3,4,5]],previous[key][:,[0,1,3,4,5]])
                base=dict(id=r['id'],family=r['family'],mode=mode,align=align,pad=pad,sign=sign,gap=r['gap'],
                    length=r['length'],size=r['size'],pcm=pcm,stream=sha(block))
                if not sign:
                    rows.append(dict(base,guide='dry'))
                    continue
                b=(previous if previous is not None else states)[dry]
                def values(q):return (q[:,0]-pad)/rate-lead,np.where(q[:,1]==1,1200*np.log2(np.maximum(q[:,2],.01)/grid),np.nan)
                t,y=values(a)
                u,original=values(b)
                _,tx,delta,clock=waves[path,sign]
                offset=np.interp(t,tx,delta)
                src=np.interp(t,tx,clock)
                src=np.where(abs(src-t)<1e-8,t,src)
                ctl=np.interp(src,u,np.where(abs(original)<=50,original,np.nan),left=np.nan,right=np.nan)
                guide=np.interp(src,st,spec,left=np.nan,right=np.nan)
                end=paths[-1]
                watch=(t>=paths[-2])&(t<end)
                for tag,g in [('control',ctl),('spectrum',guide)]:
                    result=score(path,sign*r['size'],t,y,offset,g)
                    ok=np.isfinite(g)&(abs(g)<=50)&(abs(y-offset)<=50)
                    err=abs(y-g-offset)[ok&watch]
                    row=dict(base,guide=tag,moving_n=len(err),moving_over5=int((err>5).sum()),moving_abs=sum(err))
                    for k in ('early_pairs','early_bad','arrival','ms','lost','all_legs','strict','hold5','final3','blank','wrong'):
                        row[k]=result[k]
                    rows.append(row)
    np.savez(work/version/name,**states)
    return rows

def run(app,core,version,audio,work,out):
    target=work/version
    target.mkdir(exist_ok=True,parents=True)
    out.mkdir(exist_ok=True,parents=True)
    plans,bank=select(audio)
    plans_file=out/'plans.csv'
    if version=='dev9':save(plans_file,plans)
    else:assert read(plans_file)==[{k:str(v) for k,v in r.items()} for r in plans]
    exe=player(app,core,target)
    # Group by shared reversal shape to avoid cross-thread schedule writes.
    results=[]
    for gap,length in sorted({(r['gap'],r['length']) for r in plans}):
        path=(.12,.325,.325+gap,.325+gap+length)
        assert path[-1]<.78
        c.CURVES['late']=(path,(0,-1,-1,1))
        jobs=[r for r in plans if r['gap']==gap and r['length']==length]
        def play(r):return capture(r,bank[r['id']],path,audio,exe,version,work)
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            for z in pool.map(play,jobs):results.extend(z)
    dry=[r for r in results if r['guide']=='dry']
    data=[r for r in results if r['guide']!='dry']
    assert len(dry)==216 and len(data)==864
    for label,rows in [('dry',dry),('turns',data)]:
        if version=='dev10':
            changes=[]
            for a,b in zip(read(out/('dev9-'+label+'.csv')), rows, strict=True):
                assert all(a[k]==str(b[k]) for k in list(a)[:10]+['guide'])
                if a['stream']!=b['stream']:
                    changes.append({k:b[k] for k in list(a)[:10]+['guide']}|
                        {k+'_'+v:q[k] for v,q in [('dev9',a),('dev10',b)] for k in list(a)[10:] if k!='guide'})
            if changes:save(out/(label+'-changes.csv'),changes)
            print(label,'hash differences',len(changes))
        save(out/(version+'-'+label+'.csv'),rows)
    summaries=[]
    for group in ('all','gap','family','mode'):
        for value in (['all'] if group=='all' else sorted(set(r[group] for r in data))):
            for name in ('control','spectrum'):
                g=[r for r in data if r['guide']==name and (group=='all' or r[group]==value)]
                stat=dict(by=group,value=value,guide=name,cases=len(g))
                for k in list(g[0])[list(g[0]).index('moving_n'):]:
                    vals=[r[k] for r in g if r[k]!='']
                    stat[k]=(float(np.median(vals)) if vals else '') if k=='ms' else sum(vals)
                summaries.append(stat)
                if group=='all':print(stat)
    save(out/(version+'-summary.csv'),summaries)
if __name__=='__main__':
    a,b,v,catalog,t,p=sys.argv[1:]
    run(Path(a),Path(b),v,Path(catalog),Path(t),Path(p))
