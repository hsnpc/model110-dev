"""Expose raw same-target steps on both sides of the historical reversals."""
from plateau15 import save,read,np
from collections import defaultdict
from pathlib import Path
import sys,os

def get_centers(pack,mode,nom):
    x=pack['reverse_'+mode]
    ts,_,want,_,_=pack['reverse']
    y=np.full(len(x),np.nan)
    ok=(x[:,1]==1)&(x[:,2]>0)
    y[ok]=1200*np.log2(x[ok,2]/nom)
    return x,ts,y,want

def losses(mask,delta):
    # A bounded handoff can still drift across several consecutive small steps.
    cumulative=peak=0.0
    for ok,dx in zip(mask,delta,strict=True):
        cumulative=cumulative-dx if ok and dx<0 else 0.
        peak=max(peak,cumulative)
    return peak

def compare(work,out,versions):
    rows=[];edits=[];totals=[]
    root=out/'mirror'
    guide=read(work/'mirror/dev14/inputs.csv')
    for side in ('primary','mirror'):
        all_files={v:Path(os.environ['PRIMARY'+v[3:]])/'traces' if side=='primary' else work/'mirror'/v for v in versions}
        for atom in guide:
            if atom['mode']!='standard' or atom['path']!='reverse':continue
            name=atom['id']
            series={}
            for v,folder in all_files.items():
                with np.load(folder/(name+'.npz')) as f:
                    series[v]={m:get_centers(f,m,float(atom['nominal']))for m in ('standard','prostrong','basic')}
            direction=np.sign(float(atom['amount']))*(1 if side=='mirror' else -1)
            for mode in ('standard','prostrong','basic'):
                x,t,base,want=series['dev14'][mode]
                where={}
                for v in versions:
                    a,b,y,u=series[v][mode]
                    np.testing.assert_array_equal(t,b)
                    np.testing.assert_array_equal(want,u)
                    consecutive=np.isfinite(y)&(abs(y-u-float(atom['drift']))<=50.)
                    where[v]=(a[1:,3]==a[:-1,3])&consecutive[1:]&consecutive[:-1]
                common=np.logical_and.reduce(list(where.values()))
                for v in versions:
                    a,b,y,u=series[v][mode]
                    tags=dict(build=v,side=side,id=name,family=atom['family'],mode=mode,direction=int(direction))
                    delta=direction*np.diff(y)
                    d14=direction*np.diff(base)
                    ms=(t[1:]-.385)*1000
                    for j in np.flatnonzero(common&(ms>=0)&(ms<480)&(abs(delta-d14)>1e-8)):
                        edits.append(dict(**tags,ms=ms[j],previous=base[j+1],current=y[j+1],step14=d14[j],step=delta[j]))
                    for start,stop in ((0,100),(100,240),(240,480),(100,480)):
                        interval=(ms>=start)&(ms<stop)
                        usable=common&interval
                        d=delta[usable]
                        added=sum(usable&(delta< -1)&(d14>=-1))
                        removed=sum(usable&(delta>=-1)&(d14< -1))
                        rows.append(dict(**tags,window=f'{start}-{stop}',scheduled=sum(interval),supported=sum(interval&where[v]),
                            common=sum(usable),opposed=sum(d<-.1),against1=sum(d< -1.),against5=sum(d< -5.),
                            added1=added,removed1=removed,variation=sum(abs(d)),positive=sum(d>.1),
                            net=sum(d),spikes=sum(abs(d)>5.),backslide=losses(usable,delta),
                            slide1=int(losses(usable,delta)>1),slide3=int(losses(usable,delta)>3)))
    assert len(rows)==96*2*3*4*len(versions)
    for axis in ('all','family','mode','side','id'):
        grouped=defaultdict(list)
        for r in rows:grouped[r['build'],r['window'],r.get(axis,'all')].append(r)
        for (v,w,point),batch in grouped.items():
            entry=dict(build=v,window=w,axis=axis,point=point)
            for k in list(batch[0])[list(batch[0]).index('scheduled'):]:entry[k]=sum(r[k]for r in batch)
            entry['max_backslide']=max(r['backslide']for r in batch)
            totals.append(entry)
    prefix='baseline-'if len(versions)==2 else ''
    save(root/(prefix+'native-steps.csv.gz'),rows)
    save(root/(prefix+'step-changes.csv'),edits)
    save(root/(prefix+'step-summary.csv'),totals)
if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
