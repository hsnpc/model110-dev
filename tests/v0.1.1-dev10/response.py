"""Three-way response on the original real turns, using one common control clock."""
import argparse, io, subprocess
import numpy as np
from pathlib import Path
from statistics import median
from audit import settle as p, ROOT, read, write, key, s, rate

def measure(args):
    previous = ROOT/'validation/v0.1.1-dev9/real'
    hist = {key(r):r for r in read(previous/'streams.csv')}
    names = ('dev8','dev9','dev10')
    data = []
    controls = dict(np.load(ROOT/'validation/v018/motion/v017/controls.npz'))
    cat = {r['id']:r for r in read(args.audio/'catalog.csv')}
    args.work.mkdir(parents=True,exist_ok=True)
    driver = p.c.driver(args.app8,args.core8,args.work)
    p.c.END=p.END
    trials = []
    for src in p.sources(args.audio):
        name = src['id']
        with np.load(args.left/'traces'/(name+'.npz')) as f:
            x=dict(f)
        with np.load(args.right/'traces'/(name+'.npz')) as f:
            y=dict(f)
        clocks = {}
        if any(r['dev8']!=r['dev9'] for k,r in hist.items() if k[0]==name):
            clocks={r[0]:r[1].tobytes() for r in p.prepare(args.audio,cat[name],src)}
        for path,curve in p.CURVES.items():
            if path in ('dry','fixed'):continue
            end = curve[0][-1]
            t,tm,move,_,spectral = x[path]
            for mode in p.MODES:
                k = name,path,mode
                cur = hist[k]
                base = x[path+'_'+mode]
                now = y[path+'_'+mode]
                old=base
                if cur['dev8']!=cur['dev9']:
                    raw=subprocess.check_output([driver,str(src['rate']),str(src['ref']),mode,'mic'],input=clocks[path])
                    assert s.sha(raw)==cur['dev8']
                    old=np.loadtxt(io.BytesIO(raw),delimiter=',')
                    np.testing.assert_array_equal(np.delete(old,2,axis=1),np.delete(base,2,axis=1))
                ctrl='fixed' if path=='through' else 'dry'
                ref=p.c.near_at(t,controls[name+'_'+ctrl+'_'+mode],tm)
                f=float(next(r['nominal'] for r in manifest[name] if r['path']==path))
                z=np.array([p.rec.as_cents(a,f) for a in (old,base,now)])
                labels=dict(id=name,family=src['family'],path=path,mode=mode,amount=src['amount'])
                row=dict(**labels)
                for i,tag in enumerate(names):
                    q,_,_=rate(t,end,move,z[i],ref,src['drift'],src['amount'])
                    for col in ('arrival_ms','arrived','departed','eligible_after','hold','hold1','hold5','terminal3','over1_run','over5_run'):
                        row[tag+'_'+col]=q[col]
                trials.append(row)
                for lo,hi in [(0,50),(50,100),(0,100),(100,250),(250,600)]:
                    within=(t>=end+lo*.001)&(t<end+hi*.001)
                    good=(np.abs(z-move-src['drift'])<=50)&(np.abs(ref-src['drift'])<=50)
                    common=within&good.all(axis=0)
                    err=abs(z[:,common]-ref[common]-move[common])
                    item=dict(**labels,begin=lo,end=hi,scheduled=int(within.sum()),paired=int(common.sum()))
                    for i,tag in enumerate(names):
                        item[tag+'_valid']=int((good[i]&within).sum())
                        item[tag+'_over5']=int(sum(err[i]>5))
                        item[tag+'_abs_sum']=float(err[i].sum())
                    data.append(item)
    assert len(trials)==1440
    write(args.out,'primary.csv',trials)
    groups=[]
    for name in names:
        for family in ['All']+sorted({r['family'] for r in trials}):
            b=[r for r in trials if family=='All' or family==r['family']]
            warm=[r for r in data if family=='All' or family==r['family']]
            arrival=[float(r[name+'_arrival_ms']) for r in b if r[name+'_arrival_ms']!='']
            q=dict(build=name,family=family,n=len(b),arrival_median_ms=round(median(arrival),5))
            for col in ('arrived','departed','eligible_after','hold','hold1','hold5','terminal3','over1_run','over5_run'):
                q[col]=sum(r[name+'_'+col] for r in b)
            for lo,hi in sorted({(r['begin'],r['end']) for r in warm}):
                bucket=[r for r in warm if (r['begin'],r['end'])==(lo,hi)]
                prefix='t%d_%d_'%(lo,hi)
                count=sum(r['paired'] for r in bucket)
                q[prefix+'n']=count
                q[prefix+'valid']=sum(r[name+'_valid'] for r in bucket)
                q[prefix+'over5']=sum(r[name+'_over5'] for r in bucket)
                q[prefix+'mae']=round(sum(r[name+'_abs_sum'] for r in bucket)/count,7) if count else ''
            groups.append(q)
    write(args.out,'primary-summary.csv',groups)
    write(args.out,'window-deltas.csv',[r for r in data if r['dev8_abs_sum']!=r['dev9_abs_sum'] or r['dev9_abs_sum']!=r['dev10_abs_sum']])
    for v in names[:2]:
        both=[float(r['dev10_arrival_ms'])-float(r[v+'_arrival_ms']) for r in trials if r[v+'_arrived'] and r['dev10_arrived']]
        print(v,len(both),'shared, earlier/later',sum(n<0 for n in both),sum(n>0 for n in both))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ('app8','core8','left','right','work','out','audio'):
        cli.add_argument('--'+k,required=True,type=Path)
    args=cli.parse_args()
    manifest={}
    for row in read(args.left/'long/inputs.csv'):
        manifest.setdefault(row['id'],[]).append(row)
    measure(args)
