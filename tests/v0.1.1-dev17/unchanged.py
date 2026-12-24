"""Directly recheck the remainder of the 43,344 archived movement conditions on the final core."""
from live17 import *
from fast17 import CPP
import itertools
H=W/'unchanged17'
def compile_runner():
    H.mkdir(exist_ok=True)
    src=Path(os.environ['APP17'])/'app/src/main/cpp'
    d=(W/'final17/composite.cpp').read_text()
    header='#include <unistd.h>\n#include <sys/wait.h>\n#include <algorithm>\n#include <cstring>\n#include <vector>\n'
    prog=header+d[:d.index('    std::array<float')].replace('argc != 5','argc != 7')+CPP.replace('std::fprintf(stderr,"%u\\n",root_hits);','')
    assert 'root_hits' not in prog
    (H/'fork.cpp').write_text(prog)
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),H/'fork.cpp',os.environ['CORE17'],'-pthread','-o',H/'fork'],check=True)
def task(i):
    out=H/(str(i)+'.csv.gz')
    if out.is_file():return i,-1
    r=roster[i]
    rows=todo0[todo0.id==r['id']]
    results=[]
    for (pad,m),group in rows.groupby(['pad','mode']):
        b=[];serial=group.sort_values(['path','amount']).to_dict('records')
        for z in serial:
            k,_,_,_,_,_,_,_,raw=get(z)
            assert k==i and z['stream15']==z['stream16']
            b.append(raw)
        assert all(len(y)==len(b[0]) for y in b)
        a=subprocess.run([H/'fork',str(r['rate']),str(r['ref']),m,'mic',str(len(b)),str(len(b[0])//4)],
                         input=b''.join(b),capture_output=True,check=True)
        u=a.stdout.split(b'\0')
        assert not a.stderr and len(u)==len(b)+1 and u[-1]==b''
        for z,y in zip(serial,u):
            assert sha(y)==z['stream16'],(z,sha(y))
            results.append(dict(pcm=z['pcm'],mode=m,stream17=sha(y),callbacks=y.count(b'\n')))
    pd.DataFrame(results,columns=['pcm','mode','stream17','callbacks']).to_csv(out.with_suffix('.tmp.gz'),index=False)
    out.with_suffix('.tmp.gz').replace(out)
    return i,len(results)
if __name__=='__main__':
    H.mkdir(exist_ok=True)
    selected=todo().query('panel!="control"')
    todo0=motion().merge(selected[['pcm','mode']].assign(skip=1),how='left',on=['pcm','mode'],validate='1:1').query('skip.isna()')
    assert len(todo0)==37121
    if 'verify'not in sys.argv:
        compile_runner()
        t=time.time();n=0
        with Pool(int(os.environ['JOBS']))as pool:
            for k,(i,m) in enumerate(pool.imap_unordered(task,range(96))):
                n+=max(m,0)
                print(k+1,i,n,round(time.time()-t,2),flush=True)
    d=pd.concat([pd.read_csv(H/(str(i)+'.csv.gz')) for i in range(96)])
    assert len(d)==len(todo0)
    v=d.merge(todo0,on=['pcm','mode'],validate='1:1')
    assert len(v)==len(d) and (v.stream16==v.stream17).all()
    d.to_csv(R/'build/unchanged.csv.gz',index=False,compression={'method':'gzip','compresslevel':7})
    print('exact',len(d),'callbacks',d.callbacks.sum(),flush=True)
