"""Use dev15 side-channel data only after validating every full-stream digest."""
from paired16 import *
def measure(i):
    data=load('trace','hist',i)
    rows=[]
    for meta,k,t,stop,move,ref,drift,ds,_ in trials(i,['15','16'],'history','legacy'):
        y=ds[0][k]
        d=data[k]
        q,a,j=rate(t,stop,move,y,ref,drift,meta['amount'])
        delta=ds[1][k]-y
        z=np.zeros(len(t),bool)
        if q['departed']:
            end=np.abs((t-stop)*1e3-q['departure_ms']).argmin()
            z[end-2:end+1]=True
        for l in np.flatnonzero(z|(np.isfinite(delta)&(delta!=0))):
            trace=d[l]
            ok=trace[18]==1
            raw,det,med,lock,fused,kal,valid,agree=trace[19:27]
            adj=trace[3]-kal
            def offset(val):return val+adj+y[l] if ok else np.nan
            rows.append(dict(**meta,ms=(t[l]-stop)*1000,sample=trace[0],departure=int(z[l]),unresolved=int(q['over1_run']and not q['terminal3']),
                expected=ref[l]+move[l],raw=offset(raw),limited=offset(det),limiter_effect=det-raw if ok else np.nan,
                median=offset(med),lock=offset(lock) if valid else np.nan,phase_agreement=agree if ok else np.nan,
                fused=offset(fused),filtered=offset(kal),velocity=trace[11],clamp_remaining=trace[7],blocked=trace[9],
                root_short=y[l]+trace[27],root_long=y[l]+trace[31],second_short=y[l]+trace[36],second_long=y[l]+trace[40],
                third_short=y[l]+trace[45],third_long=y[l]+trace[49],plateau=trace[15],partial=trace[16],fallback=trace[17],
                dev15=y[l],dev16=ds[1][k][l],delta=delta[l]))
    return rows
if __name__=='__main__':
    with Pool(int(os.environ['JOBS']))as pool:a=pd.DataFrame([r for b in pool.map(measure,range(96))for r in b])
    assert a.departure.sum()==723
    a.to_csv(V/'stages.csv.gz',index=False)
    print(a[a.delta!=0].groupby('id').size())
