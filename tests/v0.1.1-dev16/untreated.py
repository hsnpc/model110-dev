"""Output changes on untreated and amplitude-matched recordings, across nine starts."""
from paired16 import *
from partials import measure
def source(i):
    r=roster[i]
    base=load('15','controls',i)
    curr=load('16','controls',i)
    trace=None
    rows=[]
    for key in sorted(k[:-5] for k in base if k.endswith('_hash')):
        label,_,pad,mode=key.split('_')
        pos=key.rsplit('_',1)[0]
        t=base[pos][0]
        assert base[pos+'_pcm']==curr[pos+'_pcm']
        assert base[key+'_aux']==curr[key+'_aux']
        y,z=base[key],curr[key]
        np.testing.assert_array_equal(np.isfinite(y),np.isfinite(z))
        changed=(y!=z)&np.isfinite(y)
        row=dict(id=r['id'],family=r['family'],path=label,mode=mode,pad=int(pad),pcm=str(base[pos+'_pcm']),
                 aux=str(base[key+'_aux']),stream15=str(base[key+'_hash']),stream16=str(curr[key+'_hash']),
                 edits=int(changed.sum()),max_change=np.max(abs(y[changed]-z[changed]),initial=0.))
        if changed.any() and trace is None:trace=measure(r)
        if changed.any():
            grid,orders=trace
            guide=p.rec.interpolate(grid,orders[0],t)
            within=changed&np.isfinite(guide)&(abs(guide-r['drift'])<=50.)
        else:
            within=changed
            guide=np.zeros_like(y)
        row['supported']=int(within.sum())
        valid=(t>=.585)&(t<=1.085)&(abs(y-r['drift'])<=50)&(abs(z-r['drift'])<=50)
        row['readings']=int(valid.sum())
        for v,g in [('15',y),('16',z)]:
            d=np.diff(g)
            slight=np.minimum(abs(d[1:]),abs(d[:-1]))
            sel=(d[:-1]*d[1:]<0)&valid[:-2]&valid[1:-1]&valid[2:]
            row['err'+v]=np.sum(abs(g[within]-guide[within]))
            row['travel'+v]=np.abs(d[valid[1:]&valid[:-1]]).sum()
            row['step1_'+v]=int(((abs(d)>1)&valid[1:]&valid[:-1]).sum())
            for lim in (1,3,5):
                row[f'reversal{lim}_{v}']=int((sel&(slight>lim)).sum())
        rows.append(row)
    return rows
if __name__=='__main__':
    with Pool(int(os.environ['JOBS']))as pool:
        df=pd.DataFrame([r for b in pool.map(source,range(96)) for r in b])
    assert len(df)==5184
    df.to_csv(V/'untreated.csv.gz',index=False)
    print(df.query('edits>0').groupby(['id','path']).sum(numeric_only=True).to_string())
