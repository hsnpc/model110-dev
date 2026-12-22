"""Reconcile gains and losses at exactly the same observation times, including guide changes."""
from settle import *
from collections import Counter


def flags(r,trace,refs):
    path=r['path']
    mode=r['mode']
    times,levels=CURVES[path]
    amp=float(r['amount'])*levels[-1]
    tol=min(1.,abs(amp)/4.) if amp else 1.
    t,clock,g,am,source=trace[path]
    offset=float(r['drift'])
    y=rec.as_cents(trace[path+'_'+mode],float(r['nominal']))
    anchor='fixed' if path=='through'else 'dry'
    base=c.near_at(t,refs[r['id']+'_'+anchor+'_'+mode],clock)
    if r['split']=='calibrated':base=np.zeros_like(t)
    valid=abs(y-g-offset)<=50.
    voiced=np.isfinite(y)
    known=abs(base-offset)<=50.
    independent=abs(source-offset)<=50.
    end=(t>=times[-1]+.1)&(t<=times[-1]+.6)
    err=y-g-base
    spectral=y-g-source
    return dict(end=end,blank=end&~voiced,off=end&voiced&~valid,
                paired=end&valid&known,ok=end&valid&known&(abs(err)<=tol),
                over5=end&valid&known&(abs(err)>5),
                measured=end&valid&independent,ok5=end&valid&independent&(abs(spectral)<=5),
                error=err,spectral=spectral)


def compare_hops(old,new,raw17,raw18):
    with np.load(old/'controls.npz',allow_pickle=False)as controls:
        refs=dict(controls)
    rows=rec.read(old/'inputs.csv')
    summary=defaultdict(Counter)
    for src in rec.read(old/'panel.csv'):
        k=src['id']
        with np.load(raw17/(k+'.npz'),allow_pickle=False)as a,np.load(raw18/(k+'.npz'),allow_pickle=False)as b:
            for r in rows:
                if r['id']!=k:continue
                path=r['path']
                split=r['split']
                x,y=[flags(r,trace,refs) for trace in (a,b)]
                np.testing.assert_array_equal(a[path],b[path])
                out=Counter()
                for tag in ('end','blank','off','paired','ok','over5','measured','ok5'):
                    out[tag+'_17']=counts(x[tag])
                    out[tag+'_18']=counts(y[tag])
                    out[tag+'_added']=counts(y[tag]&~x[tag])
                    out[tag+'_removed']=counts(x[tag]&~y[tag])
                for tag,err in [('paired','error'),('measured','spectral')]:
                    both=x[tag]&y[tag]
                    out[tag+'_common']=counts(both)
                    for version,v in [('17',x),('18',y)]:
                        out[err+'_'+version]=sum(abs(v[err][both]))
                        out[err+'_over5_'+version]=counts(both&(abs(v[err])>5))
                    out[err+'_new5']=counts(both&(abs(x[err])<=5)&(abs(y[err])>5))
                    out[err+'_fixed5']=counts(both&(abs(x[err])>5)&(abs(y[err])<=5))
                scene=path if path in ('fixed','dry') else 'moving'
                panel='calibrated' if split=='calibrated'else 'recorded'
                for label,name in (('all','all'),('split',split),('family',r['family']),('id',k),('path',path)):
                    summary[panel,scene,label,name].update(out)
    result=[]
    for (panel,scene,label,name),fields in sorted(summary.items()):
        line=dict(panel=panel,scene=scene,group=label,value=name,**fields)
        for tag,err in [('paired','error'),('measured','spectral')]:
            for version in ('17','18'):
                n=fields[tag+'_common']
                key=err+'_'+version
                line[key+'_mae']=num(fields[key]/n) if n else ''
                line[key]=num(fields[key])
        result.append(line)
    rec.csv_write(new/'aligned.csv',result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('baseline','candidate','raw17','raw18'):
        parser.add_argument('--'+k,type=Path,required=True)
    args=parser.parse_args()
    compare_hops(args.baseline,args.candidate,args.raw17,args.raw18)
