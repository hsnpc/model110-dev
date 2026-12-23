"""Trace every affected dev7 stream with its original unturned control.
The observer is linked outside the app and must preserve each public digest.
"""
import sys,csv,hashlib,gzip,subprocess,shutil,io,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audit import settle,key,read,ROOT,s,write
from argparse import ArgumentParser
from collections import Counter
from statistics import median

FIELDS='j target filtered raw median pll fused landing velocity weight agree null chase onset lock inliers crests gated filtered0 speed0 clamp alpha snr clarity pregate'.split()
PARTS='pitch conf crest mag slope spread level prevSlope prevLevel'.split()
TRACE=r'''
    std::fprintf(stderr,"%llu", (unsigned long long)(input_.end_/input_.hop_-1));
    auto logField = [](double x){std::fprintf(stderr,",%.15g",x);};
    for(double v: {prelimTarget, outCents, cents(cand.hz,prelimTarget), medCents,
                 lockCents,fusedCents,landing,monoKalman_.vel,lockWeight,double(phaseAgrees),
                 double(commonNull),double(pegActiveOrCatchingUp),double(onsetActive),
                 double(hasValidLock),double(phase.inliers),double(phase.crests),
                 baseGate,prevKalX,speed0,double(repluckClampHops_),fletcher_.alphaB,
                 cand.snrProm,cand.clarity,preGate}) logField(v);
    double mid = prelimTarget * std::exp2(outCents / 1200.0);
    for(unsigned k=0;k<8;k++){
        const double hz=(k+1)*mid;
        const auto f = localSlope(input_,input_.end_,hz);
        const auto g = localSlope(input_,input_.end_-2*input_.hop_,hz);
        for(double v:{lockIn_.trackCentsRelativeTo(k,mid)-fletcher_.stretchAtOrder(k),
                  lockIn_.trackConfidence(k),double(lockIn_.trackOnSlewCrest(k)),
                  lockIn_.trackMagnitude(k),f.offset,f.spread,f.level,g.offset,g.level}) logField(v);
    }
    std::fprintf(stderr,"\n");
'''
def build(app,core,work):
    cpp=app/'app/src/main/cpp'
    src='#include <cstdio>\n'+(cpp/'mono/strobe.cpp').read_text()
    for tag,code in [('const double liMaxConf = lockIn_.maxConfidence();','const double preGate=fusedCents;'),
                     ('const double prevKalX = monoKalman_.x;','const double speed0=monoKalman_.vel;'),
                     ('return prelimTarget * std::exp2(outCents / 1200.0);',TRACE)]:
        assert src.count(tag)==1
        src=src.replace(tag,code+'\n    '+tag)
    (work/'trace.cpp').write_text(src)
    shutil.copyfile(core,work/'trace.a')
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp),work/'trace.cpp','-c','-o',work/'core_20.o'],check=True)
    subprocess.run(['ar','rcs',work/'trace.a',work/'core_20.o'],check=True)
    return settle.c.driver(app,work/'trace.a',work)
def observe(args):
    m={key(r):r for r in read(args.base/'long/inputs.csv')}
    affected={key(r):r for r in read(args.out/'peaks.csv')}
    need=set(affected)
    need|={(i,'fixed' if p=='through' else 'dry',u)for i,p,u in need}
    refs=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
    cat={r['id']:r for r in read(args.audio/'catalog.csv')}
    settle.c.END=settle.END
    rows=[row for row in settle.sources(args.audio) if any(row['id']==x[0] for x in need)]
    print('Requested',len(need),'streams,',len(affected),'departures',flush=True)
    def run(row):
        name=row['id']
        records=[]
        with np.load(args.base/'traces'/(name+'.npz')) as cap:
            for path,pcm,*_ in settle.prepare(args.audio,cat[name],row):
                t,clock,move,_,src=cap[path]
                stop=settle.CURVES[path][0][-1]
                for mode in settle.MODES:
                    k=(name,path,mode)
                    if k not in need:continue
                    assert s.sha(pcm.tobytes())==m[k]['pcm_sha256']
                    p=subprocess.run([exe,str(row['rate']),str(row['ref']),mode,'mic'],input=pcm.tobytes(),capture_output=True,check=True)
                    assert s.sha(p.stdout)==m[k]['stream_sha256']
                    f=np.loadtxt(io.BytesIO(p.stderr),delimiter=',',ndmin=2)
                    target=float(m[k]['nominal'])
                    y=settle.rec.as_cents(cap[path+'_'+mode],target)
                    control='fixed' if path in ('fixed','through') else 'dry'
                    ref=settle.c.near_at(t,refs[name+'_'+control+'_'+mode],clock)+move
                    for a in f:
                        i=int(a[0])
                        a[2:7]+=1200*np.log2(a[1]/target)
                        a[18]+=1200*np.log2(a[1]/target)
                        a[23]+=1200*np.log2(a[1]/target)
                        if not a[14]:a[5]=np.nan
                        records.append([*k, row['family'],row['amount'],int(k in affected),1000*(t[i]-stop),ref[i],src[i]+move[i],y[i],*a])
        return records
    with tempfile.TemporaryDirectory() as tmp,gzip.open(args.out/'observer.csv.gz','wt',newline='') as h:
        exe=build(args.app,args.core,Path(tmp))
        w=csv.writer(h,lineterminator='\n')
        names='id path mode family amount affected ms ref spectrum public'.split()+FIELDS+[f'{a}{k+1}' for k in range(8) for a in PARTS]
        w.writerow(names)
        with ThreadPoolExecutor(args.jobs) as pool:
            for batch in pool.map(run,rows):
                for r in batch:
                    assert len(names)==len(r)
                    w.writerow(['%.9g'%v if isinstance(v,float) else v for v in r])
    with gzip.open(args.out/'observer.csv.gz','rt') as h:counts=Counter(key(r) for r in csv.DictReader(h))
    assert set(counts)==need
    print('Verified',len(counts),'digests',sum(counts.values()),'observations')
if __name__=='__main__':
    p=ArgumentParser()
    for k in ('base','out','app','core','audio'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    observe(p.parse_args())
