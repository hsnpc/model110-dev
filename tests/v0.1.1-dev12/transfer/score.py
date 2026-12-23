"""Recompute fixed-control response and local signed pairs from native callbacks."""
from timbre import V,Path,sys,read,save,np,PROFILES
from measure import arms,signed,aggregate,load
from score_boundary import counts,combined,summarize
from collections import defaultdict

def get(work,version,index):
    with np.load(work/version/(str(index)+'.npz')) as f:return dict(f)

def score(work,out,panel,versions):
    old=V/panel
    work=work/panel
    out=out/panel
    is_series=panel=='series'
    plan=read(out/'plan.csv')
    streams=read(work/'dev11/streams.csv')
    labels=['stream','detection','rings']
    ids=[{k:v for k,v in q.items()if k not in labels} for q in streams]
    assert len(ids)==(1728 if is_series else 1296)
    builds=[]
    trials=[]
    pairs=[]
    changes=[]
    coverage=[]
    groups=defaultdict(dict)
    if is_series:
        for r in plan:groups[r['key']]=r
    else:
        for idx,r in enumerate(plan):
            groups[r['id'],r['delay'],r['align'],r['ref']][int(r['sign'])]=idx
    for version in versions:
        engine=read(work.parent/('timbre' if version=='dev12' else 'series')/version/'build.csv')[0]
        if not is_series:assert engine['player']==read(work/version/'driver.csv')[0]['driver']
        builds.append(engine)
        raw=read(work/version/'streams.csv')
        for q,b,a in zip(ids,streams,raw,strict=True):
            assert all(v==b[k] for k,v in a.items()if k not in labels)
            for k in labels:q[version+'_'+k]=a[k]
        for key,idx in groups.items():
            if is_series:
                meta=idx
                data={}
                for v in {'dev9','dev11',version}:
                    x=get(work,v,key)
                    for s in (0,1,-1):data[v,s]={m:x[f'{s}_{m}']for m in PROFILES}
                keys='key id family rate ref route size turns duration gap shape octaves'
                onset=float(meta['onset'])
            else:
                meta=plan[idx[0]]
                data={(v,s):get(work,v,i) for v in {'dev9','dev11',version}for s,i in idx.items()}
                keys='id delay ending align ref size duration'
                onset=float(meta['event'])*1000
            for mode in PROFILES:
                tags={k:meta[k]for k in keys.split()}
                tags.update(mode=mode,build=version)
                fixed=data['dev9',0][mode]
                own=data[version,0][mode]
                for sign in (0,-1,1):
                    x=data[version,sign][mode]
                    y=data['dev11',sign][mode]
                    np.testing.assert_array_equal(y[:,[0,30,31,32,33]],x[:,[0,30,31,32,33]])
                    before=x[:,30]<onset*.001-256/int(meta['rate'])
                    np.testing.assert_array_equal(x[before,:30],own[before,:30])
                    for k in np.flatnonzero((x[:,:30]!=y[:,:30]).any(axis=1)):
                        changes.append(dict(**tags,sign=sign,j=k,ms=1000*x[k,30]-onset,
                            end_ms=1000*x[k,30]-float(meta['end'])*(1 if is_series else 1000),
                            hz11=y[k,2],hz=x[k,2],target11=y[k,3],target=x[k,3],
                            changed_rings=int(not np.array_equal(y[k,6:30],x[k,6:30]))))
                    if not sign:continue
                    if is_series:
                        d='continue' if float(meta['prior_step'])*sign>0 else 'reverse'
                        row=dict(**tags,sign=sign,direction=d,**arms(meta,x,fixed,own,sign))
                    else:
                        row=dict(**tags,sign=sign,**counts(plan[idx[sign]],x,fixed,own))
                    trials.append(row)
                x,y=data[version,-1][mode],data[version,1][mode]
                pair=signed(meta,fixed,x,y) if is_series else combined(meta,x,y,fixed)
                pairs.append(dict(**tags,**pair))
        for label in (['all'] if is_series else sorted({r['id'] for r in plan})):
            batch=[(x,y) for x,y in zip(streams,raw)if is_series or x['id']==label]
            coverage.append(dict(build=version,id=label,streams=len(batch),frames=sum(int(x['frames'])for x,y in batch),
                changed_streams=sum(x['stream']!=y['stream'] for x,y in batch),
                changed_detection_streams=sum(x['detection']!=y['detection'] for x,y in batch),
                changed_ring_streams=sum(x['rings']!=y['rings'] for x,y in batch),
                changed_callbacks=sum(z['build']==version and (is_series or z['id']==label)for z in changes)))
            print(panel,coverage[-1])
    summarize_rows=aggregate if is_series else summarize
    prefix='baseline-' if len(versions)==2 else ''
    for fn,rows in [('builds.csv',builds),('coverage.csv',coverage),('streams.csv.gz',ids),('changes.csv.gz',changes),
                    ('arms.csv.gz',trials),('pairs.csv.gz',pairs),('summary.csv',summarize_rows(trials)),('contrast.csv',summarize_rows(pairs))]:
        if fn not in ('coverage.csv','streams.csv.gz','changes.csv.gz'):
            expected=[r for r in load(old/fn)if r['build'] in ('dev10','dev11')]
            actual=[{k:str(v)for k,v in q.items()}for q in rows if q['build']!='dev12']
            assert expected==actual,fn
        save(out/(prefix+fn),rows)
if __name__=='__main__':score(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:])
