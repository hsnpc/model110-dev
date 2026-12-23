from pathlib import Path
import csv,os,hashlib, subprocess as sp,sys
import numpy as np,io,collections
W,D,A,E,R,O=[Path(os.environ[k]) for k in ('W','D','AUDIO','E','R','O')]
E=Path(os.environ["APP8"])/"app/src/main/cpp/mono"
from audit import settle,key,read,ROOT,s,rate
w=Path.cwd()
src=(E/'mono_engine.cpp').read_text()
p=src.index('    if (published.mono.detection',src.index('    // History, recovery'))
q=src.index('    return published;',p)
code=src[p:q].replace('refineTurn(published.mono, hop);','{ called=true; refineTurn(published.mono, hop); }')
src='#include <cstdio>\n'+src[:p]+'''
    const double inHz=published.mono.hz;
    bool called=false;
'''+code+'''
    std::fprintf(stderr,"%llu,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%d,%d,%d,%d,%d,%d\\n",(unsigned long long)(input_.end_/input_.hop_-1),int(called),inHz,published.mono.hz,lastMonoHz_,motionOutputHz_,postDipHz_,int(hop.turnSupported),int(hop.hardPluckOnset),int(turn_.end==input_.end_),int(carrierRun_.end==input_.end_),int(sparseRun_.end==input_.end_),int(cycle_.end==input_.end_));
'''+src[q:]
Path('path.cpp').write_text(src)
sp.run(['g++','-std=c++17','-O3','-I'+str(E.parent),'-c','path.cpp','-o','core_12.o'],check=True)
Path('survey.a').write_bytes((R/'dev8/native/core.a').read_bytes())
sp.run(['ar','rcs','survey.a','core_12.o'],check=True)
exe=settle.c.driver(Path(os.environ['APP8']),w/'survey.a',w)
rows={key(v):v for v in read(O/'baseline/cases.csv') if v['family']!='Generated' and v['guide']=='fixed' and v['version']=='dev8' and int(v['departed'])}
meta={key(v):v for v in read(R/'dev8/panel/long/inputs.csv')}
settle.c.END=settle.END
cat={v['id']:v for v in read(A/'catalog.csv')}
refs=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
records=[]
for row in settle.sources(A):
 name=row['id']
 if not any(u[0]==name for u in rows):continue
 with np.load(R/'dev8/panel/traces'/(name+'.npz')) as cap:
  for path,pcm,*_ in settle.prepare(A,cat[name],row):
   for mode in settle.MODES:
    k=(name,path,mode)
    if k not in rows:continue
    r=rows[k];m=meta[k]; assert s.sha(pcm.tobytes())==m['pcm_sha256']
    out=sp.run([exe,str(row['rate']),str(row['ref']),mode,'mic'],input=pcm.tobytes(),capture_output=True,check=True)
    assert s.sha(out.stdout)==m['stream_sha256']
    t,clock,move,_,spec=cap[path]
    obs=np.loadtxt(io.BytesIO(out.stderr),delimiter=',',ndmin=2)
    stop=settle.CURVES[path][0][-1]
    y=settle.rec.as_cents(cap[path+'_'+mode],float(m['nominal']))
    a=np.argmin(abs(1000*(t-stop)-float(r['arrival_ms'])))
    j=np.argmin(abs(1000*(t-stop)-float(r['departure_ms'])))
    u=obs[:,0].astype(int)
    selected=(u>=a)&(t[u]<=stop+.6)
    near=(u>=j-2)&(u<=j+2)
    changed=(obs[:,2]!=obs[:,3])
    assert np.allclose(cap[path+'_'+mode][u,2],obs[:,3],rtol=1e-12)
    alt=cap[path+'_'+mode].copy()
    alt[u,2]=obs[:,2]
    z=settle.rec.as_cents(alt,float(m['nominal']))
    ctrl=('fixed' if path=='through' else 'dry')+'_'+mode
    ref=settle.c.near_at(t,refs[name+'_'+ctrl],clock)
    old=rate(t,stop,move,z,ref,row['drift'],row['amount'])[0]
    rec=dict(id=name,path=path,mode=mode,priority=int(r['over1_run'])*(1-int(r['terminal3'])),severe=int(r['over5_run']),postflag=np.any(changed&selected),around=np.any(changed&near),all=np.any(changed),active=np.any(obs[near,1]>0),motion=np.any(obs[near,5]>0),dip=np.any(obs[near,6]>0),missing=np.any(obs[near,7]==0),onset=np.any(obs[near,8]>0),before_arr=old['arrived'],before_dep=old['departed'],before_term=old['terminal3'],prior=max(abs(z-y)[np.isfinite(y-z)],default=0))
    records.append(rec)
with open(O/"baseline/paths.csv",'w') as f:
 c=csv.DictWriter(f,records[0]);c.writeheader();c.writerows(records)
for group in [records,[x for x in records if x['priority']],[x for x in records if x['severe']]]:
 print(len(group),{g:sum(int(x[g]) for x in group) for g in list(group[0])[5:-1]})
print('priority')
for row in records:
 if row['priority']:print(*[row[x] for x in ['id','path','mode','all','around','motion','dip','missing','onset','prior']])
