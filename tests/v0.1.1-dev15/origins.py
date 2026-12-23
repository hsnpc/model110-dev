"""Archive baseline cohorts and compare both failure sets on exactly the same nine starts."""
from audit import ROOT,read,write
from pathlib import Path
import sys
O=Path(sys.argv[1]); old=ROOT/'validation/v0.1.1-dev14/real'
def k(r):return (r['arm'],r['id'],r['path'],r['mode'])
groups=[{k(r) for r in read(old/'paired.csv') if r['departed'+v]=='1'}for v in ('13','14')]
assert len(groups[1])==246 and groups[1]<=groups[0]
def data(t):
    return {(x['id'],x['path'],x['mode'],x['pad']):x for x in read(t)}
pa={v:data(old/('align'+v+'.csv')) for v in ['13','14']}
mr=data(old/'reflected-starts.csv')
z=[]
for arm,d in [('primary',pa['14']),('mirror',mr)]:
    for key,r in d.items():
        x=dict(arm=arm,**{k:r[k] for k in ('id','path','mode','pad','orig','pcm')})
        assert k(x) in groups[0]
        x['retained14']=int(k(x)in groups[1])
        for v in ('13','14'):
            for f in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','valid','arrival_ms','stream'):
                if arm=='primary':
                    a=pa[v][key]
                    assert r['pcm']==a['pcm']
                    x[f+v]=a['paired_'+f if f!='stream' else f]
                else:x[f+v]=r[f+v]
            x['unresolved'+v]=int(x['over1_run'+v]=='1' and x['terminal3'+v]=='0')
        z.append(x)
assert len(z)==2268 and sum(x['retained14']for x in z)==2214
if len(sys.argv)>2:
    new={(x['id'],x['arm'],x['path'],x['mode'],x['pad']):x for x in read(Path(sys.argv[2]))}
    assert len(new)==len(z)
    for x in z:
        r=new[x['id'],x['arm'],x['path'],x['mode'],x['pad']]
        assert r['pcm']==x['pcm']
        for col in r:
            if col.endswith('15'):x[col]=r[col]
write(O,'origins.csv',z)
summ=[]
for ab in ('13','14'):
    for arm in ('all','primary','mirror'):
        t=[q for q in z if (arm=='all'or q['arm']==arm) and (ab=='13' or q['retained14'])]
        for f in ('arrived','eligible_after','departed','over1_run','over5_run','unresolved','terminal3','hold'):
            sets=[{j for j,r in enumerate(t)if int(r[f+v])}for v in ('13','14','15') if f+v in t[0]]
            row=dict(selection=ab,arm=arm,metric=f,n=len(t),dev13=len(sets[0]),dev14=len(sets[1]))
            if len(sets)==3:row.update(dev15=len(sets[-1]),removed=len(sets[1]-sets[2]),added=len(sets[2]-sets[1]))
            summ.append(row)
            if arm=='all':print(row)
write(O,'origins-summary.csv',summ)
