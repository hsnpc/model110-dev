"""Score archived v017 against candidate captures on all historical field windows."""
import argparse, csv, sys, hashlib, tempfile
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
DEV=HERE.parents[1]
sys.path.insert(0,str(DEV/'tests/release17/field'))
sys.path.insert(0,str(DEV/"tests/release16/field"))
import performances
sys.modules.pop("replay",None)
sys.path.insert(0,str(DEV/"tests/release17/field"))
import replay as v
p=v.p
read,save=v.read,v.save

def labels(out,name,rows,by,origin='tables'):
    # Run the legacy functions with their original slot names, translate on disk later.
    frozen=read(v.DEFAULT/'tables'/(name+'.csv'))
    index=lambda r:tuple(str(r[k])for k in by)
    lookup={index(r):r for r in frozen}
    assert len(lookup)==len(rows)
    for r in rows:
        for k,x in r.items():
            if k.endswith('_16') and not k.startswith('paired_') and k[:-3]+'_17' in lookup[index(r)]:
                if name in ('piano','repeats') and '_ms_' in k:continue
                assert str(x)==lookup[index(r)][k[:-3]+'_17'],(name,k,x)
    save(out/(name+'.csv'),rows)

def ends(pairs,out):
    spec={r['turn']:r for r in read(HERE/'prestudy/results/field-spectrum.csv')}
    points=read(v.DEFAULT/'components.csv')
    rows=[]
    for (clip,mode,pad),(t,b,a) in pairs.items():
        if clip!='2608':continue
        for turn,z in spec.items():
            g=float(z['goal'])
            ticks=[r for r in points if r['turn']==turn and r['terminal']=='1']
            ts=np.array([int(r['tick'])for r in ticks])/48000
            j=np.searchsorted(t,ts)
            j-=t[j]-ts>ts-t[j-1]
            ref=np.array([float(r['guide_hz'] or 0.) for r in ticks])
            ok=np.array([bool(int(r['usable']))for r in ticks])
            near=ok&(abs(1200*np.log2(np.maximum(.01,ref)/g))<=5)
            orders=[float(z['c'+i])for i in z['consistent_orders'].split()]
            lo,hi=min([0.]+orders),max([0.]+orders)
            mark=p.field.TURNS[int(turn)-1]
            direction=np.sign(g-float(mark['from_hz']))
            mid=np.argmin(abs(ts-(float(mark['end_s'])-.15)))
            r=dict(turn=turn,mode=mode,pad=pad)
            for ver,m in [('17',b),('18',a)]:
                hz=m[j,2]
                err=1200*np.log2(np.maximum(hz,.001)/g)
                hit=ok&(abs(err)<=5)
                runs=np.flatnonzero(hit[:-2]&hit[1:-1]&hit[2:])
                after=near&(np.arange(len(hz))>=(runs[0]+3 if len(runs) else len(hz)))
                center=int(near[mid] and bool(orders) and hz[mid]>0 and lo-5<=err[mid]<=hi+5)
                metrics=dict(held=int(hit.sum()>=len(hit)*.75),first3=int(len(runs)>0),blank=sum(ok&(hz==0)),
                       inside_center=center,back=int(any(after&(hz>0)&(err*direction < -5))),
                       lag=sum(near&(hz>0)&(err*direction < -5)),hit=sum(hit))
                r.update({k+'_'+ver:int(x)for k,x in metrics.items()})
            rows.append(r)
    assert len(rows)==351
    save(out/'endpoints.csv',rows)
    groups=[]
    for level in ['mode','turn']:
        for val in sorted({r[level]for r in rows}):
            g=[r for r in rows if r[level]==val]
            groups.append(dict(group=level,name=val,n=len(g),**{k:sum(r[k]for r in g) for k in list(rows[0])[3:]}))
    save(out/'endpoints-summary.csv',groups)
    print(groups[:3])

def main(args):
    ref=v.restore(v.DEFAULT,v.references())
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    if args.baseline:
        pairs={k:(t,b,b)for k,(t,a,b)in ref.items()}
    else:
        if not args.verify:
            args.work.mkdir(parents=True,exist_ok=True)
            hashes={r['trace']:r['sha256_17']for r in read(v.DEFAULT/'streams.csv')}
            with tempfile.TemporaryDirectory()as tmp:
                args.out=Path(tmp)
                p.capture(args,{k:(t,b,hashes[p.ident(k)])for k,(t,a,b)in ref.items()})
                save(out/'streams.csv',[{k.replace('_16','_18').replace('_15','_17'):x for k,x in r.items()}for r in read(args.out/'streams.csv')])
                (out/'changes.npz').write_bytes((args.out/'changes.npz').read_bytes())
                args.out=out
        pairs={}
        with np.load(out/'changes.npz',allow_pickle=False)as delta:
            for r in read(out/'streams.csv'):
                k=r['clip'],r['mode'],int(r['pad'])
                t,_,b=ref[k]
                changes=delta[p.ident(k)]
                a=b.copy()
                a[changes[:,0].astype(int)]=changes[:,1:]
                assert hashlib.sha256(p.cap.native_bytes(a)).hexdigest()==r['sha256_18']
                pairs[k]=t,b,a
    assert len(pairs)==81
    v.checked=labels
    with tempfile.TemporaryDirectory()as tmp:
        d=Path(tmp)
        v.analyze_piano(pairs,d)
        v.analyze_strings(pairs,d)
        v.protections(d)
        v.differences.compare(p,pairs,d)
        v.retention(p,pairs,read(v.DEFAULT/'support.csv'),d)
        v.trajectory.measure(p,pairs,read(v.DEFAULT/'components.csv'),d)
        for f in d.glob('*.csv'):
            text=f.read_text().splitlines(keepends=True)
            text[0]=text[0].replace('_17','_18').replace('_16','_17')
            (out/f.name).write_text(''.join(text))
    ends(pairs,out)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ('app','core','pcm','work','out'):cli.add_argument('--'+k,type=Path)
    cli.add_argument('--jobs',type=int,default=3)
    cli.add_argument('--baseline',action='store_true')
    cli.add_argument('--verify',action='store_true')
    main(cli.parse_args())
