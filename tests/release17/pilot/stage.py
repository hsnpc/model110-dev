"""Observe the first blank in every v016 screen-positive run. Retain the final decision after any HMM previews."""
from score import results,write,read,w,os,Path,catalog,tracks
from scan import cc,pcm,subprocess,csv,math
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
b=w/'16'
def instrument():
 units=['analysis.cpp','mono/mono_engine.cpp','mono/selection.cpp','mono/tracker.cpp']
 def hook(s,key,code):
  assert s.count(key)==1,key
  return s.replace(key,code+'\n'+key)
 paths=[]
 for i,unit in enumerate(units):
  s=(cc/unit).read_text()
  if i==0:
   s=hook(s,'    if (muted_ || rms < effectiveGate || input_.end_ < minReadySamples)',r'''    std::fprintf(stderr,"start,%llu,%.9g,%.9g\n",(unsigned long long)result.inputSamples,rms,effectiveGate);''')
   s=hook(s,'    return mono_.analyse(result, peaks, *specPtr,',r'''    std::fprintf(stderr,"analysis,%zu\n",size);''')
  if i==1:
   s=hook(s,'    const bool pllHoldingMusical =',r'''    int dbg=std::atoi(std::getenv("STATE"));
    std::fprintf(stderr,"pre,%d,%.5f,%.5f,%d,%d,%d,%.5f,%.5f,%.8g\n",hmm_.activeState_,hop.prePllConf,hop.prePllF0,hop.prePllTracks,int(hop.onsetActive),int(hop.hardPluckOnset),nsdf.hz,nsdf.clarity,hop.peaks.musicalRms);''')
   s=hook(s,'    updatePersistence(hop);',r'''    std::fprintf(stderr,"merged,%d\n",int(hop.stateObs[dbg].valid));''')
   s=hook(s,'    const double hmmEnvRms =',r'''    std::fprintf(stderr,"persist,%d\n",int(hop.stateObs[dbg].valid));''')
   s=hook(s,'    Frame published = selectAndPublish',r'''    std::fprintf(stderr,"verified,%d\n",int(hop.stateObs[dbg].valid));''')
  if i==2:
   s=hook(s,'    if (!win.valid) {',r'''    std::fprintf(stderr,"win,%d,%d,%.6g\n",int(win.valid),hmm_.activeState_,win.hz);''')
  if i==3:
   s=hook(s,'        nextLog[s] = bestPrior + lObs;',r'''        if(s==std::atoi(std::getenv("STATE")))std::fprintf(stderr,"obs,%d,%.5f,%d,%.4f,%.4f\n",int(cand.valid),cand.hz,int(zombieTailBlocked),lObs,bestPrior);''')
  p=b/f'stage-{i}.cpp';p.write_text('#include <cstdio>\n#include <cstdlib>\n'+s)
  paths.append(p)
 for exe,src in [('stage',Path(os.environ['D'])/'tests/real/play.cpp'),('stage-pro',b/'pro.cpp')]:
  subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(cc),src,*paths,b/'core.a','-pthread','-o',b/exe],check=True)
columns=dict(start='sample rms gate',analysis='window',pre='old_state confidence pll_hz partials onset hard nsdf_hz clarity musical',merged='merged',persist='persist',verified='verified',obs='candidate candidate_hz tail_block obs prior',win='win state win_hz')
fields=' '.join(columns.values()).split()
def phase(z):
 if not z['window']:return 'front'
 if not z['old_state']:return 'settling'
 if not z['merged']:return 'level'
 if z['win']=='1':return 'publish'
 if z['candidate']=='1':return 'tracker'
 if z['verified']=='1':return 'selection'
 if z['persist']=='1':return 'filter'
 if z['merged']=='1':return 'persistence'
 return 'no_candidate'
byid={c['id']:c for c in catalog}
def work(z):
 c=byid[z['id']];rate=int(z['rate']);mode=z['mode'];route=z['route']
 exe='stage-pro' if mode=='prostrong'else 'stage'
 args=[str(rate),'standard' if mode=='standard'else 'strong',pcm(c,rate,route),route]
 p=subprocess.run([b/exe,*args],capture_output=True,check=True,env={**os.environ,'STATE':str(int(c['midi'])-7)})
 assert p.stdout==subprocess.check_output([b/('pro'if mode=='prostrong'else 'play'),*args])
 a,l,e,s,step=tracks(p.stdout.decode().strip(),rate,c)
 assert l==z['late16']
 frames={}
 for r in csv.reader(p.stderr.decode().splitlines()):
  if r[0]=='start':
   cur=dict.fromkeys(fields,'')
   frames[int(r[1])]=cur
  cur.update(zip(columns[r[0]].split(),r[1:],strict=True))
 i=round((float(z['start_ms'])*rate/1000-s)/step)
 t=a+l+e;n=int(z['hops'])
 assert t[i-3:i]=='+++' and t[i:i+n]=='-'*n
 seq=[frames[rate//2+s+j*step]for j in range(i,i+n)]
 x=seq[0]
 return dict(**{k:z[k] for k in 'id family note rate route mode start_ms end_ms hops late_hops event'.split()},phase=phase(x),**x,
     gap_no_merged=sum(f['merged']=='0'for f in seq),gap_front=sum(not f['window']for f in seq),
     gap_blocked=sum(f['tail_block']=='1'and f['candidate']=='1'and f['obs']=='-1.6000'for f in seq),
     gap_next3=int(any(f['candidate']=='1' for f in seq[1:4])))
if __name__=='__main__':
 instrument()
 selected=[r for r in read(results/'queue.csv')if r['version']=='16']
 with ThreadPoolExecutor(7)as pool:data=list(pool.map(work,selected))
 write(results/'stages.csv',data)
 print(Counter(r['phase']for r in data))
