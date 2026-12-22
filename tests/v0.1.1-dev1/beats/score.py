"""Score a saved native trace, retaining missing frames and multi-string ambiguity."""
import argparse
import csv
import gzip
import hashlib
from collections import defaultdict
from pathlib import Path
import numpy as np
from render import START, STOP, ANCHORS, components, travel, save, SCENES

def read(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))

def packed(out):
    rows = read(out/'manifest.csv')
    assert len(rows)==len(SCENES)*44*3
    with gzip.open(out/'frames.f64.gz','rb') as src:
        for i,r in enumerate(rows):
            for col in ('seed','rate','midi','lead_samples','strings','index','frames'):
                r[col]=int(r[col])
            for col in ('amount','spacing_hz','hz','ref','off_c','depth'):
                r[col]=float(r[col])
            assert i==r['index']
            a=np.frombuffer(src.read(r['frames']*30*8),dtype='<f8').reshape(r['frames'],30)
            assert np.isfinite(a).all() and np.all(np.diff(a[:,0])>0)
            data=''.join(','.join(format(v,'.17g') for v in f)+'\n' for f in a)
            assert hashlib.sha256(data.encode()).hexdigest()==r['stream_sha256']
            yield r,a
        assert not src.read(1)

def run3(ok):
    j=np.flatnonzero(ok[:-2]&ok[1:-1]&ok[2:])
    return int(j[0])+2 if j.size else None

def n(mask):return int(np.count_nonzero(mask))

def q(values,p=.5):
    return round(float(np.quantile(values,p)),6) if len(values) else ''

def elapsed(t,j,origin):return '' if j is None else round(1000*(t[j]-origin),4)

def cents(a,f):
    return np.where((a[:,1]==1)&(a[:,2]>0),1200*np.log2(np.maximum(a[:,2],.001)/f),np.nan)

def endpoints(t,err,end,tol):
    ok=end&(abs(err)<=tol)
    j=run3(ok)
    final=ok[end][-3:].all()
    held=bool(j is not None and n(ok)>=.90*n(end) and final)
    lost=False
    if j is not None:
        lost=run3(end[j+1:]&~ok[j+1:]) is not None
    return int(held),int(j is not None),elapsed(t,j,STOP),int(lost)

def score(r,a,ctrl):
    ns=r['strings']
    path=r['path']
    t=(a[:,0]-r['lead_samples'])/r['rate']
    y=cents(a,r['hz'])
    f=components(t,r)
    low,high=1200*np.log2(f.min(axis=0)/r['hz']),1200*np.log2(f.max(axis=0)/r['hz'])
    nearest=np.min(abs(y[None,:]-1200*np.log2(f/r['hz'])),axis=0)
    dist=np.maximum(0,np.maximum(y-high,low-y))
    known=np.isfinite(y)
    end=(t>=STOP+.1)&(t<=STOP+.6)
    watch=(t>=START)&(t<=STOP+.6)
    assert 20<=n(end)<=22
    out=(dist>5)&watch
    near=(dist<=50)&watch
    duos=near[1:]&near[:-1]
    entry=ANCHORS[r['anchor']]
    dip=(abs(t-entry)<=.048)&(ns>1)
    signed=path in ('all','reverse')
    label='solo' if ns==1 else 'together' if signed else 'stationary' if path=='fixed' else 'ambiguous'
    row={k:r[k] for k in ('index','seed','mode','strings','path','anchor','balance','midi','rate','amount')}
    row.update(group=label,window=n(watch),missing=n(watch&~known),
        outside5=n(out),outside50=n(watch&(dist>50)),outside5_run=int(run3(out)!=None),
        near_any5=n(watch&(nearest<=5)),pre_lock=int(run3((t>=.20)&(t<START)&(dist<=50))!=None),
        near_pairs=n(duos),step5=n(duos&(abs(np.diff(y))>5)),
        anchor_n=n(dip),anchor_blank=n(dip&~known),anchor_outside5=n(dip&(dist>5)),
        end_n=n(end),end_blank=n(end&~known),end_outside5=n(end&(dist>5)),
        envelope_held5=endpoints(t,dist,end,5)[0])
    # The centroid is a diagnostic target for coordinated motion, never a
    # target for an independently moving string or a static detuned group.
    keys=['signed_step_back','turn_seen','mid_ms','strict','hit','settle_ms','exit',
          'hold1','hold5','paired_n','paired_strict','paired_1','paired_5']
    row.update({k:'' for k in keys})
    if signed:
        amp=r['amount']
        s=np.sign(amp)
        tol=min(1.0,.25*abs(amp))
        target=travel(t,r)
        e=y-target
        p=np.where(t<START,False,near)
        start=-amp if path=='reverse' else 0
        turn=path!='reverse' or run3((t>=.42)&(t<START)&(abs(e)<=50)&(s*y<=-.5*abs(amp)))!=None
        j=run3(p&(s*(y-start)>=.5*abs(amp-start))&turn)
        held,hit,ms,exit3=endpoints(t,e,end,tol)
        b=cents(ctrl,r['hz'])
        assert np.array_equal(a[:,0],ctrl[:,0])
        matched=(abs(b)<=50)&(abs(e)<=50)
        paired_e=np.where(matched,e-b,np.nan)
        row.update(signed_step_back=n(duos&(s*np.diff(y)<-5)),turn_seen=int(turn),
            mid_ms=elapsed(t,j,START),strict=held,hit=hit,settle_ms=ms,exit=exit3,
            hold1=endpoints(t,e,end,1)[0],hold5=endpoints(t,e,end,5)[0],
            paired_n=n(end&matched),paired_strict=endpoints(t,paired_e,end,tol)[0],
            paired_1=endpoints(t,paired_e,end,1)[0],paired_5=endpoints(t,paired_e,end,5)[0])
    hd=[]
    for k in range(1,5):
        h=a[:,6*k:6*(k+1)]
        seen=(h[:,0]==1)&(h[:,1]>0)
        valid=seen&(a[:,3]>0)&known
        pairs=valid[1:]&valid[:-1]&end[1:]&end[:-1]&(a[1:,3]==a[:-1,3])
        angle=np.diff(h[:,5])
        expected=2*np.pi*(h[1:,1]-k*a[1:,3])*np.diff(t)
        err=abs(np.angle(np.exp(1j*(angle-expected))))
        hd.append(dict(index=r['index'],group=label,mode=r['mode'],order=k,
            end_n=n(end),seen=n(seen&end),pairs=n(pairs),gt90=n(pairs&(err>np.pi/2)),
            residual_sum_rad=round(float(np.sum(err[pairs])),8)))
    return row,hd

