"""Reset during an active sparse correction. Exercise split blocks and interruption.

Inject the reset at exact output boundaries in a temporary host driver.
The Android source and core library are left untouched.
"""
from pathlib import Path
import sys,io,subprocess,tempfile,csv,hashlib
from audit import settle as p, key, read, write
import numpy as np

def check(audio, app, core, left, right, out):
    src=Path(__file__).resolve().parents[1]/'v0.1.1-dev2/continuity/driver.cpp'
    catalog={r['id']:r for r in read(audio/'catalog.csv')}
    affected=[r for r in read(out/'streams.csv') if r['dev7']!=r['dev8']]
    manifests={key(r):r for r in read(left/'long/inputs.csv')}
    p.c.END=p.END
    report=[]
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        driver=src.read_text()
        tag='    if (route=="reset") {'
        assert driver.count(tag)==1
        # The same signal is used before and after reset. Its suffix can differ.
        driver=driver.replace(tag,'''    if (route=="cut") {
        if (f <= 0 || f >= pcm.size()) return 4;
        tuner.push(pcm.data(),static_cast<std::size_t>(f),[](const Frame&){});
        tuner.reset();
    }
'''+tag)
        cpp=folder/'driver.cpp'
        cpp.write_text(driver)
        exe=folder/'state'
        subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(app/'app/src/main/cpp'),cpp,core,'-pthread','-o',exe],check=True)
        for row in p.sources(audio):
            name=row['id']
            variants=[r for r in affected if r['id']==name]
            if not variants:continue
            clips={x[0]:x[1].tobytes() for x in p.prepare(audio,catalog[name],row)}
            for r in variants:
                _,path,mode=key(r)
                payload=clips[path]
                assert hashlib.sha256(payload).hexdigest()==manifests[key(r)]['pcm_sha256']
                old,new=[np.load(w/'traces'/(name+'.npz'))[path+'_'+mode] for w in (left,right)]
                mask=(old[:,2]!=new[:,2])
                # Reset after the motion trigger, first continuation and second continuation.
                shifted=np.flatnonzero(mask)
                cuts=[int(new[j,0]) for j in [shifted[-3]-1,shifted[-3],shifted[-2]]]
                def run(route,end=0):
                    return subprocess.check_output([exe,str(row['rate']),str(row['ref']),mode,route,str(end)],input=payload)
                full=run('mic')
                a=np.loadtxt(io.BytesIO(full),delimiter=',')
                np.testing.assert_array_equal(a[:,[0,5,7]],new[:,[0,2,3]])
                for action,at in [('split',0)]+[('cut',pos) for pos in cuts]:
                    after=run(action,at)
                    assert full==after,(path,mode,action,at)
                    report.append(dict(id=name,path=path,mode=mode,test=action,samples=at,frames=len(new),
                                       pcmdigest=hashlib.sha256(payload).hexdigest(),
                                       clean=hashlib.sha256(full).hexdigest(),replay=hashlib.sha256(after).hexdigest()))
    write(out,'reset.csv',report)
    print(len(report),'block and reset checks',sum(r['frames'] for r in report),'post-reset or split callbacks')
if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
