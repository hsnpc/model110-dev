"""Recheck the late-discovered partial cancellation against the previous candidate.

Compare both scores for the same PCM, then vary pitch, balance and geometry.
Revert only the ratio consistency check in a temporary build. Match the existing
stress calculation for step error, component distance and sustained arrival.
"""
import csv
from pathlib import Path
import sys
import subprocess
import tempfile
import shutil
import os
import numpy as np
import io
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'v0.1.1-dev4'))
import stress
from stress import sha, compile_driver, save

def unprotected(app,lib,work):
    cpp=app/'app/src/main/cpp'
    code=(cpp/'mono/settling.cpp').read_text()
    assert code.count('double secondGain = 1.0;')==1
    code=code.replace('            double secondGain = 1.0;\n','')
    begin=code.index('                // Near cancellation the second')
    end=code.index('            }\n        } else {',begin)
    code=code[:begin]+code[end:]
    patched=work/'settling.cpp'
    patched.write_text(code)
    obj=work/'core_29.o'
    variant=work/'variant.a'
    shutil.copyfile(lib,variant)
    subprocess.run(['g++','-O3','-Wall','-Wextra','-Werror','-std=c++17','-I'+str(cpp),
                    patched,'-c','-o',obj],check=True)
    subprocess.run(['ar','rcs',variant,obj],check=True)
    return compile_driver(app,variant,work)

def waveform(index):
    # Use the original deterministic signal. Only this local copy is modified.
    if not index:
        return stress.signal(8,'shared',False)
    return source[index](8,'shared',False)

def trial(job):
    index,mode=job
    pcm,t,sr,ref,hz,start,stop,lo,hi,amount=waveform(index)
    row=dict(index=index,mode=mode,pcm=sha(pcm),hz=hz,ref=ref,rate=sr,amount=amount)
    for name,exe in executables.items():
        raw=subprocess.check_output([exe,str(sr),str(ref),mode,'mic',str(hz)],input=pcm)
        a=np.loadtxt(io.BytesIO(raw),delimiter=',')
        assert a.shape[1]==39 and np.isfinite(a).all()
        tm=a[:,0]/sr
        c=1200*np.log2(np.maximum(.01,a[:,5])/hz)
        l,h=[np.interp(tm,t,v)for v in (lo,hi)]
        v=a[:,4]==1
        control=sha(a[:,np.r_[0:5,7:39]].tobytes())
        if name=='dev5':row['control']=control
        assert control==row['control']
        watch=tm>=start-.32
        outside=np.maximum(0,np.maximum(l-c,c-h))
        adj=watch[1:]&v[1:]&v[:-1]
        diff=np.diff(c)
        mid=np.diff(.5*(l+h))
        valid=watch&v
        post=(tm>=stop+.1)&(tm<stop+2.1)
        scores=dict(stream=sha(raw),voiced=sum(valid),errors=sum(outside[valid]),over5=sum(valid&(outside>5)),
                    step5=sum(adj&(abs(diff-mid)>5)),opposite=sum(adj&(diff*mid<0)&(abs(diff)>5)&(abs(mid)>.1)),
                    hold1=int((v&(outside<=1))[post].all()),hold5=int((v&(outside<=5))[post].all()))
        row.update({name+'_'+k:z for k,z in scores.items()})
    return row

if __name__=='__main__':
    old,new,app,lib,folder=map(Path,sys.argv[1:])
    text=Path(stress.__file__).read_text()
    fn=text[text.index('def signal('):text.index('def trial(')]
    source={}
    for i in range(1,49):
        rng=np.random.default_rng(846531+i)
        p=fn.replace('t=np.arange(int(sr*4.4))/sr', 't=np.arange(int(sr*4.4))/sr\n    f*='+str(np.exp2(rng.uniform(-100,100)/1200)))
        p=p.replace('gap=r.uniform(.6,3.7)','gap=r.uniform(.6,3.7)*'+str(rng.uniform(.72,1.28)))
        p=p.replace('(1,.97,.54)',f'(1,{rng.uniform(.74,1.0)},.54)')
        p=p.replace('np.pi*j','np.pi*j+'+str(rng.uniform(-.46,.46))+'*j')
        p=p.replace('turn=ramp(start,stop)*dist',f'dist={[0,-.5,.5,0,-3,3,-10,10][i%8]}\n    turn=ramp(start,stop)*dist')
        local={'np':np}
        exec(p,local)
        source[i]=local['signal']
    with tempfile.TemporaryDirectory() as tmp:
        executables={'dev5':old,'trial7':unprotected(app,lib,Path(tmp)),'dev6':new}
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            cases=list(pool.map(trial,[(i,m)for i in range(49)for m in stress.MODES]))
    summary=[]
    for group,records in [('original',cases[:3]),('neighbors',cases[3:])]:
        for tag in executables:
            z=dict(group=group,version=tag,n=len(records),
                   altered=sum(row[tag+'_stream']!=row['dev5_stream'] for row in records))
            for key in ('voiced','errors','over5','step5','opposite','hold1','hold5'):
                z[key]=sum(float(r[tag+'_'+key])for r in records)
            summary.append(z)
            print(z,flush=True)
    r=next(r for r in cases if r['index']==0 and r['mode']=='standard')
    assert r['dev5_stream']==r['dev6_stream']!=r['trial7_stream']
    assert r['trial7_step5']==r['dev6_step5']+2 and r['trial7_over5']==r['dev6_over5']+1
    save(folder/'cancellation.csv',cases)
    save(folder/'cancellation-summary.csv',summary)
