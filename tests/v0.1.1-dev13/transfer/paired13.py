"""Compare signed, common-mode and source-clock responses on both real multi-turn panels."""
from panel13 import *
from collections import defaultdict
from itertools import groupby
from score_boundary import counts,combined,summarize
from timbre_score import score as shelf_score
from check_capture import check

def get(work,version,index):
    with np.load(work/version/(str(index)+'.npz'))as f:return dict(f)

def direction(version,r,mode,fixed,b):
    g=float(r['grid'])
    # Use the control's source position. The two signs have different playback clocks.
    clock=fixed[:,31]
    ms=1000*fixed[:,30]-float(r['onset'])
    def sample(sign):
        a=b[str(sign)+'_'+mode]
        return aligned(a,g,clock),np.interp(clock,a[:,31],a[:,33])
    ep,up=sample(1)
    em,down=sample(-1)
    neutral,_=sample(0)
    # Raw displacement of the two arms is the programmed move plus tuning error.
    want=.5*(up-down)
    error=.5*(ep-em)
    output=want+error
    bias=.5*(ep+em)-neutral
    for lo,hi in [(0,100),(100,240),(240,300)]:
        sel=(ms>=lo)&(ms<hi)&(want>0.)
        good=sel&np.isfinite(error)
        ctrl=good&np.isfinite(bias)
        yield dict(build=version,key=r['key'],id=r['id'],family=r['family'],mode=mode,shape=r['shape'],
                   size=r['size'],turns=r['turns'],window=f'{lo}-{hi}',scheduled=sum(sel),paired=sum(good),
                   opposite=sum(good&(output<0)),flat=sum(good&(output==0)),absolute=sum(abs(error[good])),
                   opposed_cents=sum(abs(output[good&(output<0)])),both_with_zero=sum(ctrl),
                   common_bias=sum(abs(bias[ctrl])))

def analyze(rows):
    for axis in ('all','family','size','shape','mode','turns'):
        subsets=defaultdict(list)
        for r in rows:subsets[r['build'],r['window'],r.get(axis,'all')].append(r)
        for (v,w,key),batch in subsets.items():
            a=dict(build=v,window=w,axis=axis,value=key)
            for f in list(batch[0])[list(batch[0]).index('scheduled'):]:a[f]=sum(q[f]for q in batch)
            a['mae']=a['absolute']/a['paired'] if a['paired'] else ''
            a['bias_mae']=a['common_bias']/a['both_with_zero'] if a['both_with_zero'] else ''
            yield a

