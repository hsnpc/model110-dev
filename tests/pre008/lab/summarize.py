#!/usr/bin/env python3
"""Pair every source-copy or candidate trace with the v0.0.7 reference."""
from replay import HERE,read,save,sha
import argparse,json,statistics
from pathlib import Path
from collections import defaultdict

def index(path,tag):
    path=Path(path)
    run=json.loads((path/'run.json').read_text())
    assert sha(path/'plan.csv')==run['plan']
    file=path/(tag+'.csv')
    assert sha(file)==run['runs'][tag]['results']
    data={(r['case'],r['mode']):r for r in read(file)}
    assert len(data)==run['trials_per_run']
    return data

def summarize(a):
    stock=index(a.base,'stock')
    meta=json.loads((a.run/'run.json').read_text())
    labels=list(meta['runs'])
    assert sha(a.base/'plan.csv')==meta['plan']
    summary=[]
    for tag in labels:
        cur=index(a.run,tag)
        assert stock.keys()==cur.keys()
        groups=defaultdict(list)
        for key,b in stock.items():
            r=cur[key]
            assert all(r[k]==b[k] for k in ('panel','rate','id','note','shift','delay_ms','a4'))
            cats=[b['panel']]
            if b['panel']=='alignment':
                cats+=[b['note']+'_'+b['rate']]
            elif b['panel']=='native':
                if b['instrument'] in ['WaterGlass','ElectricGuitar','ViolinArco','Harp','Marimba','Glockenspiel']:
                    cats+=[b['instrument']]
            for group in cats:groups[group,r['mode']].append((b,r))
        for (group,mode),pairs in sorted(groups.items()):
            rec=dict(variant=tag,panel=group,mode=mode,n=len(pairs))
            for col in ('stable','clean','no_output','any_wrong','bad3','held3','late_held3','octave','oct3','late_full'):
                rec[col]=sum(int(r[col]) for b,r in pairs)
                rec[col+'_added']=sum(r[col]>b[col] for b,r in pairs)
                rec[col+'_removed']=sum(r[col]<b[col] for b,r in pairs)
            shared=[float(r['first_hit_ms'])-float(b['first_hit_ms']) for b,r in pairs if b['stable']==r['stable']=='1']
            rec.update(common=len(shared),delay_change_ms=round(statistics.median(shared),3) if shared else '',
                       slower40=sum(d>=40 for d in shared),faster40=sum(d<=-40 for d in shared))
            summary.append(rec)
    save(a.run/'summary.csv',summary)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=HERE/'baseline')
    p.add_argument('--run',type=Path,required=True)
    summarize(p.parse_args())
