"""Replay 48 AM turns and a 24-source disjoint follow-up against frozen controls."""
from panel import *
from collections import defaultdict
import gzip
sys.path.insert(0,str(DEV/'tests/release17/motion'))
import recorded_holdout as extra
from review import BASE, hops
from eligibility import START_STOP, run

PANELS=('primary','disjoint')
COLUMNS=('ts_cue_s','guide_c','fixed_c','measured_c')
KEYS=('id','profile','path')


def capture_one(item,bank,exe):
    name,params=item
    row,ref,off,sr,sign=params
    nominal,clock,am,synth=c.render_source(bank,row,off,ref,sr)
    moves=[('dry',.3,.3,0), ('fixed',.3,.3,0), ('trough',.4,.6,3*sign),
           ('fast',.36,.44,18*sign), ('slow',.22,.78,12*sign), ('late',.68,.80,5*sign)]
    controls={}
    for path,start,stop,amp in moves:
        if name=='disjoint' and path not in ('dry','fixed','late'):continue
        curve=np.interp(clock,[start,stop],[0,amp])
        pcm,mapped=synth(curve,path!='dry')
        for mode,digest,h,a in c.traces(exe,pcm,sr,ref):
            t=a[:,0]/sr-c.LEAD
            x=rec.as_cents(a,nominal)
            if amp:
                np.testing.assert_array_equal(a[t<start],controls['fixed',mode][t<start])
            else:
                controls[path,mode]=a
            at=np.interp(t,clock,mapped)
            def guide(label):
                return c.near_at(t,rec.as_cents(controls.get((label,mode),a),nominal),at)
            y=np.interp(t,clock,curve)
            base=guide('fixed')
            stats=c.score(t,x,base,guide('dry'),y,np.interp(t,clock,am),float(row['ref_delta_c']),start,stop,amp)
            key=row['id'],mode,path
            metrics=dict(panel=name,id=row['id'],mode=mode,path=path,family=row['family'],pcm_sha256=digest,
                         stream_sha256=h,amount=amp,**stats)
            keep=t>=.2
            vals=np.round(np.array([t,y,base,x])[:,keep],6)
            yield key,metrics,vals


def backward(trace,base,t,guide,offset,start,stop,amp,mask):
    valid=(abs(base-offset)<=50)&(abs(trace-guide-offset)<=50)&mask
    post=valid&(t>=stop+.1)
    pair=valid&(t>=start)
    pairs=pair[:-1]&pair[1:]
    delta=trace-base
    error=delta-guide
    sign=np.sign(amp)
    close=abs(error)<=min(1.,abs(amp)/4)
    step=sign*np.diff(delta)
    return dict(cross=int(run(pair&(sign*delta>=abs(amp)/2))),
                hit3=int(run(post&close)),last3=int(np.all(post[-3:]&close[-3:])),
                final_eligible=int(np.all(post[-3:])),n_pairs=sum(pairs),
                jumps5=sum(pairs&(abs(np.diff(error))>5)),
                reverse5=sum(pairs&(step< -5)),end_eligible=sum(post),
                end_matched=sum(post&close),end_error=c.num(sum(abs(error[post]))),
                over5=sum(post&(abs(error)>5)))


