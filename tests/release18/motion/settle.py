"""Score cessation, reversals, independent controls and harmonic phase continuity."""
from panel import *
from collections import defaultdict
import gzip
import math

num=c.num


def first(t,mask,zero):
    i=rec.first3(mask)
    return num(1000*(t[i+2]-zero)) if i is not None else ''


def snapshot(t,error,valid,stop,ms):
    index=int(np.argmin(abs(t-(stop+ms/1000))))
    if abs(t[index]-(stop+ms/1000))>.012 or not valid[index]:
        return ''
    return num(error[index])


def counts(mask):
    return int(np.count_nonzero(mask))


def score(row,data,controls,rings):
    path,mode=row['path'],row['mode']
    generated=row['split']=='calibrated'
    times,levels=CURVES[path]
    start,stop=times[0],times[-1]
    amp=float(row['amount']) if levels[-1] else 0.
    sign=np.sign(amp)
    reverse=path=='reverse'
    last_start=times[-2] if reverse else start
    last_min=levels[-2]*amp if reverse else 0.
    tol=min(1.,abs(amp)*.25) if amp else 1.
    nominal=float(row['nominal'])
    offset=float(row['drift'])
    t,clock,g,am,source=data[path]
    a=data[path+'_'+mode]
    y=rec.as_cents(a,nominal)
    origin='fixed' if path=='through' else 'dry'
    base=c.near_at(t,controls[row['id']+'_'+origin+'_'+mode],clock)
    if generated:
        base=np.zeros_like(t)
    guide=base+g
    near=abs(y-g-offset)<=50.
    available=abs(base-offset)<=50.
    valid=near&available
    err=y-guide
    delta=y-base
    end=(t>=stop+.1)&(t<=stop+.6)
    eligible=end&available
    target=end&valid&(abs(err)<=tol)
    initial=rec.first3(target)
    after=end&(np.arange(len(t))>=(initial+3 if initial is not None else len(t)))
    final=np.flatnonzero(end)[-3:]
    assert 20<=sum(end)<=22
    full=counts(eligible)>=.9*counts(end) and all(eligible[final])
    def held(n):
        passed=end&valid&(abs(err)<=n)
        return int(rec.first3(passed) is not None and counts(passed)>=.9*counts(end) and all(passed[final]))
    moving=(t>=last_start)&(t<=stop+.6)
    active=moving&valid
    pre=(t>=.285)&(t<.385)&valid&(sign*delta<=-.5*abs(amp))
    turn_ok=bool(amp) and (not reverse or rec.first3(pre) is not None)
    mid=active&(sign*(delta-last_min)>=.5*abs(amp-last_min))&turn_ok
    moved=active&(sign*(delta-last_min)>=.2*abs(amp-last_min))&turn_ok
    pairs=active[1:]&active[:-1]
    back=pairs&(sign*np.diff(delta)<-5)
    at_min=(t>.18)&(am<.35) if path in ('through','fixed') else np.zeros_like(end)
    signal=(abs(source-offset)<=50)&end
    measured=signal&near
    acoustic=y-(source+g)
    z=dict(index=row['index'],id=row['id'],split=row['split'],family=row['family'],mode=mode,
           path=path,amp=amp,limit_c=tol,available=int(full),first_motion_ms=first(t,moved,last_start),
           midpoint_ms=first(t,mid,last_start),crossed=int(rec.first3(mid)is not None),
           reverse_established=int(reverse and turn_ok),settle_ms=first(t,target,stop),
           hit3=int(initial is not None),held=held(tol),held_1=held(1.),held_5=held(5.),
           end_n=counts(end),end_reference=counts(eligible),end_ok=counts(target),end_blank=counts(end&~np.isfinite(y)),
           end_off=counts(end&~near&np.isfinite(y)),end_paired=counts(end&valid),
           end_over5=counts(end&valid&(abs(err)>5)),end_error=num(sum(abs(err[end&valid]))),
           last3=int(all(target[final])),later_n=counts(after&valid),later_miss=counts(after&valid&~target),
           later_loss=int(rec.first3(after&valid&~target)is not None),
           later_return=counts(after&valid&(sign*err< -tol)),overshoot=counts(end&valid&(sign*err>tol)),
           pairs=counts(pairs),back5=counts(back),jumps5=counts(pairs&(abs(np.diff(err))>5)),
           low_n=counts(at_min),low_blank=counts(at_min&~np.isfinite(y)),low_paired=counts(at_min&valid),
           low_over5=counts(at_min&valid&(abs(err)>5)),source_n=counts(signal),source_pair=counts(measured),
           source_ok5=counts(measured&(abs(acoustic)<=5)),source_error=num(sum(abs(acoustic[measured]))))
    for ms in (100,300,600,1000):
        z['err_'+str(ms)]=snapshot(t,err,valid,stop,ms)
    if rings is not None:
        for order in range(1,5):
            h=a[:,6*order:6*(order+1)]
            seen=h[:,0]>0
            pair=seen[1:]&seen[:-1]&(a[1:,3]==a[:-1,3])&(a[1:,3]>0)
            angle=np.diff(h[:,5])
            dphi=np.angle(np.exp(1j*angle))
            expected=2*np.pi*(h[1:,1]-order*a[1:,3])*np.diff(t)
            residual=np.angle(np.exp(1j*(dphi-expected)))
            used=pair&end[1:]
            rings.append(dict(id=row['id'],mode=mode,path=path,order=order,
                       active=counts(end&seen),pairs=counts(used),sum_abs_step=num(sum(abs(dphi[used]))),
                       error_rad=num(sum(abs(residual[used]))),gt90deg=counts(used&(abs(residual)>np.pi/2))))
    return z


