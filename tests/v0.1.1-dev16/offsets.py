"""Stress original and displaced notes at three gains with their own fixed dev15 dry guides."""
from paired16 import *
import json
def probe(job):
    i,offset=job
    dest=W/f'offsets-{i}-{offset}.json'
    if dest.exists():return json.loads(dest.read_text())
    r=roster[i];sr=r['rate'];z=catalog[r['id']]
    assert float(z['available_ms'])/1000>p.END*2**((r['off']+offset+abs(r['amount']))/1200)
    rows=[];guide={}
    for sign in [1,-1]:
        amount=abs(r['amount'])*sign
        for path,x,nom,t,warp,target,gain,lead,*_ in p.prepare(A,z,dict(r,off=r['off']+offset,amount=amount)):
            dry=path in ('dry','fixed')
            if dry and sign==-1:continue
            for mode in p.MODES:
                for scale in (1,.8,.5):
                    payload=(x*scale).astype('<f4').tobytes()
                    data=dict(id=r['id'],path=path,mode=mode,gain=scale,shift=offset,amount=0 if dry else amount,pcm=sha(payload))
                    k=mode,scale,path in ('fixed','through')
                    for v in ['15','16']:
                        raw=subprocess.check_output([W/('dev'+v)/'probe',str(sr),str(r['ref']),mode,'mic'],input=payload)
                        a=np.loadtxt(io.BytesIO(raw),delimiter=',')
                        data['hash'+v]=sha(raw)
                        ts=a[:,0]/sr-lead
                        y=p.rec.as_cents(a,nom)
                        if v=='15':
                            base=a
                            if dry:guide[k]=y
                        else:
                            np.testing.assert_array_equal(np.delete(base,2,axis=1),np.delete(a,2,axis=1))
                            data['edits']=int((a[:,2]!=base[:,2]).sum())
                        ref=p.c.near_at(ts,guide[k],np.interp(ts,t,warp))
                        q=rate(ts,p.CURVES[path][0][-1],np.interp(ts,t,target),y,ref,r['drift'],4 if dry else amount)[0]
                        q['unresolved']=int(q['over1_run'] and not q['terminal3'])
                        data.update({f+v:q[f] for f in metrics+['absolute_c','arrival_ms']})
                    rows.append(data)
    dest.write_text(json.dumps(rows,default=float))
    return rows
if __name__=='__main__':
    jobs=[(r['index'],off)for r in roster if r['id'] in ('plk_eg_041_014','plk_cg_058_014','plk_han_064_013','plk_acc_062_008') for off in (-63,-23,19,31)]
    assert len(jobs)==16
    with Pool(int(os.environ['JOBS']))as pool:
        rows=[r for listing in pool.map(probe,jobs)for r in listing]
    pd.DataFrame(rows).to_csv(V/'offsets.csv.gz',index=False)
