"""Audit matched sign gains on common support. Suppress no observations in legacy scoring."""
from plateau15 import *
PREV=D/"validation/v0.1.1-dev14/transfer"
from collections import defaultdict
def common(work,out,versions,prefix,panel):
    plan=read(out/panel/'plan.csv')
    root=work/panel
    rows=[]
    if panel=='boundary':
        by_id=defaultdict(dict)
        for i,r in enumerate(plan):by_id[r['id'],r['delay'],r['align'],r['ref']][int(r['sign'])]=i
        prepared=[(idx[0],idx) for idx in by_id.values()]
    else:prepared=[(int(r['key']),{})for r in plan]
    for key,idx in prepared:
        m=plan[key]
        grid=float(m['grid'])
        entries={}
        for v in versions:
            if idx:
                for sign,k in idx.items():
                    with np.load(root/v/(str(k)+'.npz'))as a:
                        for mode in PROFILES:entries[v,sign,mode]=a[mode]
            else:
                with np.load(root/v/(str(key)+'.npz'))as a:
                    for mode in PROFILES:
                        for sign in (-1,0,1):entries[v,sign,mode]=a[f'{sign}_{mode}']
        for mode in PROFILES:
            base=entries['dev13',0,mode]
            source=base[:,31]
            onset=1000*float(m['event']) if idx else float(m['onset'])
            ms=1000*base[:,30]-onset
            use=base[:,30]<(float(m['end'])-.016) if idx else np.ones(len(ms),dtype=bool)
            errors={}
            for v in versions:
                plus,minus=(entries[v,s,mode] for s in (1,-1))
                errors[v]=.5*(aligned(plus,grid,source)-aligned(minus,grid,source))
            expected=.5*(np.interp(source,plus[:,31],plus[:,33])-np.interp(source,minus[:,31],minus[:,33]))
            ok=use&np.logical_and.reduce([np.isfinite(e)for e in errors.values()])
            for lo,hi in ((0,100),(100,240)):
                mask=ok&(ms>=lo)&(ms<hi)
                for v in versions:
                    e=errors[v]
                    plus=expected+e
                    # Distinguish decisive wrong-way responses from nearly zero readings.
                    d=mask&(expected>=.1)
                    bad=d&(plus<-.1)
                    idle=d&(abs(plus)<=.1)
                    good=d&(plus>.1)
                    assert d.sum()==bad.sum()+idle.sum()+good.sum()
                    discord=mask&(expected>0)&(plus<0)
                    delta=abs(e)-abs(errors['dev14'])
                    rows.append(dict(build=v,key=key,id=m['id'],family=m.get('family',m['id']),mode=mode,
                        window=f'{lo}-{hi}',paired=sum(mask),absolute=sum(abs(e[mask])),strict_opposite=sum(discord),
                        meaningful=sum(d),negative=sum(bad),neutral=sum(idle),positive=sum(good),
                        improved=sum((delta<-.1)&mask),worse=sum((delta>.1)&mask),over5=sum((abs(e)>5)&mask)))
    report=[]
    for axis in ('all','family','mode'):
        groups=defaultdict(list)
        for r in rows:groups[r['build'],r['window'],r.get(axis,'all')].append(r)
        for (v,w,g),items in groups.items():
            row=dict(build=v,window=w,axis=axis,group=g)
            for k in list(items[0])[list(items[0]).index('paired'):]:row[k]=sum(z[k]for z in items)
            row['mae']=row['absolute']/row['paired'] if row['paired'] else ''
            report.append(row)
    save(out/panel/(prefix+'common.csv.gz'),rows)
    save(out/panel/(prefix+'common-summary.csv'),report)

if __name__=='__main__':
    work,out=map(Path,sys.argv[1:3])
    final=sys.argv[3]=='final'
    for panel in ('series','unseen','reserve','branch','fresh','release','boundary'):
        versions=['dev13','dev14']+(['dev15']if final else [])
        common(work,out,versions,'' if final else 'baseline-',panel)
