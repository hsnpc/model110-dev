#!/usr/bin/env python3
"""Score aligned native trials. Preserve missing events, per-band and per-case changes."""
from pathlib import Path
from collections import defaultdict
import csv
import gzip
import argparse
import json
import math

import numpy as np
from run import MOTION, SCENE, KEYS, LEAD, END


def load(path):
    with (path/'plan.csv').open() as f: rows={r['id']:r for r in csv.DictReader(f)}
    with gzip.open(path/'frames.csv.gz','rt') as f:
        g=defaultdict(list)
        for row in csv.DictReader(f):
            r={k:float(v) if v else np.nan for k,v in row.items() if k!='id'}
            g[row['id']].append(r)
    assert set(rows)==set(g)
    data={k:{col:np.array([r[col] for r in v],dtype=float) for col in v[0]} for k,v in g.items()}
    return rows,data


def write(path, rows):
    assert rows
    keys=list(rows[0])
    with path.open('w',newline='') as o:
        w=csv.DictWriter(o,fieldnames=keys);w.writeheader();w.writerows(rows)


def first(mask, required=3):
    t=np.flatnonzero(np.convolve(np.asarray(mask,dtype=int),np.ones(required,dtype=int),'valid')==required)
    return int(t[0]) if len(t) else None


def longest(mask):
    delta=np.diff(np.r_[False,np.asarray(mask,dtype=bool),False].astype(int))
    starts,ends=np.flatnonzero(delta==1),np.flatnonzero(delta==-1)
    return int(np.max(ends-starts)) if len(starts) else 0


def fval(x):
    return round(float(x),6) if np.isfinite(x) else None


def take(v,mask,fn):
    if np.any(mask):return fval(fn(v[mask]))
    return None


