"""Prepare only the matched reversals from the selected build when its history is external."""
from render import *
import csv
from hold_screen import anchors,selected
def reverse(r):
    i=r['index'];dest=W/'dev17'/'hist'/f'{i}.npz'
    data={};logs=[]
    for k,pcm,nom,t,warp,target,lead,rt,rc in cases(r,'hist'):
        if not k.startswith('reverse_'):continue
        data[k+'_pcm']=sha(pcm)
        for m in p.MODES:
            raw=subprocess.check_output([W/'dev17/probe',str(r['rate']),str(r['ref']),m,'mic'],input=pcm)
            z=np.loadtxt(io.BytesIO(raw),delimiter=',')
            data[k+'_'+m]=p.rec.as_cents(z,nom)
            amount=float(k.split('_')[1])
            anchor=anchors[r['id'],m,amount,r['pad_index']]
            assert anchor['pcm']==sha(pcm) and anchor['aux']==sha(np.delete(z,2,axis=1).tobytes())
            logs.append(dict(id=r['id'],mode=m,amount=amount,pad=r['pad_index'],pcm=sha(pcm),aux=anchor['aux'],dev16=anchor['stream16'],dev17=sha(raw)))
            data[k+'_'+m+'_hash']=sha(raw)
        ts=z[:,0]/r['rate']-lead
        clock=np.interp(ts,t,warp)
        data[k]=np.array([ts,clock,np.interp(ts,t,target),p.rec.interpolate(rt,rc,clock)])
    assert len(data)==2*(2+2*len(p.MODES))
    np.savez(dest,**data)
    return logs
if __name__=='__main__':
    for v in ('15','17'):
        folder=W/('dev'+v)
        folder.mkdir(exist_ok=True,parents=True)
        p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),folder)
    (W/'dev17'/'hist').mkdir(exist_ok=True,parents=True)
    rows=[]
    with Pool(int(os.environ['JOBS'])) as pool:
        for i,n in enumerate(pool.imap(reverse,[r for r in roster if r['id'] in selected])):
            rows.extend(n)
            if i%12==11:print('Matched reversals',i+1,flush=True)

    assert len(rows)==6*len(selected)
    for r in rows:r['direct']=1
    for (name,m,amount,pad),r in anchors.items():
        if name in selected:continue
        assert r['stream15']==r['stream16']
        rows.append(dict(id=name,mode=m,amount=amount,pad=pad,pcm=r['pcm'],aux=r['aux'],dev16=r['stream16'],dev17=r['stream16'],direct=0))
    assert len(rows)==576
    print('Reversal and hold replay groups',len(selected),'of 96',flush=True)
    out=Path('results/transfer');out.mkdir(exist_ok=True,parents=True)
    with (out/'reversal-streams.csv').open('w',newline='')as h:
        w=csv.DictWriter(h,rows[0]);w.writeheader();w.writerows(rows)