ADDITIVE='window missing outside5 outside50 outside5_run near_any5 pre_lock near_pairs step5 anchor_n anchor_blank anchor_outside5 end_n end_blank end_outside5 envelope_held5'.split()
MOVING='signed_step_back turn_seen strict hit exit hold1 hold5 paired_n paired_strict paired_1 paired_5'.split()

def summary(groups):
    for keys,rows in groups.items():
        result=dict(zip(('by','value'),keys),trials=len(rows))
        for name in ADDITIVE:
            result[name]=sum(z[name] for z in rows)
        moving=[z for z in rows if z['hit']!='']
        result.update(moving=len(moving))
        for name in MOVING:
            result[name]=sum(z[name] for z in moving) if moving else ''
        for m in ('mid_ms','settle_ms'):
            times=[z[m] for z in moving if z[m]!='']
            result.update({m+'_n':len(times),m+'_p50':q(times),m+'_p90':q(times,.9)})
        yield result

def stationary(r,a,solo):
    """Evaluate false motion on already acquired, truly stationary beats."""
    t=(a[:,0]-r['lead_samples'])/r['rate']
    anchor=ANCHORS[r['anchor']]
    f=components(t,r)
    y=cents(a,r['hz'])
    z=cents(solo,r['hz'])
    assert np.array_equal(a[:,0],solo[:,0])
    low,high=1200*np.log2(f.min(axis=0)/r['hz']),1200*np.log2(f.max(axis=0)/r['hz'])
    before=(t>=anchor-.23)&(t<anchor-.07)
    event=(t>=anchor-.07)&(t<=anchor+.24)
    pair=(abs(z)<=5)&(y>=low-5)&(y<=high+5)
    aligned=bool(run3(pair&before)!=None)
    beyond=(y<low-5)|(y>high+5)
    sustained=run3(event&beyond)
    dry_also=run3(event&(abs(z)>5))
    eligible=aligned and np.all(abs(z[event])<=5)
    excursions=event&beyond&np.isfinite(y)
    row={k:r[k] for k in ('index','seed','mode','strings','anchor','balance')}
    row.update(aligned=int(aligned),eligible=int(eligible),event_n=n(event),
        event_blank=n(event&~np.isfinite(y)),event_out=n(excursions),out_run=int(sustained!=None),
        control_out_run=int(dry_also!=None),
        new_out_run=int(eligible and sustained!=None),
        new_blank_run=int(eligible and run3(event&~np.isfinite(y))!=None))
    return row


def analyze(out):
    rows=[]
    controls={}
    groups=defaultdict(list)
    harmonics=[]
    stat=[]
    for r,a in packed(out):
        seed,ns,mode,path=r['seed'],r['strings'],r['mode'],r['path']
        key=(seed,ns,mode,r['anchor'])
        if path=='fixed':controls[key]=a
        if path=='fixed' and ns>1:stat.append(stationary(r,a,controls[seed,1,mode,'none']))
        row,h=score(r,a,controls[key])
        rows.append(row)
        harmonics.extend(h)
        group=row['group']
        only=f'{ns}-{path}'
        for g in [('group',group),('scene',only),('anchor',only+'-'+r['anchor']),
                  ('mode',group+'-'+mode),('balance',group+'-'+r['balance']),
                  ('size',group+'-'+str(abs(r['amount']))),('rate',group+'-'+str(r['rate']))]:
            groups[g].append(row)
    rs=[]
    for label in ('solo','stationary','together','ambiguous'):
        for k in range(1,5):
            subset=[z for z in harmonics if z['group']==label and z['order']==k]
            rs.append(dict(group=label,order=k,**{key:sum(z[key] for z in subset)
                for key in ('end_n','seen','pairs','gt90','residual_sum_rad')}))
    save(out/'stationary.csv',stat)
    save(out/'trials.csv',rows)
    save(out/'strobe.csv',harmonics)
    save(out/'summary.csv',list(summary(groups)))
    save(out/'strobe-summary.csv',rs)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    analyze(p.parse_args().out)
