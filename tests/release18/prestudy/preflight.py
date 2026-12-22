"""Rescore reference windows and distinguish brief arrival, retreat and missing evidence."""
from capture18 import read, F, D, WORK, R
import sys, csv, math, gzip
from collections import Counter,defaultdict
import numpy as np
from pathlib import Path
sys.path.insert(0,str(D/"tests/release17/field"))
sys.modules.pop("replay",None)
import replay

OUT=Path(__file__).resolve().parent/'results'
OUT.mkdir(exist_ok=True)
def write(name,rows):
    with (OUT/(name+'.csv')).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def runs(a):
    return np.flatnonzero(a[:-2]&a[1:-1]&a[2:])
def count(a):
    return int(np.sum(a))
def grouped(rows,keys,metrics):
    result=[]
    for key in keys:
        for val in sorted(set(r[key] for r in rows)):
            g=[r for r in rows if r[key]==val]
            result.append(dict(group=key,name=val,n=len(g),**{k:sum(r[k] for r in g)for k in metrics}))
    return result
def current():
    return replay.restore(F/'field',replay.references())
def field():
    probs=read(F/'field/components.csv')
    traj=read(F/'field/tables/trajectory.csv')
    cases=read(D/'tests/release14/field/turns.csv')
    traces=current()
    results=[]
    for s in cases:
        turn=int(s['turn'])
        points=[r for r in probs if int(r['turn'])==turn and int(r['terminal'])]
        ts=np.array([int(r['tick']) for r in points])/48000
        goal=float(s['to_hz'])
        start=float(s['from_hz'])
        near=np.array([abs(1200*math.log2(float(r['guide_hz'])/goal))<=5 if int(r['usable']) else False for r in points])
        valid=np.array([bool(int(r['usable']))for r in points])
        if near.sum()<.75*len(points):continue
        for (src,mode,pad),(t,old,data)in traces.items():
            if src!='2608':continue
            idx=np.searchsorted(t,ts)
            idx-=t[idx]-ts>ts-t[idx-1]
            assert abs(t[idx]-ts).max()<=1144/96000+1e-6
            f=data[idx,2]
            e=1200*np.log2(np.maximum(f,.0001)/goal)
            hit=valid&(f>0)&(abs(e)<=5)
            held=hit.sum()>=.75*len(ts)
            arrival=runs(hit)
            a=(arrival[0]+3 if len(arrival) else len(ts))
            follow=near&(np.arange(len(ts))>=a)
            miss=follow&(f==0)
            away=follow&(f>0)&(abs(e)>5)
            back=away&((e*np.sign(goal-start))<0)
            cat='held' if held else 'arrived_only' if len(arrival) else 'no_run'
            results.append(dict(turn=turn,mode=mode,pad=pad,goal_hz=goal,from_hz=start,order=s['component'],
                      total=len(ts),source_near=count(near),source_usable=count(valid),
                      hit=count(hit),unvoiced=count(valid&(f==0)),lag=count(near&(f>0)&(e*np.sign(goal-start)<-5)),
                      ahead=count(near&(f>0)&(e*np.sign(goal-start)>5)),held=int(held),first3=int(bool(len(arrival))),
                      follow=count(follow),after_blank=count(miss),after_away=count(away),after_back=count(back),
                      failed_after_hit=int(cat=='arrived_only'),never3=int(cat=='no_run'),
                      all_blank=int((f[valid]==0).all()),outcome=cat,
                      output_marks=''.join('?' if not valid[j] else '-' if not f[j] else '+' if hit[j] else '<' if e[j]*np.sign(goal-start)<0 else '>' for j in range(len(f))),
                      source_marks=''.join('+'if b else '?' if not v else 'x'for b,v in zip(near,valid))))
    assert len(results)==351
    groups=grouped(results,['mode','turn'],['held','first3','failed_after_hit','never3','all_blank','source_usable','hit','unvoiced','lag','ahead','follow','after_blank','after_away','after_back'])
    for row in groups[:3]:
        old=next(r for r in traj if r['mode']==row['name'] and r['subset']=='stable_end')
        assert row['held']==int(old['on_goal_17']) and row['unvoiced']==int(old['blank_17'])
    write('field-windows',results)
    write('field-summary',groups)
def intervals():
    db=F/'motion'
    catalog={r['id']:float(r['ref_delta_c']) for r in read(D/'validation/range/catalog.csv')}
    tables=[]
    for src in [D/'validation/v016/motion/v016',db]:
        rows=defaultdict(list)
        with gzip.open(src/'composite-hops.csv.gz','rt')as f:
            for r in csv.DictReader(f):
                rows[(r['id'],r['profile'],r['path'])].append([float(r[k] or 'nan') for k in ('ts_cue_s','guide_c','fixed_c','measured_c')])
        tables.append(rows)
    for r in read(db/'composite-trials.csv'):
        key=r['id'],r['mode'],r['path']
        if key[2] in ('fixed','dry'):continue
        t,c,control,x=np.array(tables[0][key]).T
        t1,c1,fixed,y=np.array(tables[1][key]).T
        assert np.array_equal(t1,t) and np.array_equal(c,c1)
        pos=r['path']
        start,stop={'trough':(.40,.60),'fast':(.36,.44),'slow':(.22,.78),'late':(.68,.80)}[pos]
        amp=float(r['change_c']);ref=catalog[key[0]]
        valid=(abs(control-ref)<=50)&(abs(x-c-ref)<=50)&(abs(y-c-ref)<=50)
        yield key,r,t,c,control,x,y,valid,start,stop,amp
def sweep():
    results=[]
    for key,r,t,c,control,x,y,valid,start,stop,amp in intervals():
        a=dict(id=key[0],mode=key[1],path=key[2],family=r['family'],amp=amp)
        post=t>=stop+.1
        tol=min(1.,.25*abs(amp))
        for version,v in [('16',x),('17',y)]:
            err=(v-control-c)*np.sign(amp)
            correct=valid&post&(abs(err)<=tol)
            run=runs(correct)
            first=run[0]+2 if len(run) else len(t)
            after=np.arange(len(t))>first
            chk=valid&after
            a.update({k+'_'+version:int(z) for k,z in dict(first3=len(run)>0,observed_after=chk.any(),
                no_more_samples=first==len(t)-1,no_more_valid=(first<len(t)-1 and not chk.any()),
                later_outside=(chk&(abs(err)>tol)).any(),later_behind=(chk&(err< -tol)).any(),
                out3=bool(len(runs(chk&(abs(err)>tol)))),late3=correct[-3:].all(),
                tail3_available=valid[-3:].all(),large_reverse=bool(np.any(valid[1:]&valid[:-1]&(t[:-1]>=start)&(np.diff((v-control)*np.sign(amp))< -5)))).items()})
        a['gained']=int(a['first3_17']>a['first3_16'])
        results.append(a)
    assert len(results)==576
    assert [sum(r['first3_'+v]for r in results) for v in ['16','17']]==[96,106]
    assert [sum(r['late3_'+v]for r in results) for v in ['16','17']]==[17,18]
    write('am-arrivals',results)
    write('am-summary',grouped(results,['path','gained'],list(results[0])[5:]))
if __name__=='__main__':field();sweep()
