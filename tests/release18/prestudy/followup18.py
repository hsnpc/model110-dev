"""Explore boundary effects, endpoint sensitivity and the concentration of upper runs."""
from inspect18 import arr, intervals, read, write, OUT, F, D, replay
from collections import Counter
import numpy as np
import math
def cents(x,g):
    return 1200*math.log2(x/g)
def short(x):
    return round(float(x),4)
def handoff():
    events=[]
    ids={tuple(z[k]for k in ('id','mode','path')) for z in read(OUT/'am-state.csv') if int(z['added'])}
    for k,r,t,c,ctl,x,y,valid,start,stop,amp in intervals():
        if k not in ids:continue
        a,d=arr('-'.join(k))
        i=np.flatnonzero(a[:,0]/float(r['sr'])-.4>=.2)
        back=np.flatnonzero(valid[1:]&valid[:-1]&(t[:-1]>=start)&(np.diff((y-ctl)*np.sign(amp))< -5))+1
        assert len(back)==1
        active=np.flatnonzero(d['age'][i]>0)
        for j in range(max(0,active[0]-2),min(len(t),active[-1]+3)):
            n=i[j]
            base,req,age=d['base'][n],d['dip'][n],int(d['age'][n])
            target,f=a[n,3],a[n,2]
            assert min(f,target,base)>0
            proposed=base*(req/base)**min(age*.5,1.) if age else 0
            events.append(dict(id=k[0],mode=k[1],path=k[2],reference=r['reference'],offset=r['off_c'],
              time_s=t[j],imposed_c=short(c[j]),base_hz=short(base),target_hz=short(target),
              base_c=short(cents(base,target)),candidate_c=short(cents(d['win'][n],target)) if d['win'][n]>0 else '',
              request_c=short(cents(req,target)) if req else '',age=age,scaled_c=short(cents(proposed,target)) if proposed else '',
              inside_margin=int(abs(cents(proposed,target))<=56) if proposed else '',
              measured_hz=short(f),measured_c=short(cents(f,target)),applied_c=short(cents(f,base)),
              raw_step_c=short(cents(f,a[n-1,2])),paired_step_c=short(((y[j]-ctl[j])-(y[j-1]-ctl[j-1]))*np.sign(amp)) if valid[j-1] and valid[j] else '',
              is_reversal=int(j in back)))
    assert sum(z['is_reversal']for z in events)==6
    write('am-boundaries',events)
def field():
    points=read(F/'field/components.csv')
    window=read(OUT/'field-windows.csv')
    spec=read(OUT/'field-spectrum.csv')
    rows=[]
    for stream in read(F/'field/streams.csv'):
        if stream['clip']!='2608':continue
        key=stream['trace']
        a,d=arr(key,True)
        t=replay.p.cap.Trial('2608',stream['mode'],int(stream['pad'])).clock()
        for z in spec:
            k=z['turn']
            ref=float(z['goal'])
            old=next(r for r in window if r['turn']==k and r['mode']==stream['mode'] and r['pad']==stream['pad'])
            order_c=[float(z['c'+o]) for o in z['consistent_orders'].split()]
            lo,hi=min([0.]+order_c),max([0.]+order_c)
            q=[r for r in points if r['turn']==k and int(r['terminal'])]
            c0=float(next(s for s in replay.p.field.TURNS if int(s['turn'])==int(k))['end_s'])-.15
            pts=np.array([int(r['tick'])for r in q])/48000
            j=np.searchsorted(t,pts)
            j-=t[j]-pts>pts-t[j-1]
            # One observation closest to the spectrum center. Repeated starts are correlated.
            m=int(np.argmin(abs(pts-c0)))
            idx=j[m]
            freq=a[idx,2]
            err=cents(freq,ref) if freq>0 else None
            toward=np.sign(ref-float(old['from_hz']))
            quality='no_line' if not order_c else 'with_f1' if z['c1'] else 'no_f1'
            ok=old['source_marks'][m]=='+'
            label='source_unclear' if not ok or not order_c else 'blank' if not freq else 'behind' if (
                (toward>0 and err<lo-5)or(toward<0 and err>hi+5)) else 'ahead' if err>hi+5 or err<lo-5 else 'inside'
            rows.append(dict(turn=k,mode=stream['mode'],pad=stream['pad'],quality=quality,source_near=int(ok),
                      gap_ms=short((t[idx]-c0)*1000),guide=ref,low_c=lo,high_c=hi,published_hz=short(freq) if freq else '',
                      published_c=short(err)if err is not None else '',win_hz=short(d['win'][idx]),
                      period_hz=short(d['nsdf'][idx]),f1_hz=short(d['h1'][idx]),f3_over3_hz=short(d['h3'][idx]/3),result=label))
    assert len(rows)==351
    write('field-center',rows)
    result=[]
    for z in spec:
        group=[r for r in rows if r['turn']==z['turn']]
        hz=[r['published_hz'] for r in group if r['published_hz']!='']
        c=Counter(r['result']for r in group)
        result.append(dict(turn=z['turn'],guide=z['goal'],orders=z['consistent_orders'],quality=group[0]['quality'],
                  low_c=group[0]['low_c'],high_c=group[0]['high_c'],median_hz=short(np.median(hz)) if hz else '',
                  **{k:c[k]for k in ('source_unclear','inside','behind','ahead','blank')}))
    write('field-center-summary',result)
def late():
    q=read(OUT/'late-detail.csv')
    cat=read(D/'validation/v016/range/range/catalog.csv')
    rows=[]
    for fam in sorted({r['family'] for r in cat}):
        group=[r for r in q if r['family']==fam]
        z=[r for r in group if int(r['order'])]
        w=[r for r in z if int(r['independent_checks'])]
        rows.append(dict(family=fam,clips_in_bank=sum(r['family']==fam for r in cat),
                flagged_runs=len(group),upper=len(z),supported=len(w),supported_clips=len(set(r['id']for r in w)),
                postlock=sum(r['stage']!='unestablished'for r in w),
                no_previous_run=sum(r['stage']=='unestablished'for r in w)))
    assert sum(r['clips_in_bank']for r in rows)==3247
    assert sum(int(r['late_count'])for r in q)==sum(int(r['selection'])+int(r['series'])+int(r['decay'])for r in q)
    write('late-families',rows)
    a=[]
    for r in q:
        if not int(r['order']) or not int(r['independent_checks']):continue
        a.append({k:r[k]for k in ('id','family','instrument','note','mode','rate','route','stage','delay','start','stop','late_count','order','matched_order_hops','median_hz','period','drop','lines','track')})
    write('late-queue',a)
if __name__=='__main__':
    late()
    handoff()
    field()
