"""Isolate changes by analysis start, profile, input route and sample rate."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,csv,gzip,re
import numpy as np
def load(path):
    with gzip.open(path/'runs.csv.gz','rt') as h:rs=list(csv.DictReader(h))
    rows={}
    for r in rs:
        key=tuple(r[k] for k in ('id','rate','route','mode','pad'))
        seq=r['early']+r['late']+r['end']
        assert key not in rows
        rows[key]=dict(r,lock='+++' in seq,bad=bool(re.search('[uUdDx]{3}',seq)),empty=not seq.strip('-'),
                       octave=bool(re.search('[uUdD]{3}',seq)),attack='+++' in r['early'])
    assert len(rows)==69390
    return rows
def save(dest,items):
    with dest.open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=items[0],lineterminator='\n')
        w.writeheader()
        w.writerows(items)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('bank',type=Path)
    p.add_argument('--baseline',type=Path)
    a=p.parse_args()
    rows=load(a.bank)
    groups=defaultdict(list)
    starts=defaultdict(list)
    def compare(name,one,two):
        for k,v in [('total','all'),('family',one['family']),('band',one['band']),('review','flagged' if one['review'] else 'screened')]:
            groups[name,k,v].append((one,two))
    if a.baseline:
        prev=load(a.baseline)
        assert prev.keys()==rows.keys()
        for k,r in rows.items():
            assert all(prev[k][n]==r[n] for n in ('upstream','family','band','note','panel','review'))
            compare(r['panel'],prev[k],r)
    else:
        for (key,sr,path,mode,pad),r in rows.items():
            if pad!='0':
                starts[key,sr,path,mode].append(r)
                continue
            if sr=='44100':compare('44.1_to_48',r,rows[key,'48000',path,mode,pad])
            if path=='direct':compare('direct_to_mic',r,rows[key,sr,'mic',mode,pad])
            if path=='mic' and mode=='standard':
                compare('pro_standard_to_pro_strong',r,rows[key,sr,path,'prostrong',pad])
                compare('pro_standard_to_basic_strong',r,rows[key,sr,path,'strong',pad])
            if path=='mic' and mode=='prostrong':
                compare('pro_strong_to_basic_strong',r,rows[key,sr,path,'strong',pad])
        detail=[]
        for key,group in sorted(starts.items()):
            r=rows[key+('0',)]
            q=[r]+group
            assert len(q)==9
            z=dict(id=key[0],rate=key[1],route=key[2],mode=key[3],panel=group[0]['panel'],family=r['family'],band=r['band'])
            t=[float(x['first_ms'])for x in q if x['lock']]
            for name in ('lock','attack','bad','octave','empty'):z[name]=sum(i[name] for i in q)
            z['spread_ms']=round(max(t)-min(t),4) if len(t)>=2 else ''
            detail.append(z)
        assert len(detail)==4615 and len({r['id'] for r in detail})==3247
        save(a.bank/'starts.csv',detail)
        summary=[]
        for panel in ('offset','balanced'):
            for axis in ('total','family','band'):
                for label in (['all'] if axis=='total' else sorted({r[axis] for r in detail})):
                    g=[r for r in detail if r['panel']==panel and (axis=='total' or r[axis]==label)]
                    holds=[r['spread_ms'] for r in g if r['lock']==9]
                    summary.append(dict(panel=panel,axis=axis,value=label,chains=len(g),clips=len({r['id'] for r in g}),
                        always=sum(r['lock']==9 for r in g),sometimes=sum(0<r['lock']<9 for r in g),never=sum(r['lock']==0 for r in g),
                        attack_varies=sum(0<r['attack']<9 for r in g),bad_varies=sum(0<r['bad']<9 for r in g),
                        blank_varies=sum(0<r['empty']<9 for r in g),
                        always_spread_p90=round(float(np.percentile(holds,90)),3) if holds else ''))
        save(a.bank/'start-summary.csv',summary)
    summary=[]
    for (name,axis,label),g in groups.items():
        z=dict(comparison=name,axis=axis,value=label,trials=len(g),clips=len({x['id'] for x,y in g}))
        for field in ('lock','attack','empty','bad','octave'):
            z[field+'_both']=sum(x[field] and y[field] for x,y in g)
            z[field+'_a_only']=sum(x[field] and not y[field] for x,y in g)
            z[field+'_b_only']=sum(y[field] and not x[field] for x,y in g)
        dt=[float(y['first_ms'])-float(x['first_ms']) for x,y in g if x['lock'] and y['lock']]
        for pc in (10,50,90):z['delta_p'+str(pc)]=round(float(np.percentile(dt,pc)),4) if dt else ''
        summary.append(z)
    save(a.bank/('paired-change.csv' if a.baseline else 'pairs.csv'),summary)
if __name__=='__main__':main()
