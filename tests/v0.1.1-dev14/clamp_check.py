"""Diagnostic ablations on the dev13 host only. No changes to project files."""
import shutil
from audit import settle as p,rate,key,read,digest,ROOT
from pathlib import Path
import os,sys,io,csv,subprocess,hashlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
J,bank,Y,app,core=map(Path,sys.argv[1:])
J.mkdir(parents=True,exist_ok=True)
p.c.END=p.END
D=ROOT
L=ROOT/'validation/v0.1.1-dev13'
catalog={r['id']:r for r in read(bank/'catalog.csv')}
primary={'dev13':{key(r):r for r in read(Y/'long/inputs.csv')}}
code=app/'app/src/main/cpp/mono/strobe.cpp'
inc=code.parent.parent
stem=code.read_text()
line='detCents = std::clamp(detCents, monoKalman_.x - 1.60, monoKalman_.x + 0.95);'
assert stem.count(line)==1
def build(tag,code):
    d=J/tag
    d.mkdir(exist_ok=True)
    x=d/'test.cpp';obj=d/'core_20.o';lib=d/'test.a'
    x.write_text(code)
    shutil.copyfile(core,lib)
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(inc),'-c',x,'-o',obj],check=True)
    subprocess.run(['ar','rcs',lib,obj],check=True)
    return p.c.driver(app,lib,d)
drivers={'no_limit':build('no_limit',stem.replace(line,'// Diagnostic only. Keep the clamp timer and all lock checks.'))}
org={key(r):r for r in read(L/'real/scores.csv')if r['v']=='13'and r['family']!='Generated'}
sample={k:r for k,r in org.items() if r['departed']=='1' or r['hold']=='1' or r['over1_run']=='1'}
print('study',len(sample),'n hold',sum(int(x['hold'])for x in sample.values()),flush=True)
fixed=dict(np.load(D/'validation/v018/motion/v017/controls.npz'))
def run(r):
 name=r['id']
 ss=[k for k in sample if k[0]==name]
 if not ss:return []
 out=[]
 with np.load(Y/'traces'/(name+'.npz'))as data:
  for path,pcm,nom,_,_,_,_,_,_,_ in p.prepare(bank,catalog[name],r):
   for mode in p.MODES:
    k=name,path,mode
    if k not in sample:continue
    q=sample[k]
    tx,clock,move,_,spec=data[path]
    stop=p.CURVES[path][0][-1];near=(tx>=stop+.1)&(tx<=stop+.6)
    guide=p.c.near_at(tx,fixed[name+'_'+('fixed'if path=='through'else'dry')+'_'+mode],clock)
    base=data[path+'_'+mode];y=p.rec.as_cents(base,nom)
    m=primary['dev13'][k]
    assert hashlib.sha256(pcm.tobytes()).hexdigest()==m['pcm_sha256']and digest(base)==m['stream_sha256']
    for tag,exe in drivers.items():
     raw=subprocess.check_output([exe,str(r['rate']),str(r['ref']),mode,'mic'],input=pcm.tobytes())
     tr=np.loadtxt(io.BytesIO(raw),delimiter=',')
     est=p.rec.as_cents(tr,nom)
     stats,o,j=rate(tx,stop,move,est,guide,r['drift'],r['amount'])
     stats['unresolved']=int(stats['over1_run']and not stats['terminal3'])
     z=dict(id=name,mode=mode,path=path,tag=tag,edits=int(sum(base[:,2]!=tr[:,2])),labels=int(sum((base[:,1]!=tr[:,1])|(base[:,3]!=tr[:,3]))),strobe=int(sum(np.any(base[:,6:]!=tr[:,6:],axis=1))),late_before=round(float(y[near][-1]-guide[near][-1]-move[near][-1]),4),late_after=round(float(est[near][-1]-guide[near][-1]-move[near][-1]),4))
     for col in ['arrived','eligible_after','departed','unresolved','over1_run','over5_run','hold','valid','terminal3','peak_after','arrival_ms','absolute_c']:
      z[col+'0']=q[col];z[col+'1']=stats[col]
     tol=min(1.,abs(float(r['amount']))/4.)
     after=near&((tx-stop)*1e3>float(q['arrival_ms'])+.00001)
     valid=after&(abs(guide-r['drift'])<=50)&(abs(est-r['drift']-move)<=50)
     err=abs(est-guide-move)
     z['mask_loss']=int(p.rec.first3((err>tol)&valid)is not None)
     z['mask_count']=int(valid.sum());z['original_count']=int(q['n_after'])-int(q['unavailable_after'])
     out.append(z)
 return out
src=p.sources(bank)
rows=[]
with ThreadPoolExecutor(5) as pool:
 for i,part in enumerate(pool.map(run,src),1):
  rows+=part
  if i%24==0:print(i,len(rows),flush=True)
assert len(rows)==len(sample)
with open(J/'isolated.csv','w')as f:
 w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
for label,grp in [('lost',[x for x in rows if int(x['departed0'])]),('severe',[x for x in rows if int(x['unresolved0'])]),('hold',[x for x in rows if int(x['hold0'])])]:
 print(label,len(grp),'changed,labels,strobe,still loss on original clock,less coverage',*[sum(int(x[k])>0 for x in grp)for k in ['edits','labels','strobe','mask_loss']],sum(x['mask_count']<x['original_count']for x in grp))
 for key0 in ['arrived','eligible_after','departed','unresolved','over1_run','over5_run','hold','valid','terminal3']:
  print(key0,*[sum(int(q[key0+v])for q in grp)for v in ['0','1']])
for x in rows:
 if int(x['unresolved0'])and int(x['edits']):print(x['id'],x['mode'],x['path'],*[x[k]for k in ['late_before','late_after','peak_after0','peak_after1','arrived1','eligible_after1','departed1','unresolved1','mask_loss','terminal31','labels','strobe']])
