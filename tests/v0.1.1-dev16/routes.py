"""Check every changed historical command using independent sanitizer and routing drivers."""
from paired16 import *
os.environ.update(ASAN_OPTIONS='halt_on_error=1:detect_leaks=0',UBSAN_OPTIONS='halt_on_error=1')
exe=W/'sanitize/sanitize'
oldexe=W/'dev15/routes'
src=D/'tests/v0.1.1-dev2/continuity/driver.cpp'
inc=Path(os.environ['APP15'])/'app/src/main/cpp'
subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(inc),src,os.environ['CORE15'],'-pthread','-o',oldexe],check=True)
changes=pd.read_csv(V/'history-legacy-changes.csv')
rows=[]
for i,r in enumerate(roster):
    panel=changes[changes.id==r['id']]
    if panel.empty:continue
    for key,b,nom,*_ in cases(r,'hist'):
        for meta in panel.itertuples():
            if key!=f'{meta.path}_{meta.amount:g}_{meta.pad}':continue
            assert sha(b)==meta.pcm
            for route in ['mic','reset','split','pickup','locked','preset']:
                raw=[subprocess.check_output([drv,str(r['rate']),str(r['ref']),meta.mode,route,str(nom)],input=b) for drv in [oldexe,exe]]
                x,y=[np.loadtxt(io.BytesIO(buf),delimiter=',')for buf in raw]
                assert np.isfinite(y).all()
                if route=='mic':clean=raw[1]
                elif route in ('split','reset'):assert raw[1]==clean
                else:assert raw[0]==raw[1]
                assert np.array_equal(np.delete(x,[5,6],axis=1),np.delete(y,[5,6],axis=1))
                count=int(sum(x[:,5]!=y[:,5]))
                if route in ('mic','reset','split'):assert count==meta.edits16
                rows.append(dict(id=r['id'],amount=meta.amount,path=meta.path,mode=meta.mode,route=route,frames=len(x),changed=count,pcm=meta.pcm,dev15=sha(raw[0]),sanitized16=sha(raw[1])))
assert len(rows)==len(changes)*6
pd.DataFrame(rows).to_csv(V/'build/sanitized-paths.csv',index=False)
print(len(rows),'runs',sum(r['frames']for r in rows),'callbacks')
