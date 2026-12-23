"""Rebuild a diagnostic driver from temporary source copies. Verify PCM and published outputs against each production capture."""
from pathlib import Path
import csv,os,collections,subprocess as sp,io
import numpy as np
from audit import settle,key,read,ROOT,s,rate
A,p,APP,core=[Path(os.environ[k])for k in ('AUDIO','PANEL','PROJ','LIB')]
E=APP/'app/src/main/cpp/mono'
O=ROOT/'validation/v0.1.1-dev9'

w=Path.cwd()

rows={key(r):r for r in read(O/'real/remaining.csv')}
positive=[r for r in read(O/'real/cases.csv') if r['version']=='dev9' and r['guide']=='fixed' and r['family']!='Generated' and r['hold']=='1']
seen=set()
for item in positive:
    if item['id'] in seen:continue
    seen.add(item['id'])
    rows[key(item)]=dict(item,departure_ms='600',peak_ms='600')
meta={key(r):r for r in read(p/'long/inputs.csv')}
refs=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
cat={r['id']:r for r in read(A/'catalog.csv')}
settle.c.END=settle.END
def build():
    src=(E/'mono_engine.cpp').read_text()
    src=src.replace('    recoverPartialSeries(published,','    const double preRecovery=published.mono.hz;\n    recoverPartialSeries(published,').replace('    measureDecay(published,','    const double preDecay=published.mono.hz;\n    measureDecay(published,')
    src=src.replace('    // History, recovery','    const double before=published.mono.hz;\n    // History, recovery')
    src=src.replace('    return published;',r'''
    std::fprintf(stderr,"P,%llu,%.17g,%.17g,%.17g,%.17g,%.17g,%d,%d\n",
        (unsigned long long)(input_.end_/input_.hop_-1),lastMonoHz_,preRecovery,preDecay,before,published.mono.hz,int(hop.turnSupported),int(hop.hardPluckOnset));
    return published;''')
    kal=(E.parent/'dsp/kalman.cpp').read_text().replace('    x += K * effInnov;', '''    probeTrust=wTrust;probeK=K;probeEnv=envRatio;probeLife=lifeRatio;probeInnov=effInnov;
    x += K * effInnov;''')
    symbols='double probeTrust,probeK,probeEnv,probeLife,probeInnov;\n'
    trace=r'''
    std::fprintf(stderr,"S,%llu", (unsigned long long)(input_.end_/input_.hop_-1));
    for (double v:{prelimTarget,cents(cand.hz,prelimTarget),detCents,medCents,hasValidLock?lockCents:-9999.0,beforeGates,beforeLanding,fusedCents,prevKalX,outCents,monoKalman_.vel,probeK,probeTrust,probeEnv,probeLife,probeInnov,landing,double(phaseAgrees),double(commonNull),double(pegActiveOrCatchingUp),double(onsetActive),double(phase.inliers),double(phase.crests),double(repluckClampHops_),fletcher_.alphaB,cand.snrProm,cand.clarity,double(pegCatchupHops_)})std::fprintf(stderr,",%.15g",v);
    const double base = prelimTarget * std::exp2(prevKalX/1200.);
    for (int k=1;k<=8;++k) {
        auto partial = k*base;
        auto n=input_.hop_;
        for(double z:{lockIn_.trackCentsRelativeTo(k-1,base),lockIn_.trackConfidence(k-1),lockIn_.trackMagnitude(k-1)/baseGate,double(lockIn_.trackOnSlewCrest(k-1)),fletcher_.stretchAtOrder(k-1)})std::fprintf(stderr,",%.9g",z);
        for(unsigned width:{1u,2u,3u}){
            const auto x=localSlope(input_,input_.end_,partial,n*width);
            std::fprintf(stderr,",%.9g,%.9g,%.9g",x.offset,x.spread,x.level/baseGate);
        }
    }
    std::fprintf(stderr,"\n");
'''
    stro=(E/'strobe.cpp').read_text()
    for tag,extra in [('const double liMaxConf = lockIn_.maxConfidence();','const double beforeGates=fusedCents;'),('if (landing != 0.0) fusedCents =','const double beforeLanding=fusedCents;'),('return prelimTarget * std::exp2(outCents / 1200.0);',trace)]:
        assert stro.count(tag)==1
        stro=stro.replace(tag,extra+'\n    '+tag)
    lib=w/'probe.a'
    lib.write_bytes(core.read_bytes())
    for i,source in [(12,src),(3,symbols+kal),(20,'extern '+symbols+stro)]:
        q=w/f'p{i}.cpp'
        obj=w/f'core_{i}.o'
        q.write_text('#include <cstdio>\n'+source)
        sp.run(['g++','-std=c++17','-O3','-I'+str(E.parent),q,'-c','-o',obj],check=True)
        sp.run(['ar','rcs',lib,obj],check=True)
    return settle.c.driver(APP,lib,w)
