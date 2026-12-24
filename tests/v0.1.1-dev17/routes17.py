"""Fresh continuous input, odd callback grouping, reset and target/profile exclusions."""
from live17 import *
os.environ.update(ASAN_OPTIONS='halt_on_error=1:detect_leaks=0',UBSAN_OPTIONS='halt_on_error=1')
src=D/'tests/v0.1.1-dev2/continuity/driver.cpp'
cpp=src.read_text()
assert 'if (route=="pickup")' in cpp
folder=W/'routes9';folder.mkdir(exist_ok=True)
for v in ('16','17'):
    inc=Path(os.environ['APP'+v])/'app/src/main/cpp'
    subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(inc),src,os.environ['CORE'+v],'-pthread','-o',folder/v],check=True)
d=pd.read_csv(R/'panels/union-changes.csv.gz')
sel=d.sort_values('max_edit17',ascending=False).groupby(['id','mode']).head(1)
j=pd.read_csv(X/'jumps.csv')
sel=pd.concat([sel,j.iloc[[0,-1]],pd.read_csv(V/'history-legacy-changes.csv')]).drop_duplicates(['pcm','mode'])
rows=[]
for z in sel.to_dict('records'):
    i,r,sr,nom,t,warp,target,lead,b=get(z)
    for route in ['mic','reset','split','pickup','locked','preset']:
        cmd=[str(sr),str(r['ref']),z['mode'],route,str(nom)]
        q=[subprocess.check_output([exe,*cmd],input=b)for exe in [folder/'16',folder/'17',W/'sanitize9/sanitize']]
        x,y=[np.loadtxt(io.BytesIO(v),delimiter=',')for v in q[:2]]
        assert q[1]==q[2]
        if route=='mic':clean=q[1]
        elif route in ('reset','split'):assert q[1]==clean
        else:assert q[0]==q[1]
        assert np.isfinite(y).all()
        np.testing.assert_equal(np.delete(x,[5,6],axis=1),np.delete(y,[5,6],axis=1))
        rows.append(dict(id=r['id'],rate=sr,amount=z['amount'],path=z['path'],pad=z['pad'],mode=z['mode'],route=route,
            frames=len(y),changed=np.sum(x[:,5]!=y[:,5]),pcm=z['pcm'],dev16=sha(q[0]),dev17=sha(q[1]),sanitized17=sha(q[2])))
pd.DataFrame(rows).to_csv(R/'build/sanitized-final.csv',index=False)
print(len(rows),'runs',sum(r['frames']for r in rows),'callbacks')