def trial(c,d):
    t, ref, f, target = (d[k] for k in ('ms','reference_c','measured_c','target_c'))
    err=f-ref
    voiced=np.isfinite(f)
    near=voiced&(abs(err)<=50)
    # Separate octave/large ghosts from errors caused by tuning response lag.
    ghost=voiced&(abs(err)>200)
    late=t>=650
    init=t<500
    mode=c['motion']
    path=MOTION[mode]
    model=SCENE[c['scene']][2]
    ambiguous=model.startswith('pair')
    if mode=='still':
        hold=t>=650
        moving=np.zeros_like(t,dtype=bool)
        start=end=None
    else:
        start,end=path[1][0]*1e3,path[-1][0]*1e3
        moving=(t>=start)&(t<=end)
        hold=(t>=end+250)
    ok=near&hold
    minval=d['min_partial_envelope']<=.20
    valley=late&minval
    span=t[1]-t[0]
    a=first(near&init)
    r=dict(**c,rows=len(t),ambiguous_reference=int(ambiguous),
           acquired=int(a is not None),acq_ms=fval(t[a]) if a is not None else None,
           late_n=int(late.sum()),late_missing=int((late&~voiced).sum()),
           late_outside50=int((late&voiced&~near).sum()),late_ghost=int((late&ghost).sum()),
           ghost_run=longest(ghost&late),missing_run=longest(late&~voiced),late_peak_abs_c=take(np.abs(err),late&voiced,np.max),
           hold_n=int(hold.sum()),hold_near=int(ok.sum()),hold_p95_abs_c=take(np.abs(err),ok,lambda x:np.percentile(x,95)),
           hold_peak_abs_c=take(np.abs(err),ok,np.max),hold_abs_bias_c=take(err,ok,lambda x:abs(np.median(x))),
           hold_range_c=take(f,ok,lambda x:np.percentile(x,95)-np.percentile(x,5)),
           valley_n=int(valley.sum()),valley_near=int((valley&near).sum()),valley_p95_c=take(np.abs(err),valley&near,lambda x:np.percentile(x,95)),
           moving_mae_c=take(np.abs(err),moving&near,np.mean),moving_near=int((moving&near).sum()),moving_total=int(moving.sum()),
           midpoint_delay_ms=None,settle_ms=None,settled=0,settle1c_ms=None,settled1c=0,
           max_overshoot_c=None,initial_cross_delay_ms=None)
    if mode!='still':
        # First ramp midpoint uses first monotonic segment, even for reversal.
        a0,z0=path[0][1],path[2][1]
        midpoint=(a0+z0)/2;direction=np.sign(z0-a0)
        tt=(path[1][0]+path[2][0])/2*1e3
        ramp_zone=(t>=start)&(t<=((path[3][0]*1e3) if mode=='reverse' else END*1e3))
        # Use three consecutive published estimates, no credit for ghosts.
        cross=first(near&ramp_zone&((f-midpoint)*direction>=0))
        if cross is not None:r['midpoint_delay_ms']=fval(t[cross]-tt)
        for tol,name,hit in ((.5,'settle_ms','settled'),(1.,'settle1c_ms','settled1c')):
            ii=first((t>=end)&near&(np.abs(err)<=tol))
            if ii is not None:
                r[name]=fval(t[ii+2]-end);r[hit]=1
        last_direction=np.sign(path[-1][1]-path[-2][1])
        r['max_overshoot_c']=take(np.maximum(err*last_direction,0),near&(t>=end),np.max)
        for level in (50,-50):
            changes=[q for q in range(len(path)-1) if (path[q][1]-level)*(path[q+1][1]-level)<0]
            if changes:
                j=changes[0]; p0,p1=path[j:j+2]
                when=(p0[0]+(p1[0]-p0[0])*(level-p0[1])/(p1[1]-p0[1]))*1e3
                direction=np.sign(p1[1]-p0[1]);ii=first(near&(t>=p0[0]*1e3)&((target-level)*direction>0))
                if ii is not None:r['initial_cross_delay_ms']=fval(t[ii]-when)
                break
    result=[]
    audio_base=float(c['ref'])*2**((KEYS[c['key']]-69)/12)
    sr=float(c['sr'])
    # Exact continuous trajectory samples for phase residual at native frame times.
    time=(t/1e3*sr).round().astype(int)/sr
    sample_t=np.arange(round(END*sr)+1)/sr
    h=audio_base*np.exp2(np.interp(sample_t,*zip(*path))/1200)
    integral=np.r_[0.,np.cumsum((h[:-1]+h[1:])/(2*sr))]
    cycle=integral[(time*sr).round().astype(int)]
    for i in range(1,5):
        seen=d[f'h{i}_tracked']==1
        conf=d[f'h{i}_confidence']
        h_c=d[f'h{i}_measured_c']
        h_e=h_c-ref
        h_env=d[f'h{i}_envelope']
        exists=d[f'h{i}_present']==1
        eligible=seen&(conf>=.48)&np.isfinite(h_c)&near&late&exists
        trough=np.isfinite(h_env)&(h_env<=.2)
        rel_truth=ref-target
        rel_ring=h_c-target
        opposite=eligible&(abs(rel_truth)>1)&(abs(rel_ring)>.25)&(rel_truth*rel_ring<0)
        qual=eligible[:-1]&eligible[1:]&(target[:-1]==target[1:])&~trough[:-1]&~trough[1:]
        phase=d[f'h{i}_phase']
        expected=i*(np.diff(cycle)-np.diff(time)*audio_base*np.exp2(target[:-1]/1200.))
        resid=(np.diff(phase)-2*np.pi*expected+np.pi)%(2*np.pi)-np.pi
        result.append(dict(**c,ring=i,expected=int(exists.sum()>0),eligible=int(eligible.sum()),
            ring_missing=int((late&exists&~seen).sum()),ring_false_present=int((late&~exists&seen).sum()),
            peak_abs_c=take(np.abs(h_e),eligible&hold,np.max),p95_abs_c=take(np.abs(h_e),eligible&hold,lambda x:np.percentile(x,95)),
            valley_p95_abs_c=take(np.abs(h_e),eligible&trough,lambda x:np.percentile(x,95)),
            opposite_frames=int(opposite.sum()),offzero_frames=int((eligible&(abs(rel_truth)>1)).sum()),
            phase_pairs=int(qual.sum()) if not ambiguous else 0,
            phase_error_p95_rad=take(np.abs(resid),qual,lambda x:np.percentile(x,95)) if not ambiguous else None))
    return r,result


def score(path):
    rows,data=load(path)
    result=[];rings=[]
    for k,c in rows.items():
        r,h=trial(c,data[k]);result.append(r);rings.extend(h)
    write(path/'trials.csv',result);write(path/'rings.csv',rings)
    return result,rings


def median(rows,col):
    values=[r[col] for r in rows if r[col] is not None]
    return fval(np.median(values)) if values else None

def sums(rows,col):
    return sum(r[col] for r in rows)

def summarize(rows):
    out=[]
    for label,group in (('overall',rows),*((f"scene/{s}",[r for r in rows if r['scene']==s]) for s in sorted(set(r['scene'] for r in rows)))):
        for profile in ('mic','pickup'):
          for mode in ('standard','strong'):
            g=[r for r in group if r['mode']==mode and r['profile']==profile]
            if not g:continue
            still=[r for r in g if r['motion']=='still']
            moving=[r for r in g if r['motion']!='still']
            out.append(dict(group=label,profile=profile,mode=mode,n=len(g),still_n=len(still),moving_n=len(moving),
                acquired=sums(g,'acquired'),late_n=sums(g,'late_n'),late_missing=sums(g,'late_missing'),late_outside50=sums(g,'late_outside50'),late_ghost=sums(g,'late_ghost'),
                settled05=sums(moving,'settled'),settled1=sums(moving,'settled1c'),
                midpoint_delay_median_ms=median(moving,'midpoint_delay_ms'),
                midpoint_delay_count=sum(r['midpoint_delay_ms'] is not None for r in moving),
                static_peak_error_median_c=median(still,'hold_peak_abs_c'),static_p95_error_median_c=median(still,'hold_p95_abs_c'),
                static_bias_med_c=median(still,'hold_abs_bias_c'),
                settled1_delay_median_ms=median(moving,'settle1c_ms')))
    return out

