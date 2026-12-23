"""First leg crossing, reversal latency and failures on a fixed dry reference."""
import sys
from directions import (Path,read,save,np,PROFILES,GAPS,START,FIRST_END,SECOND,
                        triple,dry_reference,sha)

def metrics(x,ref,d,size,gap):
    t,y,move=x[:,6],x[:,7],x[:,8]
    back=FIRST_END+gap/1e3
    post=back+SECOND
    use=(t>=START)&(t<(1.24 if t[-1]>1.1 else 1.02))
    ok=use & (abs(ref)<=50) & (abs(y-move)<=50)
    signed=d*(y-ref)
    err=abs(y-ref-move)
    first=np.flatnonzero(ok & (t<post) & (signed>=size*.5))
    reverse=np.flatnonzero(ok & (t>=back) & (signed<=size*.2) &
                           (t>(t[first[0]] if len(first) else 2.)))
    left=(START+FIRST_END)/2
    right=back+SECOND/2
    ms=lambda a,when:round((t[a[0]]-when)*1e3,5) if len(a) else ''
    inside=ok & (t>=post) & (err<=min(1.,size/4))
    arrivals=triple(inside)
    follow=ok & (t>(t[arrivals[0]] if len(arrivals) else 2.))
    return dict(n=int(use.sum()),support=int((use & (abs(ref)<=50)).sum()),
                missing=int((use&~np.isfinite(y)).sum()),coarse=int((use&(abs(y-move)>50)).sum()),
                valid=int(ok.sum()),above5=int((ok & (err>5)).sum()),abs_sum=float(err[ok].sum()),
                first=int(bool(len(first))),late_first=int(bool(len(first) and t[first[0]]>=back)),
                first_delay_ms=ms(first,left),return_seen=int(bool(len(reverse))),
                return_delay_ms=ms(reverse,right),end_first_leg_missed=int(not len(first) or t[first[0]]>=back),
                arrival=int(bool(arrivals.size)),arrival_ms=ms(arrivals,post),
                eligible=int(bool(triple(follow).size)),departed=int(bool(triple(follow&~inside).size)),
                terminal=int(inside[use][-3:].all()))

def report(work,out,tag):
    extended=out.name=='long-pause'
    plan={r['id']:r for r in read(out/'plan.csv')}
    versions=['dev9'] if tag=='dev9' else ['dev9','dev10']
    labels=read(work/'dev9/streams.csv')
    records=[dict(id=r['id'],family=r['family'],direction=r['direction'],gap=r['gap'],
                  mode=r['mode'],tag=r['tag'],pcm=r['pcm'],pad=r['pad'],frames=r['frames']) for r in labels]
    groups=[];edits=[]
    for v in versions:
        streams=read(work/v/'streams.csv')
        for i,(s0,s) in enumerate(zip(labels,streams,strict=True)):
            assert all(s[k]==s0[k] for k in s if k!='stream')
            records[i][v]=s['stream']
        for name,row in plan.items():
            with np.load(work/'dev9'/(name+'.npz'))as a,np.load(work/v/(name+'.npz'))as b:
                assert len(a)==len(b)==(15 if extended else 21)
                for item in (r for r in records if r['id']==name):
                    z=item['tag']
                    m=item['mode']
                    x=b[z];base=a[z]
                    assert len(x)==int(item['frames'])
                    np.testing.assert_array_equal(np.delete(base,[2,7],axis=1),np.delete(x,[2,7],axis=1))
                    d,gap=int(item['direction']),int(item['gap'])
                    dry=a['0_0_'+m]
                    ref=dry_reference((dry[:,6],dry[:,7]),x[:,9])
                    meta=dict(id=name,family=row['family'],size=row['size'],older=row['older'],
                              mode=m,direction=d,gap=gap)
                    for j in np.flatnonzero(x[:,2]!=base[:,2]):
                        edits.append(dict(**meta,index=j,ms=x[j,6]*1e3,dev9=base[j,7],dev10=x[j,7],
                                          dry=ref[j]+x[j,8],partial=x[j,10]+x[j,8]))
                    if d:
                        for guide,vals in (('dry',ref),('partial',x[:,10])):
                            groups.append(dict(**meta,build=v,guide=guide,
                                               **metrics(x,vals,d,float(row['size']),gap)))
    save(out/'builds.csv',[read(work/v/'build.csv')[0]for v in versions])
    save(out/'streams.csv.gz',records)
    save(out/'trials.csv.gz',groups)
    save(out/'changed.csv',edits)
    summary=[]
    for v in versions:
        for guide in ('dry','partial'):
            population=[z for z in groups if z['guide']==guide and z['build']==v]
            assert len(population)==(576 if extended else 864)
            for key in ('all','family','direction','mode','gap','size','older'):
                for value in sorted({z.get(key,'all') for z in population}):
                    group=[z for z in population if z.get(key,'all')==value]
                    row=dict(build=v,guide=guide,group=key,label=value,trials=len(group))
                    for k in ('n','support','missing','coarse','valid','above5','first','late_first',
                              'end_first_leg_missed','return_seen','arrival','eligible','departed','terminal'):
                        row[k]=sum(z[k] for z in group)
                    row['mae']=sum(z['abs_sum']for z in group)/row['valid'] if row['valid'] else ''
                    for field in ('first_delay_ms','return_delay_ms','arrival_ms'):
                        vals=[z[field] for z in group if z[field]!='']
                        row[field+'_median']=float(np.median(vals)) if vals else ''
                        row[field+'_p90']=float(np.percentile(vals,90)) if vals else ''
                    summary.append(row)
                    if key=='all':print(row)
    save(out/'summary.csv',summary)
    print('Changed',len(edits),'individual pitch samples from dev9')

if __name__=='__main__':
    report(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
