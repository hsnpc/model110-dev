"""Compare nine start positions at common times and both signs at equal source times."""
from paired16 import *
vs=['14','15','16']
grid=np.arange(.125,.576,.025)
def run(i):
    r=roster[i]
    inputs={}
    rows=[];pairs=[];edits=[]
    for meta,k,t,stop,move,ref,drift,ds,_ in trials(i,vs,'phase','15'):
        path=meta['path'];m=meta['mode'];amt=meta['amount'];pad=meta['pad']
        clk=ds[0][k.rsplit('_',1)[0]][1]
        at=grid+stop
        fill=lambda x,y:p.rec.interpolate(x,y,at)
        guide=fill(t,ref)
        expected=fill(t,move)
        signals=[fill(t,d[k]) for d in ds]
        aligned=[fill(clk,d[k]) for d in ds]
        inputs[path,m,amt,pad]=np.array([guide,expected,*signals,fill(clk,ref),fill(clk,move),*aligned])
        y=ds[2][k];base=ds[1][k]
        for j in np.flatnonzero((y!=base)&np.isfinite(y)):
            edits.append(dict(**meta,input_sample=round((t[j]+p.T0)*r['rate'])+round(pad*{44100:1050,48000:1144}[r['rate']]/9),
                ms=(t[j]-stop)*1000,guide=ref[j],move=move[j],dev14=ds[0][k][j],dev15=base[j],dev16=y[j]))
    for (path,m,amt,pad),x in inputs.items():
        key=dict(id=r['id'],family=r['family'],path=path,mode=m,amount=amt)
        if pad==0:
            a=np.stack([inputs[path,m,amt,j] for j in range(9)])
            full=np.isfinite(a[:,:5]).all(axis=(0,1))
            ok=full&(np.abs(a[:,0]-r['drift'])<=50).all(axis=0)&(np.abs(a[:,2:5]-a[:,1:2]-r['drift'])<=50).all(axis=(0,1))
            def rms(z):
                return np.sqrt(z[:,ok].var(axis=0).mean()) if any(ok) else np.nan
            rows.append(dict(**key,n=ok.sum(),guide=rms(a[:,0]),**{name+v:rms(z)for h,v in enumerate(vs)for name,z in
                    [('output',a[:,2+h]),('difference',a[:,2+h]-a[:,0]-a[:,1])] }))
        if amt>0:
            y=inputs[path,m,-amt,pad]
            mask=np.ones(len(grid),bool)
            for b in (x,y):
                mask&=(np.abs(b[5]-r['drift'])<=50)&(np.abs(b[7:]-b[6]-r['drift'])<=50).all(axis=0)
            for j,v in enumerate(vs):
                common=(x[j+7]+y[j+7]-x[5]-y[5])/2
                response=(x[j+7]-y[j+7]-x[6]+y[6])/2
                pairs.append(dict(**key,pad=pad,v=v,n=mask.sum(),common_sum=np.abs(common[mask]).sum(),
                    response_sum=np.abs(response[mask]).sum(),bias=response[mask].sum()))
    return rows,pairs,edits
if __name__=='__main__':
    with Pool(int(os.environ['JOBS']))as pool:sets=pool.map(run,range(96))
    for j,name in enumerate(['spread','differential','frames']):
        b=pd.DataFrame([row for part in sets for row in part[j]])
        b.to_csv(V/(name+'.csv.gz'),index=False)
        if name=='spread':
            print(b[b.n==19].describe().round(5).to_string())
        if name=='differential':
            print(b.groupby('v')[['n','common_sum','response_sum','bias']].sum())
