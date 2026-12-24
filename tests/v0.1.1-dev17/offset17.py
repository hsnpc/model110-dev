from report17 import *
import json
def probe(job):
    i,offset=job
    sink=W/f'range9-{i}-{offset}.csv'
    if sink.exists():return pd.read_csv(sink)
    r=roster[i];sr=r['rate'];z=catalog[r['id']]
    assert float(z['available_ms'])/1000>p.END*2**((r['off']+offset+abs(r['amount']))/1200)
    rows=[]
    for sign in [1,-1]:
        amount=abs(r['amount'])*sign
        for path,x,nom,t,warp,target,gain,lead,*_ in p.prepare(A,z,dict(r,off=r['off']+offset,amount=amount)):
            dry=path in ('dry','fixed')
            if dry and sign==-1:continue
            for mode in p.MODES:
                for scale in (1,.8,.5):
                    payload=(x*scale).astype('<f4').tobytes()
                    key=(sha(payload),mode)
                    row=archive[key].copy()
                    assert row['id']==r['id'] and path==row['path'] and row['shift']==offset
                    cmd=[str(sr),str(r['ref']),mode,'mic']
                    new=subprocess.check_output([W/'final17/probe',*cmd],input=payload)
                    row['hash17']=sha(new);changed=row['hash17']!=row['hash16']
                    if dry:
                        ref=subprocess.check_output([W/'dev15/probe',*cmd],input=payload)
                        assert sha(ref)==row['hash15']
                        a=np.loadtxt(io.BytesIO(ref),delimiter=',')
                        guides[mode,scale,path=='fixed']=p.rec.as_cents(a,nom)
                    if changed:
                        a=np.loadtxt(io.BytesIO(new),delimiter=',')
                        prev=subprocess.check_output([W/'dev16/probe',*cmd],input=payload)
                        assert sha(prev)==row['hash16']
                        h=np.loadtxt(io.BytesIO(prev),delimiter=',')
                        np.testing.assert_equal(np.delete(a,2,axis=1),np.delete(h,2,axis=1))
                        ts=a[:,0]/sr-lead
                        g=p.c.near_at(ts,guides[mode,scale,path in ('through','fixed')],np.interp(ts,t,warp))
                        q,_=score(p.rec.as_cents(a,nom),ts,p.CURVES[path][0][-1],np.interp(ts,t,target),g,r['drift'],4 if dry else amount)
                    for f in metrics+['absolute_c','arrival_ms']:row[f+'17']=q[f] if changed else row[f+'16']
                    rows.append(row)
    d=pd.DataFrame(rows)
    d.to_csv(sink,index=False)
    return d
if __name__=='__main__':
    ref=pd.read_csv(V/'offsets.csv.gz')
    archive={(q['pcm'],q['mode']):q for q in ref.to_dict('records')};guides={}
    assert len(archive)==1728
    jobs=[(r['index'],off)for r in roster if r['id'] in ref.id.unique() for off in (-63,-23,19,31)]
    with Pool(int(os.environ['JOBS']))as pool:d=pd.concat(pool.map(probe,jobs))
    assert len(d)==1728
    print('Changed',sum(d.hash16!=d.hash17))
    d.to_csv(R/'controls/offsets.csv.gz',index=False)
