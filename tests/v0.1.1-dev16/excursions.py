"""Direct replay at all newly adverse movements of the six-size checks."""
from paired16 import *
def single(row):
    r=next(r for r in roster if r['id']==row['id'])
    sr=r['rate']
    pad=row['pad']
    add=round(pad*{44100:1050,48000:1144}[sr]/9)
    guide_name='fixed' if row['path']=='through' else 'dry'
    name=f"{guide_name}_0_{pad}_{row['mode']}"
    with np.load(dest('15','controls',r['index']))as d:raw_guide=d[name]
    case=dict(r,pad_index=0,amount=row['amount'])
    for path,x,nom,t,warp,target,gain,lead,*_ in p.prepare(A,catalog[r['id']],case):
        if path!=row['path']:continue
        payload=np.pad(x,(add,0)).tobytes()
        assert sha(payload)==row['pcm']
        out={k:row[k] for k in 'panel id mode path amount pad pcm'.split()}
        for v in ['15','16']:
            raw=subprocess.check_output([W/('dev'+v)/'probe',str(sr),str(r['ref']),row['mode'],'mic'],input=payload)
            assert sha(raw)==row['stream'+v]
            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
            ts=a[:,0]/sr-(lead+add/sr)
            guide=p.c.near_at(ts,raw_guide,np.interp(ts,t,warp))
            y=p.rec.as_cents(a,nom)
            stop=p.CURVES[path][0][-1]
            q,arrival,j=rate(ts,stop,np.interp(ts,t,target),y,guide,r['drift'],row['amount'])
            q['unresolved']=int(q['over1_run']and not q['terminal3'])
            for metric in metrics:assert row[metric+v]==q[metric]
            for metric in metrics+['arrival_ms','departure_ms','peak_after','outside_after_ms','inside','suffix_n']:
                out[metric+v]=q[metric]
        return out
    raise AssertionError(row['path'])
if __name__=='__main__':
    jobs=[]
    for name in ['cross-15','extra']:
        d=pd.read_csv(V/(name+'.csv.gz'))
        loss=(d.eligible_after15>d.eligible_after16)|(d.departed15<d.departed16)|(d.unresolved15<d.unresolved16)|(d.over5_run15<d.over5_run16)|(d.hold15>d.hold16)|(d.terminal315>d.terminal316)
        jobs+=d[loss].assign(panel=name).to_dict('records')
    with Pool(int(os.environ['JOBS']))as pool:
        a=pd.DataFrame(pool.map(single,jobs))
    a.to_csv(V/'adverse.csv',index=False)
    for k,b in a.groupby('panel'):
        f=b[(b.departed16>b.departed15)&(b.amount.abs()<=1)]
        print(k,len(b),'new fine departures',len(f),'under or at 0.5, 1 cent',sum(f.peak_after16<=.5),sum(f.peak_after16<=1),f.peak_after16.describe(),flush=True)