def score(args,exe):
    before={(r['id'],r['mode'],r['path']):r for r in rec.read(OLD/'composite-trials.csv')+
            [z for z in rec.read(OLD/'disjoint-trials.csv')if z['version']=='v017']}
    tape=hops(BASE/'composite-hops.csv.gz',COLUMNS,KEYS)
    baseline=hops(OLD/'composite-hops.csv.gz',COLUMNS,KEYS)
    catalog={r['id']:float(r['ref_delta_c']) for r in rec.read(args.audio/'catalog.csv')}
    rows=[]
    details=[]
    items=[('primary',p)for p in c.choose(args.audio)]
    items.extend(('disjoint',(r,ref,off,sr,sign)) for r,group,ref,off,sr,sign in extra.choose(args.audio))
    if args.standard:
        c.MODES=('standard',)
    if args.quick:
        selected={z['id'] for z in rec.read(OLD/'branch-streams.csv')if 'id' in z}
        selected.update(z['id']for z in before.values() if z['id'].startswith('ext_chromaticharmonica'))
        items=[z for z in items if z[1][0]['id']in selected or z[0]=='disjoint' and z[1][0]['id'] in
               {r['id']for r in before.values()if r['path']=='late' and r['settle_ms']}]
    with ThreadPoolExecutor(args.workers)as pool:
        for ii,batch in enumerate(pool.map(lambda item:list(capture_one(item,args.audio,exe)),items)):
            for k,r,values in batch:
                old=before[k]
                assert r['pcm_sha256']==old['pcm_sha256']
                if args.verify:
                    assert r['stream_sha256']==old['stream_sha256'],k
                r['changed']=int(r['stream_sha256']!=old['stream_sha256'])
                rows.append(r)
                if r['panel']=='disjoint' or not r['amount']:continue
                t,g,b,x=tape[k]
                _,_,_,y=baseline[k]
                np.testing.assert_array_equal(values[:2],tape[k][:2])
                z=values[3]
                offset=catalog[k[0]]
                common=(abs(x-g-offset)<=50)&(abs(y-g-offset)<=50)&(abs(z-g-offset)<=50)
                for v,a in [('v017',y),('current',z)]:
                    stats=backward(a,b,t,g,offset,*START_STOP[k[-1]],r['amount'],common)
                    details.append(dict(version=v,id=k[0],mode=k[1],path=k[2],family=r['family'],**stats))
            if (ii+1)%12==0:print(ii+1,len(items),flush=True)
    rec.csv_write(args.out/'legacy-trials.csv',rows)
    rec.csv_write(args.out/'legacy-pairs.csv',details)
    by_group=defaultdict(list)
    for r in details:
        for f in ('all','path','family','mode'):
            by_group[f,r.get(f,'all'),r['version']].append(r)
    scores=[]
    for (f,name,v),batch in sorted(by_group.items()):
        q=dict(group=f,name=name,version=v,n=len(batch),
               **{k:c.num(sum(r[k]for r in batch))for k in list(batch[0])[5:]})
        if f=='all':print(q)
        scores.append(q)
    rec.csv_write(args.out/'legacy-summary.csv',scores)
    totals=[]
    for panel in PANELS:
        new=[r for r in rows if r['panel']==panel]
        for v,batch in [('v017',[before[r['id'],r['mode'],r['path']]for r in new]),('current',new)]:
            fixed=[z for z in batch if z['path']=='fixed']
            moving=[z for z in batch if z['path']in START_STOP]
            if not moving:continue
            total=dict(panel=panel,version=v,turns=len(moving),cross=sum(bool(z['cross_ms'])for z in moving),
                       hit3=sum(bool(z['settle_ms'])for z in moving),
                       **{k:sum(int(z[k])for z in fixed)for k in ('valley_frames','valley_blank','valley_off',
                                                             'valley_paired','valley_over5_vs_dry')})
            totals.append(total)
            print(total)
    rec.csv_write(args.out/'legacy-total.csv',totals)
    if not (args.standard or args.quick):
        assert len(rows)==1080 and len(details)==1152
        assert [totals[i]['hit3'] for i in (0,2)]==[106,12]
        if args.verify:
            assert (scores[0]['reverse5'],scores[0]['hit3'],scores[0]['last3'])==(122,106,18)
    (args.out/'legacy-identity.json').write_text(json.dumps(dict(core=rec.digest(args.core),
        probe=rec.digest(exe),script=rec.digest(Path(__file__)),cases=len(rows)),indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('app','audio','out','core'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--verify',action='store_true')
    p.add_argument('--quick',action='store_true')
    p.add_argument('--standard',action='store_true')
    p.add_argument('--workers',type=int,default=2)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory()as tmp:
        score(args,c.driver(args.app,args.core,Path(tmp)))
