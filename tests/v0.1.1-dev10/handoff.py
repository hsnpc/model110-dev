"""Check the end of the edited run on a prefix-matched continuation.
Use the recorded extension first. The last part is an explicit synthetic fade.
"""
from pathlib import Path
import sys,os,subprocess as sp,io,hashlib
import numpy as np
from audit import read,write,settle as s,key

def sha(raw):return hashlib.sha256(raw).hexdigest()

def assess(a,w,out):
    meta={key(r):r for r in read(out/'real/streams.csv') if r['dev9']!=r['dev10']}
    ref={r['id']:r for r in read(a/'catalog.csv')}
    exes=[]
    for ver in ['9','10']:
        u=w/ver
        u.mkdir(parents=True,exist_ok=True)
        exes.append(s.c.driver(Path(os.environ['APP'+ver]),Path(os.environ['CORE'+ver]),u))
    trials=[];details=[]
    for row in s.sources(a):
        name=row['id']
        if not any(k[0]==name for k in meta):continue
        sr=row['rate']
        s.c.END=s.END
        orig={r[0]:r[1] for r in s.prepare(a,ref[name],row)}
        s.c.END=1.184 if row['off']<0 else 1.155
        for path,pcm,nom,t,warp,target,gain,lead,rt,rc in s.prepare(a,ref[name],row):
            if not any(k[:2]==(name,path) for k in meta):continue
            prefix=orig[path]
            np.testing.assert_array_equal(prefix,pcm[:len(prefix)])
            hop={44100:1050,48000:1144}[sr]
            t0=len(pcm)/sr
            tail=np.arange(int(.5*sr))/sr
            fade=np.minimum(1,(len(pcm)-1-np.arange(len(pcm)))/(.015*sr)).astype('f')
            fade[:len(prefix)]=1
            for route in ['silence','new_note','fade']:
                wave=np.zeros_like(tail)
                x=pcm
                if route=='fade':x=pcm*fade
                if route=='new_note':wave=.12*np.sin(2*np.pi*nom*2**(5/12)*tail)*np.clip(tail/.01,0,1)
                raw=np.concatenate([x,wave]).astype('<f4').tobytes()
                for mode in s.MODES:
                    k=name,path,mode
                    if k not in meta:continue
                    inp=dict(id=name,path=path,mode=mode,extension=route)
                    trace=[]
                    for v,exe in zip(('dev9','dev10'),exes):
                        rawout=sp.check_output([exe,str(sr),str(row['ref']),mode,'mic'],input=raw)
                        a0=np.loadtxt(io.BytesIO(rawout),delimiter=',')
                        lines=rawout.splitlines(keepends=True)
                        m=np.count_nonzero(a0[:,0]<=len(prefix))
                        assert sha(b''.join(lines[:m]))==meta[k][v]
                        assert m==len(prefix)//hop
                        trace.append(a0)
                    x,y=trace
                    np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                    mod=x[:,2]!=y[:,2]
                    idx=np.flatnonzero(mod)
                    moment=x[:,0]/sr-t0
                    c,d=[s.rec.as_cents(v,nom) for v in (x,y)]
                    active=(x[:,1]==1)&(x[:,3]==x[m-1,3])
                    edges=np.flatnonzero(mod[:-1]&~mod[1:]&active[:-1]&active[1:]&(np.arange(len(x)-1)>=m-1))
                    r=dict(**inp,pcm=sha(raw),prefix=m,hops=len(x),changed=sum(mod),after_prefix=sum(mod[m:]),
                           after_end=sum(mod&(moment>0)),target_change=sum(mod&~active),
                           last_edit_ms=round(1000*moment[idx[-1]],4),edge_count=len(edges))
                    for v,z in [('dev9',c),('dev10',d)]:
                        r[v+'_max_exit']=max(abs(z[edges+1]-z[edges]),default='')
                    trials.append(r)
                    for i in range(m-1,len(x)):
                        details.append(dict(**inp,ms=moment[i]*1000,hz9=x[i,2],hz10=y[i,2],target=x[i,3],tracked=x[i,1],edited=int(mod[i]),exit=int(i in edges)))
    assert len(trials)==3*len(meta)
    write(out/'response','extensions.csv',trials)
    write(out/'response','extension-frames.csv',details)
    print(len(trials),'extensions,',sum(r['after_end'] for r in trials),'edits after end of input,',sum(r['target_change'] for r in trials),'edits on a different target')
if __name__=='__main__':assess(*map(Path,sys.argv[1:]))