def score(work,out,panel,versions):
    work=work/panel
    out=out/panel
    regular=panel!='boundary'
    plan=read(out/'plan.csv')
    labels=['stream','detection','rings']
    streams=read(work/'dev11/streams.csv')
    ids=[{k:v for k,v in q.items()if k not in labels} for q in streams]
    assert len(ids)==dict(series=1728,unseen=864,boundary=1296)[panel]
    builds=[];trials=[];pairs=[];changes=[];coverage=[];directions=[]
    groups=defaultdict(dict)
    if regular:
        for r in plan:groups[r['key']]=r
    else:
        for idx,r in enumerate(plan):groups[r['id'],r['delay'],r['align'],r['ref']][int(r['sign'])]=idx
    ref='dev11' if panel=='unseen' else 'dev9'
    for version in versions:
        engine=read(work.parent/('series' if panel=='boundary' else panel)/version/'build.csv')[0]
        if not regular:assert engine['player']==read(work/version/'driver.csv')[0]['driver']
        builds.append(engine)
        raw=read(work/version/'streams.csv')
        for q,b,a in zip(ids,streams,raw,strict=True):
            assert all(v==b[k] for k,v in a.items()if k not in labels)
            for k in labels:q[version+'_'+k]=a[k]
        for key,idx in groups.items():
            if regular:
                meta=idx
                data={}
                for v in {ref,'dev11',version}:
                    x=get(work,v,key)
                    for s in (0,1,-1):data[v,s]={m:x[f'{s}_{m}']for m in PROFILES}
                keys='key id family rate ref route size turns duration gap shape octaves'
                onset=float(meta['onset'])
            else:
                meta=plan[idx[0]]
                data={(v,s):get(work,v,i) for v in {ref,'dev11',version}for s,i in idx.items()}
                keys='id delay ending align ref size duration'
                onset=float(meta['event'])*1000
            for mode in PROFILES:
                tags={k:meta[k]for k in keys.split()}
                tags.update(mode=mode,build=version)
                fixed=data[ref,0][mode]
                own=data[version,0][mode]
                if regular:directions.extend(direction(version,meta,mode,fixed,{f'{s}_{mode}':data[version,s][mode] for s in (0,-1,1)}))
                for sign in (0,-1,1):
                    x=data[version,sign][mode]; y=data['dev11',sign][mode]
                    np.testing.assert_array_equal(y[:,[0,30,31,32,33]],x[:,[0,30,31,32,33]])
                    before=x[:,30]<onset*.001-256/int(meta['rate'])
                    np.testing.assert_array_equal(x[before,:30],own[before,:30])
                    for k in np.flatnonzero((x[:,:30]!=y[:,:30]).any(axis=1)):
                        changes.append(dict(**tags,sign=sign,j=k,ms=1000*x[k,30]-onset,hz11=y[k,2],hz=x[k,2],
                            target11=y[k,3],target=x[k,3],changed_rings=int(not np.array_equal(y[k,6:30],x[k,6:30]))))
                    if not sign:continue
                    if regular:
                        d='continue' if float(meta['prior_step'])*sign>0 else 'reverse'
                        row=dict(**tags,sign=sign,direction=d,**arms(meta,x,fixed,own,sign))
                    else:row=dict(**tags,sign=sign,**counts(plan[idx[sign]],x,fixed,own))
                    trials.append(row)
                x,y=data[version,-1][mode],data[version,1][mode]
                pair=signed(meta,fixed,x,y) if regular else combined(meta,x,y,fixed)
                pairs.append(dict(**tags,**pair))
        for label in (['all'] if regular else sorted({r['id'] for r in plan})):
            batch=[(x,y) for x,y in zip(streams,raw)if regular or x['id']==label]
            coverage.append(dict(build=version,id=label,streams=len(batch),frames=sum(int(x['frames'])for x,y in batch),
                changed_streams=sum(x['stream']!=y['stream'] for x,y in batch),
                changed_detection_streams=sum(x['detection']!=y['detection'] for x,y in batch),
                changed_ring_streams=sum(x['rings']!=y['rings'] for x,y in batch),
                changed_callbacks=sum(z['build']==version and (regular or z['id']==label)for z in changes)))
            print(panel,coverage[-1],flush=True)
    reduce=aggregate if regular else summarize
    prefix='baseline-' if len(versions)==2 else ''
    for fn,rows in [('builds.csv',builds),('coverage.csv',coverage),('streams.csv.gz',ids),('changes.csv.gz',changes),
                    ('arms.csv.gz',trials),('pairs.csv.gz',pairs),('summary.csv',reduce(trials)),('contrast.csv',reduce(pairs)),
                    ('direction.csv.gz',directions),('signed.csv',list(analyze(directions)))]:
        if panel!='unseen' and fn not in ('streams.csv.gz','changes.csv.gz','direction.csv.gz','signed.csv'):
            expected=[r for r in load(PREV/panel/fn)if r['build'] in ('dev11','dev12')]
            actual=[{k:str(v)for k,v in q.items()}for q in rows if q['build']!='dev13']
            assert expected==actual,fn
        save(out/(prefix+fn),rows)
if __name__=='__main__':
    work,out=map(Path,sys.argv[1:3])
    versions=['dev11','dev12']+(['dev13']if sys.argv[3]=='final' else [])
    for panel in sys.argv[4:]:
        if panel=='timbre':shelf_score(work/panel,out/panel,versions)
        elif panel=='verify':check(work,versions if len(versions)==2 else ['dev13'])
        else:score(work,out,panel,versions)
