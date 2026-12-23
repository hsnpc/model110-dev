"""Post-hoc alignment check of the oboe and trumpet changes in the mirrored panel."""
from pathlib import Path
import argparse, hashlib, sys, numpy as np
from compact import save, data

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev6'))
from audit import settle as p, read, rate
IDS=('orch_trumpetsusvib_070_v1_9abc3c','orch_oboesusvib_070_v3_2cd7ec')
PATHS=('dry','slow','quick','reverse')


def sha(fn):
    return hashlib.sha256(fn.read_bytes()).hexdigest()


def pulse(x,y):
    mid=(x[:,1]==1)&(y[:,1]==1)&(x[:,3]==y[:,3])

    use=mid[:-1]&mid[1:]&(x[:-1,3]==x[1:,3])
    steps=np.zeros(len(x)-1)
    z=x[:,2]
    steps[use]=abs(1200*np.log2(z[1:][use]/z[:-1][use]))
    return {f'step{k}':int((steps>k).sum())for k in (1,5)}


def analyze(args):
    p.c.END=p.END
    cat={r['id']:r for r in read(args.audio/'catalog.csv')}
    roster={r['id']:r for r in p.sources(args.audio)}
    builds=[]; drivers={}
    for lab in ('9','10'):
        folder=args.work/('dev'+lab)
        folder.mkdir(exist_ok=True,parents=True)
        core=getattr(args,'core'+lab)
        driver=p.c.driver(getattr(args,'app'+lab),core,folder)
        drivers['dev'+lab]=driver
        builds.append(dict(build='dev'+lab,core=sha(core),driver=sha(driver)))
    args.out.mkdir(parents=True,exist_ok=True)
    save(args.out/'builds.csv',builds)
    previous={k:{(r['id'],r['path'],r['mode']):r for r in read(args.base/s/'inputs.csv')}
              for k,s in [('dev9','dev5'),('dev10','dev6')]}
    def replay(name):
        rows=[]; details=[]; edits=[]
        row=roster[name]
        sr=row['rate']
        anchor=row['pad_index']*3
        for align in range(27):
            config=dict(row,amount=-row['amount'],pad_index=align/3.)
            ctrls={}
            for path,pcm,nom,tt,warp,target,gain,lead,rt,rc in p.prepare(args.audio,cat[name],config):
                if path not in PATHS:continue
                traces={k:dict((m,(d,h,a))for m,d,h,a in p.c.traces(exe,pcm,sr,row['ref']))for k,exe in drivers.items()}
                for mode in p.MODES:
                    pair={k:m[mode]for k,m in traces.items()}
                    d1,h1,x=pair['dev9']
                    d2,h2,y=pair['dev10']
                    assert d1==d2 and x.shape==y.shape
                    np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                    if align==anchor:
                        for k,(_,h,_)in pair.items():
                            prior=previous[k][name,path,mode]
                            assert d1==prior['pcm_sha256'] and h==prior['stream_sha256']
                    meta=dict(id=name,rate=sr,path=path,mode=mode,align27=align,original=int(align==anchor))
                    t=x[:,0]/sr-lead
                    stop=p.CURVES[path][0][-1]
                    mapped=np.interp(t,tt,warp)
                    movement=np.interp(t,tt,target)
                    partial=p.rec.interpolate(rt,rc,mapped)
                    if path=='dry':ctrls[mode]=p.rec.as_cents(x,nom)
                    dry=p.c.near_at(t,ctrls[mode],mapped)
                    z1,z2=[p.rec.as_cents(z,nom) for z in (x,y)]
                    changed=x[:,2]!=y[:,2]
                    record=dict(**meta,pcm=d1,dev9=h1,dev10=h2,frames=len(t),changed=int(changed.sum()))
                    for v,z in [('dev9',x),('dev10',y)]:
                        for k,c in pulse(z,x).items():record[v+'_'+k]=c
                    rows.append(record)
                    for j in np.flatnonzero(changed):
                        edits.append(dict(**meta,index=j,ms=1000*t[j],dev9=z1[j],dev10=z2[j],
                                          fixed=dry[j]+movement[j],spectrum=partial[j]+movement[j]))
                    for guide,ref in [('dry9',dry),('partial',partial)]:
                        if path=='dry' and guide=='dry9':continue
                        common=(t>=.18)&(t<p.END)&(abs(ref-row['drift'])<=50.)
                        common &= (abs(z1-movement-row['drift'])<=50.) & (abs(z2-movement-row['drift'])<=50.)
                        for v,z in [('dev9',z1),('dev10',z2)]:
                            err=abs(z-ref-movement)
                            info=dict(**meta,build=v,guide=guide,shared=int(common.sum()),
                                      abs_sum=float(err[common].sum()),above5=int((common&(err>5.)).sum()))
                            q,_,_=rate(t,stop,movement,z,ref,row['drift'],config['amount'])
                            for field in ('arrived','arrival_ms','eligible_after','departed','terminal3','hold1','over5_run'):
                                info[field]=q[field] if path!='dry' else ''
                            details.append(info)
            if align%9==8:print(name,align+1,len(rows),flush=True)
        return rows,details,edits
    rows=[]; details=[]; edits=[]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(min(2,args.jobs)) as pool:
        for a,b,c in pool.map(replay,IDS):
            rows.extend(a)
            details.extend(b)
            edits.extend(c)
    assert len(rows)==648 and len(details)==2268
    save(args.out/'streams.csv.gz',rows)
    save(args.out/'trials.csv.gz',details)
    save(args.out/'edits.csv.gz',edits)
    compress(args.out)


