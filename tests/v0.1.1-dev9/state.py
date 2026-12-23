"""Check fresh state, arbitrary block sizes and interruptions around each edit.
All extra instrumentation is confined to an independent host driver.
"""
from pathlib import Path
import sys,io,subprocess,tempfile,hashlib,csv,gzip,os
from audit import settle as p, key, read, write
import numpy as np

def inputs(audio,left,right,out,work,bank):
    catalog={r['id']:r for r in read(audio/'catalog.csv')}
    affected=[r for r in read(out/'real/streams.csv') if r['dev8']!=r['dev9']]
    manifests={key(r):r for r in read(left/'long/inputs.csv')}
    p.c.END=p.END
    for row in p.sources(audio):
        name=row['id']
        variants=[r for r in affected if r['id']==name]
        if not variants:continue
        clips={x[0]:x[1].tobytes() for x in p.prepare(audio,catalog[name],row)}
        for r in variants:
            name,path,mode=key(r)
            payload=clips[path]
            assert hashlib.sha256(payload).hexdigest()==manifests[key(r)]['pcm_sha256']
            old,new=[np.load(w/'traces'/(name+'.npz'))[path+'_'+mode] for w in (left,right)]
            yield name,row['rate'],row['ref'],mode,payload,dict(zip(new[:,0],new[:,2])),0
    # The direct route bypasses input pre-gain and uses the default mic profile.
    trials=read(out/'focus/reeds.csv')
    for r in trials:
        if r['build']!='dev8' or not int(r['late']):continue
        name,mode,pad=r['id'],r['mode'],int(r['pad'])
        point=work/name/str(pad)
        data=(point/'wet').read_bytes()
        assert hashlib.sha256(data).hexdigest()==r['pcm']
        blocks=(point/'dev9').read_bytes().strip().split(b'\n\n')
        raw=blocks[['standard','prostrong','basic'].index(mode)]
        a=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
        yield name,44100,440,mode,data,dict(zip(a[:,0],a[:,2])),pad
    seen=set()
    with gzip.open(out/'bank/ocarina-frames.csv.gz','rt') as f:rows=list(csv.DictReader(f))
    for r in rows:
        if r['route']!='direct' or r['align']!='0' or r['rate']!='48000':continue
        if r['mode'] in seen or r['dev9_hz']==r['dev8_hz']:continue
        seen.add(r['mode'])
        changes={int(q['sample']):float(q['dev9_hz']) for q in rows if (q['align'],q['rate'],q['route'],q['mode'])==('0','48000','direct',r['mode'])}
        name='plk_oca_073_002'
        mode='basic' if r['mode']=='strong' else r['mode']
        yield name,48000,440,mode,(bank/(name+'-48000-direct')).read_bytes(),changes,0

def check(audio,left,right,out,work,bank):
    src=Path(__file__).resolve().parents[1]/'v0.1.1-dev2/continuity/driver.cpp'
    report=[]
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        driver=src.read_text()
        tag='    if (route=="reset") {'
        assert driver.count(tag)==1
        driver=driver.replace(tag,'''    if (route=="cut") {
        if (f <= 0 || f >= pcm.size()) return 4;
        tuner.push(pcm.data(),static_cast<std::size_t>(f),[](const Frame&){});
        tuner.reset();
    }
'''+tag)
        cpp=folder/'driver.cpp'
        cpp.write_text(driver)
        for i in ('8','9'):
            inc=Path(os.environ['APP'+i])/'app/src/main/cpp'
            subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(inc),
                            cpp,os.environ['CORE'+i],'-pthread','-o',folder/i],check=True)
        for name,sr,ref,mode,payload,expected,pad in inputs(audio,left,right,out,work,bank):
            def run(route,end=0,v='9'):
                return subprocess.check_output([folder/v,str(sr),str(ref),mode,route,str(end)],input=payload)
            full=run('mic')
            a,b=[np.loadtxt(io.BytesIO(raw),delimiter=',') for raw in (full,run('mic',v='8'))]
            np.testing.assert_array_equal(np.delete(a,[5,6],axis=1),np.delete(b,[5,6],axis=1))
            indexed=dict(zip(a[:,0],a[:,5]))
            for j,val in expected.items():assert abs(indexed[j]-val)<1e-6,(name,j,indexed[j],val)
            shifted=np.flatnonzero(a[:,5]!=b[:,5])
            assert len(shifted)>0
            cuts=[int(a[j,0]) for j in sorted({shifted[0]-1,shifted[0],shifted[-1],shifted[-1]+1})]
            for action,at in [('split',0)]+[('cut',pos) for pos in cuts]:
                after=run(action,at)
                assert full==after,(name,mode,action,at)
                report.append(dict(id=name,mode=mode,pad=pad,test=action,samples=at,frames=len(a),
                                   edited=len(shifted),pcm=hashlib.sha256(payload).hexdigest(),
                                   clean=hashlib.sha256(full).hexdigest(),replay=hashlib.sha256(after).hexdigest()))
    write(out/'real','reset.csv',report)
    print(len(report),'block and reset checks',sum(r['frames'] for r in report),'post-reset or split callbacks')
if __name__=='__main__':check(*map(Path,sys.argv[1:]))
