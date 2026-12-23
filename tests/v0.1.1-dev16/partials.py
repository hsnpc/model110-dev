"""Post-selection sensitivity to partial order and timestamp for changed history rows."""
from paired16 import *
def measure(r):
    name=r['id'];z=catalog[name]
    x,sr=p.sf.read(A/z['clip'])
    x=np.convolve(x,p.firwin(193,.76*min(1.,r['rate']/sr),window=('kaiser',8.6)),'same')
    nom=440*2**((r['midi']-69)/12)
    n=round(.06*sr)
    width=2*n+1
    win=np.hanning(width)
    fft=1<<int(np.ceil(np.log2(width*8)))
    t0=np.arange(.38,1.18,.005)
    y=np.full((3,len(t0)),np.nan)
    for u,t in enumerate(t0):
        j=round((p.rec.LEAD+t)*sr)
        if j-n<0 or j+n>=len(x):continue
        s=abs(np.fft.rfft(win*x[j-n:j+n+1],n=fft));peak=s.max()
        for i in range(3):
            f=nom*(i+1)*fft/sr
            lo,hi=int(f*.96),int(f*1.04)
            k=lo+np.argmax(s[lo:hi+1])
            if k==lo or k==hi or s[k]<max(.025*peak,1e-7):continue
            l,m,h=np.log(s[k-1:k+2]+1e-20)
            freq=(k+.5*(l-h)/(l-2*m+h))*sr/fft
            y[i,u]=1200*np.log2(freq/nom/(i+1))
    return t0/(2**(r['off']/1200)),y
if __name__=='__main__':
    rows=[]
    changed=pd.read_csv(V/'history-legacy-changes.csv')
    for i,r in enumerate(roster):
        if r['id'] not in set(changed.id):continue
        grid,orders=measure(r)
        for meta,k,t,stop,move,ref,drift,ds,_ in trials(i,['15','16'],'history','legacy'):
            a,b=[d[k] for d in ds]
            mask=(t>=stop+.1)&(t<=stop+.6)&np.isfinite(a)&np.isfinite(b)&(a!=b)
            if not mask.any():continue
            clock=ds[0][k.rsplit('_',1)[0]][1]
            for ms in (0,24,48,72,96):
                for num,line in enumerate(orders,1):
                    expected=p.rec.interpolate(grid,line,clock-ms/1000)+move
                    sel=mask&np.isfinite(expected)
                    rows.append(dict(**meta,order=num,lag_ms=ms,n=sel.sum(),dev15_abs=abs(a-expected)[sel].sum(),dev16_abs=abs(b-expected)[sel].sum()))
    pd.DataFrame(rows).to_csv(V/'partial-reference.csv',index=False)
    print(pd.DataFrame(rows).groupby(['order','lag_ms'])[['n','dev15_abs','dev16_abs']].sum())
