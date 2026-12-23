"""Repeat dev15's three interruption times and four envelopes with native probes."""
from paired16 import *
from audit import digest
def probe(row):
    r=next(x for x in roster if x['id']==row['id'])
    sr=r['rate']
    pad=round(r['pad_index']*{44100:1050,48000:1144}[sr]/9)
    nom,t,_,make=p.c.render_source(A,catalog[r['id']],r['off'],440,sr)
    side,branch,shape=int(row['side']),int(row['branch']),row['shape']
    onset=int(row['at'])/1000
    u=t-onset
    trajectory=np.interp(t,*p.CURVES['reverse'])*side*r['amount']
    command=branch*10*np.clip(u/.065,0.,1.)
    x,mapped=make(trajectory+command,False)
    if shape=='dip':x=x*(1-.45*np.sin(np.pi*np.clip(u/.130,0,1))**2)
    if shape=='mute':x=x*np.clip((abs(u-.060)-.037)/.010,0,1)
    if shape=='attack':x=x+.8*np.interp(u-.035,t,x,left=0.)*np.clip((u-.015)/.030,0.,1.)
    raw=bytes(4*pad)+x.astype('<f4').tobytes()
    assert sha(raw)==row['pcm']
    result={k:row[k] for k in 'id side at shape branch mode frames pcm'.split()}
    for v in ('15','16'):
        buf=subprocess.check_output([W/('dev'+v)/'probe',str(sr),str(r['ref']),row['mode'],'mic'],input=raw)
        result['native'+v]=sha(buf)
        data=np.loadtxt(io.BytesIO(buf),delimiter=',')
        if v=='15':
            assert digest(data)==row['output']
            old=data
        else:
            np.testing.assert_array_equal(np.delete(old,2,axis=1),np.delete(data,2,axis=1))
            result['edits']=int(sum(old[:,2]!=data[:,2]))
    return result

if __name__=='__main__':
    with Pool(int(os.environ['JOBS'])) as pool:
        table=pd.DataFrame(pool.map(probe,list(read(O/'transfer/arbitration/dev15-interrupt.csv')),chunksize=2))
    assert len(table)==216
    table.to_csv(V/'controls/harmonica.csv',index=False)
    print('streams',len(table),'changes',sum(table.native15!=table.native16),'callbacks',sum(table.edits))
