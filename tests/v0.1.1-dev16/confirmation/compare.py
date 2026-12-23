"""Pair every measurement on input and guide, retaining trials that never arrived."""
from pathlib import Path
import argparse
import numpy as np
from audit import read,write,settle as p
from freeze import BANK

def run(out):
    def rows(name):
        a,b=[read(out/(name+v+'.csv')) for v in ('15','16')]
        assert len(a)==len(b)
        for x,y in zip(a,b):
            for key in ('key','pcm','guide','label','id','kind','ref','mode','rate','amount','path','phase','delay','next_step','motion'):
                if key in x: assert x[key]==y[key], (name,key,x[key],y[key])
        return list(zip(a,b))

    def group(data,col):
        for val in sorted({x[col] for x,_ in data}):
            yield val, [(x,y) for x,y in data if x[col]==val]

    def total(data,k):return sum(int(x[k]) for x in data)
    def avg(data,k):
        values=[float(x[k]) for x in data if x[k]!='']
        return round(float(np.mean(values)),6) if values else ''
    def pct(data,k,q):
        values=[float(x[k]) for x in data if x[k]!='']
        return round(float(np.percentile(values,q)),6) if values else ''

    summary=[]
    changes=[]
    def panel(name,label,data):
        for v,side in enumerate(zip(*data)):
            common=[p[v] for p in data if all(int(x['eligible_after']) for x in p)]
            timed=[p[v] for p in data if all(int(x['arrived']) for x in p)]
            summary.append(dict(panel=name,group=label,v=v+15,n=len(data),
                **{k:total(side,k) for k in 'arrived eligible_after departed unresolved over5_run terminal3 hold valid'.split()},
                mae=round(sum(float(x['absolute_c']) for x in side)/total(side,'valid'),6) if total(side,'valid') else '',
                both_eligible=len(common),departed_common=total(common,'departed'),
                unresolved_common=total(common,'unresolved'),both_arrived=len(timed),
                median_ms=pct(timed,'arrival_ms',50),p90_ms=pct(timed,'arrival_ms',90)))
        for key in 'arrived eligible_after departed unresolved over5_run terminal3 hold'.split():
            changes.append(dict(panel=name,group=label,metric=key,
               gained=sum(x[key]=='0' and y[key]=='1' for x,y in data),
               lost=sum(x[key]=='1' and y[key]=='0' for x,y in data)))

    jobs=rows('jobs')
    assert len(jobs)==2280
    assert all(x['mixed']==y['mixed'] for x,y in jobs)
    assert sum(int(x['mixed']) for x,y in jobs)==120
    assert all(x['frames']==y['frames'] for x,y in jobs)
    counts=[]
    for name in ['jobs','cold','fixed']:
        for v,data in enumerate(zip(*rows(name))):
            names={'jobs':'frames mixed pitch lock target strobe','cold':'aligned matched lock_change over1',
                   'fixed':'n steps1 steps3'}[name]
            counts.append(dict(panel=name,v=v+15,metric='streams',total=len(data)))
            for k in names.split():
                counts.append(dict(panel=name,v=v+15,metric=k,total=total(data,k)))
    write(out,'diagnostics.csv',counts)
    # This narrower comparison also excludes sets used in older diagnostic tests.
    lookup={r['id']:r['sha256'] for r in read(BANK/'sources.csv')}
    old={lookup[r['id']] for file in ['v0.1.1-dev3/holdout/roster.csv','release18/tails/frozen-sources.csv',
        'motion9/recorded/manifest.csv'] for r in read(p.DEV/'tests'/file)}
    real=rows('recordings')
    rng=np.random.default_rng(160124)
    uncertainty=[]
    for guide,pairs in group(real,'guide'):
        panel(guide,'all',pairs)
        extra=[q for q in pairs if lookup[q[0]['id']] not in old]
        assert len(extra)==1350
        panel(guide,'older sets removed',extra)
        for field in ['departed','unresolved','hold','arrived','eligible_after','over5_run','terminal3']:
            deltas=np.array([sum(int(y[field])-int(x[field]) for x,y in cluster) for _,cluster in group(pairs,'id')])
            assert len(deltas)==48
            samples=rng.choice(deltas,(20000,len(deltas))).sum(axis=1)
            uncertainty.append(dict(panel=guide,metric=field,delta=sum(deltas),decreases=sum(deltas<0),
                increases=sum(deltas>0),low=np.percentile(samples,2.5),high=np.percentile(samples,97.5),
                leave_one_out_min=sum(deltas)-max(deltas),leave_one_out_max=sum(deltas)-min(deltas)))
        for k in ['family','path','amount','mode']:
            for label,data in group(pairs,k):panel(guide,label,data)
    syn=rows('synthetic')
    panel('synthetic','all',syn)
    timings=[]
    for k in ['kind','motion','delay','mode','amount']:
        for label,data in group(syn,k):
            panel('synthetic',label,data)
    for label,data in [('all',syn),*group(syn,'kind'),*group(syn,'motion'),*group(syn,'delay')]:
        for v,side in enumerate(zip(*data)):
            row=dict(group=label,v=v+15,n=len(side))
            for metric in ['first_ms','half_ms','max_over']:
                common=[p[v] for p in data if all(x[metric]!='' for x in p)]
                row[metric+'_supported']=sum(x[metric]!='' for x in side)
                row[metric+'_common']=len(common)
                row[metric+'_median']=pct(common,metric,50)
                row[metric+'_p90']=pct(common,metric,90)
            for k in ['in900','in1200','valid900','valid1200']:row[k]=total(side,k)
            timings.append(row)
    diff=[]
    for phase,data in group(rows('paired'),'phase'):
        for v,side in enumerate(zip(*data)):
            n=total(side,'n')
            diff.append(dict(phase=phase,v=v+15,pairs=len(side),supported=n,
                common_mae=round(sum(float(x['common_abs']) for x in side)/n,7),
                response_mae=round(sum(float(x['response_abs']) for x in side)/n,7)))
    write(out,'summary.csv',summary)
    write(out,'transitions.csv',changes)
    write(out,'timing.csv',timings)
    write(out,'uncertainty.csv',uncertainty)
    write(out,'differential.csv',diff)
    write(out,'changed.csv',[y for x,y in jobs if x['stream']!=y['stream']])
    for r in summary:
        if r['group']=='all': print(r)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    run(parser.parse_args().out)
