"""Screen additional cells with dev16. Rerun every potential change in both builds."""
from render import *
import csv,gzip,itertools
S=W/'screen17'
def build():
    src=Path(os.environ['APP16'])/'app/src/main/cpp'
    s=(src/'mono/settling.cpp').read_text()
    a=s.index('void MonoEngine::reconcileRoot');b=s.index('void MonoEngine::refineTurn',a)
    c=s[a:b].replace('pitch = tracked(next, pitch.targetHz);','pitch = tracked(next, pitch.targetHz); std::fputc(65,stderr);')
    (S/'flag.cpp').write_text('#include <cstdio>\n'+s[:a]+c+s[b:])
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),W/'dev16/composite.cpp',S/'flag.cpp',os.environ['CORE16'],'-pthread','-o',S/'flag'],check=True)
def case(i):
    r=roster[i];sr=r['rate'];name=r['id'];n=hits=0
    d=S/(str(i)+'.npz')
    if d.exists():return i,0,0
    out={}
    for amt in (-.5,.5,-1,1,-3,3,-5,5,-10,10,-20,20):
        if abs(amt)==abs(r['amount']):continue
        f=S/f'{i}_{amt}.npz'
        if not f.exists():
            part={}
            for path,x,nom,t,warp,target,gain,lead,*_ in p.prepare(A,catalog[name],dict(r,pad_index=0,amount=amt)):
                if path in ('dry','fixed'):continue
                for pad in range(9):
                    if pad==r['pad_index'] or (name,path,abs(amt)) in extra:continue
                    add=round(pad*{44100:1050,48000:1144}[sr]/9)
                    payload=np.pad(x,(add,0)).tobytes()
                    k=f'{path}_{amt:g}_{pad}'; part[k+'_pcm']=sha(payload)
                    for m in p.MODES:
                        q=subprocess.run([S/'flag',str(sr),str(r['ref']),m,'mic'],input=payload,capture_output=True,check=True)
                        raw=q.stdout;key=k+'_'+m
                        a=np.fromstring(raw.replace(b'\n',b','),sep=',').reshape(-1,30)
                        assert q.stderr==b'A'*len(q.stderr)
                        part[key]=p.rec.as_cents(a,nom)
                        part[key+'_hash']=sha(raw)
                        part[key+'_hits']=len(q.stderr)
                        n+=1;hits+=bool(q.stderr)
                    ts=a[:,0]/sr-(lead+add/sr)
                    part[k]=np.array([ts,np.interp(ts,t,warp),np.interp(ts,t,target)])
            np.savez(f.with_suffix('.tmp.npz'),**part)
            f.with_suffix('.tmp.npz').replace(f)
        with np.load(f)as z:out.update(dict(z))
    np.savez(d.with_suffix('.tmp.npz'),**out)
    d.with_suffix('.tmp.npz').replace(d)
    return i,n,hits
if __name__=='__main__':
    S.mkdir(exist_ok=True)
    with gzip.open(Path(os.environ['DEV'])/'validation/v0.1.1-dev16/extra.csv.gz','rt')as z:
        extra={(r['id'],r['path'],abs(float(r['amount']))) for r in csv.DictReader(z)}
    if not (S/'flag').exists():build()
    jobs=sorted(range(96),key=lambda i:(roster[i]['id'] not in {k[0] for k in extra},i))
    start=time.time()
    with Pool(int(os.environ['JOBS']))as pool:
        for a in pool.imap_unordered(case,jobs):print(a,round(time.time()-start,1),flush=True)
