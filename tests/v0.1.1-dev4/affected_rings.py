"""Check complementary ring behavior on the modified oscillator and recorded streams."""
import sys,os,io,subprocess,numpy as np,tempfile,json,csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
G=HERE.parent/'v0.1.1-dev2'
sys.path.insert(0,str(G/'continuity'))
from probe import signal,save,sha
sys.path.insert(0,str(HERE.parent/'v0.1.1-dev3/holdout'))
from capture import schedule,render,read
def compile_player(tmp,tag):
    # The reference gain logic precedes a 39-field per-callback observer.
    src=(G/'continuity/driver.cpp').read_text()
    orig=(HERE.parent/'real/play.cpp').read_text()
    src=src.replace('using namespace model110;',orig[orig.index('inline float applySmooth'):orig.index('void emit(')]+'using namespace model110;')
    src=src.replace('    std::size_t k=0;', '    float gain=15.5f; int hold=0;\n    std::size_t k=0;')
    src=src.replace('        tuner.push(pcm.data()+i,n,emit);','''        if (route=="gain") {
            float peak=0;
            for (std::size_t j=i; j<i+n; ++j) peak=std::max(peak,std::abs(pcm[j]));
            gain=applySmoothPreGainBlock(pcm.data()+i,n,gain,15.5f,peak,hold);
        }
        tuner.push(pcm.data()+i,n,emit);''')
    (tmp/'probe.cpp').write_text(src)
    exe=tmp/tag
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+os.environ[tag+'_APP']+'/app/src/main/cpp',
                    tmp/'probe.cpp',os.environ[tag+'_CORE'],'-pthread','-o',exe],check=True)
    return exe
def inputs(r):
    selected=set()
    for row in read(r/'continuity/changed.csv'):
        i,m=int(row['seed']),row['mode']
        if (i,m) in selected:continue
        selected.add((i,m))
        pcm,sr,f,ref,*_=signal(i,'waver')
        yield 'oscillator',str(i),sr,ref,m,'mic',pcm,None
    audio=Path(os.environ['AUDIO'])
    plan,bank=schedule(audio)
    keys={(z['key'],z['mode'],z['path']) for z in read(r/'holdout/changed-frames.csv')}
    with np.load(Path(os.environ['BASE_TRACES'])) as dry:
        for k,m,path in sorted(keys):
            z=plan[int(k)]
            cases,*_=render(z,bank[z['id']],audio)
            rate=z['rate'];pad=round({48000:1144,44100:1050}[rate]*z['align']/9)
            pcm=bytes(4*pad)+cases[path][0].tobytes()
            v=dry[k+'_'+m+'_'+path][1]
            yield z['panel']+'-'+path,z['id'],rate,z['ref'],m,'gain',pcm,(z['grid'],v)
def main(folder,work,tmp):
    exes=[compile_player(tmp,t) for t in ('BASE','FINAL')]
    records=[];logs=[]
    for group,key,sr,ref,mode,route,pcm,dry in inputs(folder):
        def observed(e):
            result=subprocess.check_output([e,str(sr),str(ref),mode,route,'440'],input=pcm)
            return np.loadtxt(io.BytesIO(result),delimiter=',')
        a,b=map(observed,exes)
        assert np.array_equal(a[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
        if dry is not None:
            f,ctrl=dry
            m=a[:,4]==1
            np.testing.assert_allclose(1200*np.log2(a[m,5]/f),ctrl[m],atol=1e-7)
            assert np.array_equal(m,np.isfinite(ctrl))
        diff=sum(a[:,5]!=b[:,5])
        logs.append(dict(group=group,id=key,mode=mode,pcm=sha(pcm),clock=len(a),changed=diff,other_changed=0))
        def fmt(x):return float(format(x,'.7g'))
        trace=[]
        for left,right in zip(a,b,strict=True):
            v=[left[0]*1e3/sr,int(left[4]),fmt(left[7]),fmt(left[6]),fmt(right[6])]
            v.extend([[int(left[11+7*k]),fmt(left[14+7*k]),fmt(left[17+7*k])]for k in range(4)])
            trace.append(v)
        records.append(dict(kind=group,index=len(logs)-1,mode=mode,trace=trace))
    out=subprocess.check_output(['node',G/'strobe.cjs',Path(os.environ['FINAL_APP'])/'app/src/main/assets/app.js'],input=json.dumps(records).encode())
    save(work/'affected.csv',logs)
    (work/'affected-rings.csv').write_bytes(out)
    print('Native frames',sum(v['clock']for v in logs),'changed pitch',sum(v['changed']for v in logs))
    print(out.decode())
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:main(Path(sys.argv[1]),Path(sys.argv[2]),Path(temp))