exe=build()
records=[]
frames=[]
for row in settle.sources(A):
 name=row['id']
 if not any(k[0]==name for k in rows):continue
 with np.load(p/'traces'/(name+'.npz')) as cap:
  for path,pcm,*_ in settle.prepare(A,cat[name],row):
   for mode in settle.MODES:
    k=name,path,mode
    if k not in rows:continue
    r=rows[k];m=meta[k]; assert s.sha(pcm.tobytes())==m['pcm_sha256']
    out=sp.run([exe,str(row['rate']),str(row['ref']),mode,'mic'],input=pcm.tobytes(),capture_output=True,check=True)
    assert s.sha(out.stdout)==m['stream_sha256'],k
    t,clock,move,_,spec=cap[path]
    stop=settle.CURVES[path][0][-1]
    nom=float(m['nominal'])
    y=settle.rec.as_cents(cap[path+'_'+mode],nom)
    a,j,h=[np.argmin(abs(1000*(t-stop)-float(r[f+'_ms'])))for f in ('arrival','departure','peak')]
    ctrl=('fixed' if path=='through' else 'dry')+'_'+mode
    ref=settle.c.near_at(t,refs[name+'_'+ctrl],clock)
    logs={}
    for line in out.stderr.decode().splitlines():
        tag,idx,*values=line.split(',')
        i=int(idx);v=list(map(float,values))
        fields=('base follow recovered pre public support hard' if tag=='P' else 'target raw limited median pll blend clipped fused prev filtered vel K trust env life innov landing coherent null chase onset inliers crests clamp B snr clarity latch').split()
        if tag=='S':
            fields += [f'{label}_{num}' for num in range(1,9) for label in 'pll conf mag crest stretch x1 d1 m1 x2 d2 m2 x3 d3 m3'.split()]
        entry=dict(zip(fields,v,strict=True))
        if tag=='P':
            for f in fields[:5]:entry[f]=1200*np.log2(entry[f]/nom) if entry[f]>0 else np.nan
        else:
            if entry['pll']==-9999:entry['pll']=np.nan
            for f in fields[1:10]:entry[f]+=1200*np.log2(entry['target']/nom)
        logs.setdefault(i,{}).update(entry)
    part=[]
    for i in range(len(t)):
        d=dict(id=name,path=path,mode=mode,ms=1000*(t[i]-stop),j=i,arrival=int(i==a),peak=int(i==h),dep=int(i==j),guide=ref[i]+move[i],src=spec[i]+move[i],**logs.get(i,{}))
        if np.isfinite(y[i]) and 'public' in d:assert abs(d['public']-y[i])<1e-6
        part.append(d)
        if t[i]-stop>=-.4 and t[i]-stop<=.62:frames.append(d)
    summary=dict(id=name,path=path,mode=mode)
    for f in ('pre','recovered','follow','base','filtered','fused','blend','median','pll','raw','public'):
        ys=np.array([v.get(f,np.nan) if np.isfinite(y[i]) else np.nan for i,v in enumerate(part)])
        q=rate(t,stop,move,ys,ref,row['drift'],row['amount'])[0]
        summary[f+'_lost']=q['departed']
        summary[f+'_arrived']=q['arrived']
        summary[f+'_delta']=ys[h]-ys[a]
        summary[f+'_touched']=int(np.any(abs((ys-y)[a:][t[a:]<=stop+.6])>1e-6))
    records.append(summary)
def save(name,data):
 with open(name,'w')as f:
    c=csv.DictWriter(f,sorted(set().union(*(r.keys() for r in data))));c.writeheader();c.writerows(data)
save('frames.csv',frames);save('summary.csv',records)
print(len(records),len(frames))
print({k:sum(x[k]for x in records)for k in records[0] if k.endswith(('_lost','_arrived','_touched'))})
