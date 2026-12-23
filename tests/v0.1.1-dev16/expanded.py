"""Complete all nine starts of affected source/path/size cells, both signs and all settings."""
from paired16 import *
def render_extra(job):
    i,requested=job
    r=roster[i];sr=r['rate']
    alpha={float(a)for _,a in requested}
    paths={path for path,_ in requested}
    guides=load('15','controls',i)
    rows=[]
    for magnitude in sorted(alpha):
        for sign in (-1,1):
            amount=sign*magnitude
            for path,x,nom,t,warp,target,gain,lead,*_ in p.prepare(A,catalog[r['id']],dict(r,pad_index=0,amount=amount)):
                if path not in paths or (path,magnitude) not in requested:continue
                for pad in range(9):
                    if pad==r['pad_index']:continue
                    add=round(pad*{44100:1050,48000:1144}[sr]/9)
                    payload=np.pad(x,(add,0)).tobytes()
                    for m in p.MODES:
                        row=dict(id=r['id'],family=r['family'],amount=amount,path=path,mode=m,pad=pad,pcm=sha(payload))
                        for v in ['15','16']:
                            raw=subprocess.check_output([W/('dev'+v)/'probe',str(sr),str(r['ref']),m,'mic'],input=payload)
                            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
                            if v=='15':
                                base=a
                                ts=a[:,0]/sr-(lead+add/sr)
                                ref='fixed' if path=='through' else 'dry'
                                guide=p.c.near_at(ts,guides[f'{ref}_0_{pad}_{m}'],np.interp(ts,t,warp))
                            else:
                                np.testing.assert_array_equal(np.delete(base,2,axis=1),np.delete(a,2,axis=1))
                                row['edits16']=sum(a[:,2]!=base[:,2])
                            y=p.rec.as_cents(a,nom)
                            q=rate(ts,p.CURVES[path][0][-1],np.interp(ts,t,target),y,guide,r['drift'],amount)[0]
                            q['unresolved']=int(q['over1_run']and not q['terminal3'])
                            row.update({f+v:q[f]for f in metrics+['absolute_c','arrival_ms']})
                            row['stream'+v]=sha(raw)
                        rows.append(row)
    pd.DataFrame(rows).to_csv(W/f'extra-{i}.csv',index=False)
    return rows
if __name__=='__main__':
    data=pd.read_csv(V/'cross-15-changes.csv')
    jobs=[]
    for i,r in enumerate(roster):
        b=data[(data.id==r['id'])&(data.amount.abs()!=abs(r['amount']))]
        if not b.empty:jobs.append((i,set(zip(b.path,b.amount.abs()))))
    print('New movements per build',sum(48*len(x)for _,x in jobs),flush=True)
    with Pool(int(os.environ['JOBS']))as pool:
        rows=[r for b in pool.imap_unordered(render_extra,jobs)for r in b]
    assert len(rows)==sum(48*len(x)for _,x in jobs)
    if rows:pd.DataFrame(rows).sort_values(['id','amount','path','pad','mode']).to_csv(V/'extra.csv.gz',index=False)
