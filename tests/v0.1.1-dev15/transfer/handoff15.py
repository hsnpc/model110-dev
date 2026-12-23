"""Native movement around the last fork and matched late support after a true turn."""
from plateau15 import Path,np,read,save,PROFILES,sys
from measure import pitch
from directions import triple
from collections import defaultdict

def stages(r,x,g,sign,control):
    ms=x[:,30]*1000-float(r['onset'])
    c=pitch(x,g)
    ok=abs(c-x[:,32])<=50
    d=np.diff(c)
    same=(x[1:,3]==x[:-1,3])&ok[:-1]&ok[1:]
    effect=np.interp(x[:,31],control[:,31],control[:,32],left=np.nan,right=np.nan)
    ref=pitch(control,g)
    ref=np.where(abs(ref-control[:,32])<=50,ref,np.nan)
    neutral=np.interp(x[:,31],control[:,31],ref,left=np.nan,right=np.nan)-effect
    err=np.where(ok,c-x[:,32]-neutral,np.nan)
    # At the hold branch the previous turn is the last nonzero direction.
    direction=sign if sign else np.sign(float(r['prior_step']))
    steps={}
    for start,stop in ((0,100),(100,240),(240,400),(0,400)):
        ends=(ms[1:]>=start)&(ms[1:]<stop)
        valid=same&ends
        raw=d[valid]
        shared=valid[1:]&valid[:-1]
        flip=shared&(d[1:]*d[:-1]<0)
        extremum=np.minimum(abs(d[1:]),abs(d[:-1]))
        row=dict(planned=sum(ends),same=sum(valid),variation=sum(abs(raw)),net=sum(direction*raw),
                 against1=sum(direction*raw< -1),against5=sum(direction*raw< -5),
                 triples=sum(shared),flip1=sum(flip&(extremum>1)),flip3=sum(flip&(extremum>3)),flip5=sum(flip&(extremum>5)))
        for n in (2,3,4):
            # Consecutive supported steps can include a small change of direction.
            mask=np.lib.stride_tricks.sliding_window_view(valid,n).all(axis=1)
            retreat=-direction*(c[n:]-c[:-n])[mask]
            row[f'windows{n}']=len(retreat)
            for threshold in (1,3,5):
                row[f'retreat{n}_over{threshold}']=sum(retreat>threshold)
        steps[f'{start}-{stop}']=row
    follow={}
    if sign:
        age=ms-float(r['duration'])
        limit=min(1.,float(r['size'])/4)
        for stop in (600,900,1200):
            pts=np.flatnonzero((age>=100)&(age<=stop))
            enough=age[-1]>=stop
            usable=np.isfinite(err[pts])
            valid=bool(enough and len(pts)>=3 and usable[-3:].all())
            inside=abs(err[pts])<=limit
            arrived=triple(inside)
            after=np.arange(len(pts))>(arrived[0] if len(arrived) else len(pts))
            outside=usable&~inside
            departed=bool(len(triple(after&outside)))
            breach=bool(len(triple(after&(abs(err[pts])>1.))))
            confirmed=bool(valid and inside[-3:].all())
            follow[stop]=dict(extended=int(enough),terminal_support=int(valid),incomplete=int(not valid),
                 terminal=int(confirmed),end_over1=int(valid and abs(err[pts[-1]])>1.),
                 arrived=int(len(arrived)>0 and enough),eligible=int(enough and len(triple(usable&after))>0),
                 departed=int(enough and departed),breach=int(enough and breach),
                 confirmed_return=int(breach and confirmed),unresolved_complete=int(breach and valid and not confirmed),
                 unsupported_end=int(enough and breach and not valid))
    return steps,follow

def totals(rows):
    for col in ('all','shape','family','mode','sign','fork','gap','id'):
        groups=defaultdict(list)
        for r in rows:groups[r['build'],r['window'],r.get(col,'all')].append(r)
        for (build,window,key),batch in groups.items():
            z=dict(build=build,window=window,axis=col,point=key,n=len(batch))
            for field in list(batch[0])[list(batch[0]).index('window')+1:]:
                z[field]=sum(r[field]for r in batch)
            yield z

def run(work,out,versions,prefix):
    for panel in ('fresh','release'):
        plan=read(out/panel/'plan.csv')
        events=[];recovery=[]
        for r in plan:
            stamps={k:r[k]for k in ('key','id','family','shape','gap','size','rate','route')}
            for v in versions:
                with np.load(work/panel/v/(r['key']+'.npz')) as q:
                    arrays=dict(q)
                for mode in PROFILES:
                    # Keep the dev14 no-motion guide fixed across versions.
                    if v=='dev14':control=arrays['0_'+mode]
                    else:
                        with np.load(work/panel/'dev14'/(r['key']+'.npz'))as q:control=q['0_'+mode]
                    for s in (0,-1,1):
                        trajectory='plateau' if not s else 'continue' if s*float(r['prior_step'])>0 else 'reverse'
                        z=dict(build=v,**stamps,mode=mode,sign=s,fork=trajectory)
                        steps,tail=stages(r,arrays[f'{s}_{mode}'],float(r['grid']),s,control)
                        events.extend(dict(**z,window=w,**m)for w,m in steps.items())
                        recovery.extend(dict(**z,window=w,**m)for w,m in tail.items())
        for label,rows in (('handoff',events),('follow',recovery)):
            save(out/panel/(prefix+label+'.csv.gz'),rows)
            save(out/panel/(prefix+label+'-summary.csv'),list(totals(rows)))
if __name__=='__main__':
    final=sys.argv[3]=='final'
    run(Path(sys.argv[1]),Path(sys.argv[2]),['dev13','dev14']+(['dev15']if final else []),''if final else 'baseline-')