def aggregate(rows):
    grouped=defaultdict(list)
    for r in rows:
        source='synthetic' if r['split']=='calibrated' else 'recorded'
        scene='moving' if r['amp'] else r['path']
        for key,value in [('all','all'),('split',r['split']),('family',r['family']),('mode',r['mode']),
                          ('amount',abs(r['amp'])),('path',r['path'])]:
            grouped[source,scene,key,value].append(r)
    result=[]
    for (source,scene,k,value),part in sorted(grouped.items()):
        recs=dict(source=source,scene=scene,group=k,name=value,n=len(part))
        for key in list(part[0])[8:]:
            if key.endswith('_ms'):
                dt=[q[key] for q in part if q[key]!='']
                recs[key+'_p50']=num(np.median(dt)) if dt else ''
                recs[key+'_p90']=num(np.percentile(dt,90)) if dt else ''
            elif key.startswith('err_'):
                ae=[q[key] for q in part if q[key]!='']
                recs[key+'_n']=len(ae)
                recs[key+'_mae']=num(np.mean(np.abs(ae))) if ae else ''
                recs[key+'_mean']=num(np.mean(ae)) if ae else ''
            else:
                n=sum(q[key] for q in part)
                recs[key]=num(n) if isinstance(n,float) else int(n)
        recs['mean_error']=num(recs['end_error']/recs['end_paired']) if recs['end_paired'] else ''
        recs['source_mean_error']=num(recs['source_error']/recs['source_pair']) if recs['source_pair'] else ''
        if k=='all' or (k=='split' and scene=='moving'):
            print(source,scene,k,value,{x:recs[x]for x in ('n','available','crossed','hit3','held','held_1','held_5',
                                                          'end_blank','end_off','back5','mean_error')},flush=True)
        result.append(recs)
    return result


def compare(baseline,out,rows):
    key=lambda z:tuple(z[k]for k in ('id','mode','path'))
    base={key(z):z for z in rec.read(baseline/'trials.csv')}
    rows1=[]
    for z in rows:
        old=base[key(z)]
        assert int(old['end_reference'])==z['end_reference'] and int(old['available'])==z['available']
        change={k:num(float(z[k])-float(old[k])) for k in
                ('crossed','hit3','held','held_1','held_5','end_ok','end_blank','end_off','end_over5',
                 'end_error','last3','later_loss','back5','jumps5','low_blank','low_over5','source_ok5')}
        rows1.append(dict(**{k:z[k]for k in ('id','mode','path','family','split','amp')},**change))
    rec.csv_write(out/'changes.csv',rows1)
    rng=np.random.default_rng(180917)
    records=[]
    for group in ('development','reserved','calibrated','recorded'):
        part=[q for q in rows1 if q['amp'] and (q['split']==group or (group=='recorded'and q['split']!='calibrated'))]
        if not part:continue
        ids=sorted({q['id']for q in part})
        draws=rng.integers(0,len(ids),size=(10000,len(ids)))
        for metric in ('held','held_1','held_5','hit3','crossed','end_ok','end_blank','end_off','source_ok5','back5'):
            diffs=[q[metric]for q in part]
            ds=np.array([sum(q[metric]for q in part if q['id']==k)for k in ids])
            boot=ds[draws].sum(axis=1)
            records.append(dict(split=group,metric=metric,n=len(diffs),plus=sum(max(0,v)for v in diffs),
                           minus=sum(max(0,-v)for v in diffs),net=sum(diffs),sources=len(ds),
                           sources_up=counts(ds>0),sources_down=counts(ds<0),worst_leave_one_out=num(sum(ds)-max(ds)),
                           low=num(np.percentile(boot,2.5)),high=num(np.percentile(boot,97.5))))
    rec.csv_write(out/'cluster.csv',records)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scratch',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--baseline',type=Path)
    args=p.parse_args()
    rows=[]
    rings=[]
    refs={}
    inputs=rec.read(args.out/'inputs.csv')
    if args.baseline:
        with np.load(args.baseline/'controls.npz',allow_pickle=False)as values:
            refs=dict(values)
        checks={(z['id'],z['mode'],z['path']):z for z in rec.read(args.baseline/'inputs.csv')}
    for z in rec.read(args.out/'panel.csv'):
        k=z['id']
        chosen=[v for v in inputs if v['id']==k]
        assert len(chosen)==len(CURVES)*len(MODES)
        with np.load(args.scratch/(k+'.npz'),allow_pickle=False)as archive:
            data=dict(archive)
        for r in chosen:
            if args.baseline:
                old=checks[k,r['mode'],r['path']]
                assert old['pcm_sha256']==r['pcm_sha256']
            elif r['path']in ('dry','fixed'):
                name=r['path']+'_'+r['mode']
                refs[k+'_'+name]=rec.as_cents(data[name],float(r['nominal']))
            rows.append(score(r,data,refs,rings))
    if not args.baseline:
        np.savez_compressed(args.out/'controls.npz',**refs)
    else:
        compare(args.baseline,args.out,rows)
    rec.csv_write(args.out/'trials.csv',rows)
    rec.csv_write(args.out/'summary.csv',aggregate(rows))
    rec.csv_write(args.out/'phase.csv',rings)


if __name__=='__main__':main()
