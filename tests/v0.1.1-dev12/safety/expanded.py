"""Preserve grouped channels and every changed trial from the legacy expanded panel."""
from collections import defaultdict

def compare(arms,out,read,save,digest):
    data={tag:read(path/slot/'expanded.csv')for tag,(path,slot)in arms.items()}
    records=[]
    totals=[]
    groups=defaultdict(list)
    slot=-1
    for line in zip(*data.values(),strict=True):
        baseline=line[0]
        if baseline["window"]=="full":slot+=1
        assert all(all(q[k]==baseline[k]for k in list(baseline)[:list(baseline).index('sha')])for q in line)
        changed=len({q['sha']for q in line})>1
        for arm,r in zip(data,line,strict=True):
            if changed:records.append(dict(arm=arm,slot=slot,**r))
            for key in ('all',r['shape']):groups[arm,r['window'],key].append(r)
    for (arm,window,shape),trials in sorted(groups.items()):
        entry=dict(arm=arm,window=window,shape=shape,n=len(trials))
        for k in ('positions','missing','over1','over5','over50','pairs','step1','step5','held1'):
            entry[k]=sum(int(q[k])for q in trials)
        for k in ('loss','variation'):entry[k]=sum(float(q[k])for q in trials)
        for k in ('sha','labels','rings'):entry[k]=digest(q[k]for q in trials)
        totals.append(entry)
    save(out/'expanded.csv',totals)
    save(out/'expanded-changes.csv',records)