def compress(out):
    rows=data(out/'streams.csv.gz')
    details=data(out/'trials.csv.gz')
    totals=[]
    for name in IDS:
        for path in PATHS:
            for guide in ('dry9','partial'):
                if path=='dry' and guide=='dry9':continue
                for part in ('original','extra'):
                    def choose(r):
                        return r['id']==name and r['path']==path and int(r['original'])==int(part=='original')
                    paths=[r for r in rows if choose(r)]
                    assert len(paths)==(3 if part=='original' else 78)
                    labels=dict(id=name,path=path,guide=guide,group=part,streams=len(paths),
                                changed=sum(r['dev9']!=r['dev10'] for r in paths),
                                callbacks=sum(int(r['changed'])for r in paths),
                                offsets_changed=len({r['align27']for r in paths if r['dev9']!=r['dev10']}))
                    trials=[[r for r in details if choose(r) and r['build']==v and r['guide']==guide]
                            for v in ('dev9','dev10')]
                    for v,items in zip(('dev9','dev10'),trials,strict=True):
                        assert len(items)==len(paths)
                        for k in ('step1','step5'):
                            labels[v+'_'+k]=sum(int(r[v+'_'+k])for r in paths)
                        for k in ('shared','above5','arrived','eligible_after','departed','terminal3','hold1','over5_run'):
                            labels[v+'_'+k]=sum(int(r[k])for r in items)if items[0][k] else ''
                        valid=labels[v+'_shared']
                        labels[v+'_mae']=sum(float(r['abs_sum'])for r in items)/valid if valid else ''
                    later=[]; earned=lost=0
                    for a,b in zip(*trials,strict=True):
                        assert a['align27']==b['align27'] and a['mode']==b['mode']
                        if a['arrival_ms'] and b['arrival_ms']:
                            later.append(float(b['arrival_ms'])-float(a['arrival_ms']))
                        earned+=int(bool(b['arrival_ms']) and not a['arrival_ms'])
                        lost+=int(bool(a['arrival_ms']) and not b['arrival_ms'])
                    labels.update(earlier=sum(d<0 for d in later),later=sum(d>0 for d in later),gained=earned,lost=lost)
                    totals.append(labels)
    save(out/'summary.csv',totals)
    print('Post-hoc alignments',len(rows),'changed',sum(r['dev9']!=r['dev10']for r in rows))


if __name__=='__main__':
    p0=argparse.ArgumentParser()
    for k in ('app9','app10','core9','core10','work','out','audio','base'):
        p0.add_argument('--'+k,type=Path,required=True)
    p0.add_argument('--jobs',type=int,default=2)
    analyze(p0.parse_args())