def compare(a,b,out,subset=False):
    ma,ra=score(a);mb,rb=score(b)
    m0={r['id']:r for r in ma};m1={r['id']:r for r in mb}
    assert set(m1)<=set(m0) and (subset or len(m1)==len(m0)), 'Run identical plans or pass --subset explicitly'
    m0={k:m0[k] for k in m1}; ma=list(m0.values())
    ra=[r for r in ra if r['id'] in m0]
    assert all(m0[k]['rows']==m1[k]['rows'] and m0[k]['late_n']==m1[k]['late_n'] for k in m0)
    cols=['acquired','late_missing','late_outside50','late_ghost','ghost_run','missing_run','hold_peak_abs_c','hold_p95_abs_c','hold_range_c','moving_mae_c','midpoint_delay_ms','settled','settled1c','settle1c_ms','max_overshoot_c','valley_p95_c']
    pairs=[];flags=[]
    for k,p in m0.items():
        q=m1[k]
        info={s:p[s] for s in ('id','mode','profile','key','scene','motion','sr','ref','beat','beat_phase')}
        ones={**info}
        for col in cols:
            aa,bb=p[col],q[col]
            ones.update({col+'_old':aa,col+'_new':bb,col+'_delta':fval(bb-aa) if aa is not None and bb is not None else None})
        losses=[]
        if p['acquired'] and not q['acquired']:losses.append('lost_acquisition')
        if q['ghost_run']>=3 and p['ghost_run']<3:losses.append('new_held_ghost')
        if q['late_missing']>p['late_missing']:losses.append('more_missing')
        if q['late_outside50']>p['late_outside50']:losses.append('more_outside50')
        if p['motion']=='still':
            for col in ('hold_peak_abs_c','hold_p95_abs_c','valley_p95_c'):
                if p[col] is not None and q[col] is not None and q[col]>p[col]+max(.30,.2*p[col]):
                    losses.append(col+'_increased')
        if p['settled1c'] and not q['settled1c']:losses.append('lost_settling')
        if p['midpoint_delay_ms'] is not None and (q['midpoint_delay_ms'] is None or q['midpoint_delay_ms']>p['midpoint_delay_ms']+50):losses.append('later_or_missing_crossing')
        ones['review_flags']=' '.join(losses)
        pairs.append(ones)
        if losses:flags.append(ones)
    out.mkdir(parents=True,exist_ok=True)
    write(out/'paired.csv',pairs)
    if flags:write(out/'review.csv',flags)
    else:(out/'review.csv').write_text('review_flags\n')
    aa={(r['id'],r['ring']):r for r in ra};bb={(r['id'],r['ring']):r for r in rb}
    assert set(aa)==set(bb)
    rpairs=[]
    for k,p in aa.items():
        q=bb[k]
        row={s:p[s] for s in ('id','ring','scene','motion','expected')}
        for col in ('eligible','ring_missing','ring_false_present','peak_abs_c','p95_abs_c','valley_p95_abs_c','opposite_frames','offzero_frames','phase_pairs','phase_error_p95_rad'):
            av,bv=p[col],q[col];row.update({col+'_old':av,col+'_new':bv,col+'_delta':fval(bv-av) if av is not None and bv is not None else None})
        rpairs.append(row)
    write(out/'ring-paired.csv',rpairs)
    write(out/'summary.csv',[dict(version='old',**x) for x in summarize(ma)]+[dict(version='new',**x) for x in summarize(mb)])
    print('cases',len(pairs),'with review flags',len(flags),'ring rows',len(rpairs))
    from collections import Counter
    print(Counter(s for row in flags for s in row['review_flags'].split()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('candidate',type=Path,nargs='?')
    p.add_argument('--out',type=Path)
    p.add_argument('--subset',action='store_true',help='Compare the candidate trial IDs only')
    a=p.parse_args()
    if a.candidate:
        assert a.out is not None
        compare(a.baseline,a.candidate,a.out,a.subset)
    else:
        rows,rings=score(a.baseline)
        write(a.baseline/'summary.csv',summarize(rows))
        print('scored',len(rows),'trials;',len(rings),'ring results')
