"""Short diagnostic counterfactuals. Each scratch binary alters just one v016 translation unit."""
from score import read,write,results,w,v,os,Path
from scan import cc,subprocess,sha,math
ref=read(v/'range/real/decay-offsets.csv')
refs=[x for x in ref if x['rate']=='48000' and x['route']=='direct']
assert len(refs)==54
b=w/'16'
def probe(tag,unit,frm,to):
 text=(cc/unit).read_text()
 assert text.count(frm)==1,tag
 src=b/(tag+'.cpp')
 src.write_text(text.replace(frm,to))
 subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(cc),Path(os.environ['D'])/'tests/real/play.cpp',src,b/'core.a','-pthread','-o',b/tag],check=True)
def classify(block,key,pad):
 track=['','','']
 for line in block.splitlines()[1:]:
  sample,ok,hz,*_=line.split(',')
  n=int(sample)-24000-pad
  if n<0:continue
  t=0 if n<24000 else 1 if n<48000 else 2
  track[t]+= '-' if int(ok)==0 else ('+' if abs(1200*math.log2(float(hz)/440)+100*(69-key))<50 else 'x')
 return track
def path(r):
 p=b/(r['id']+'-'+r['pad']+'.pcm')
 if not p.exists():p.write_bytes(b'\0'*(4*int(r['pad']))+(w/'pcm'/(r['id']+'-48000-direct')).read_bytes())
 assert sha(p)==r['sha256']
 return str(p)
cases=[
 ('flux','dsp/spectrum.cpp','if (c > prevC * fluxStepReq','if ((size_ != 4096 || wasContinuous) && c > prevC * fluxStepReq'),
 ('four','mono/scoring.cpp','(nonMultHits >= 2 && strongAdjCoprimePair >= 1)','(nonMultHits >= 2 && strongAdjCoprimePair >= 1 && !(isActiveContinuation && divM == 4))'),
 ('coast','mono/persistence.cpp','!hop.hardPluckOnset && !hop.onsetActive &&\n        hop.pllSteppedPreHmm','!hop.hardPluckOnset &&\n        hop.pllSteppedPreHmm'),
 ('reentry','mono/tracker.cpp','effZombieTail || unpluckedHarmGhost','(effZombieTail && !(releaseAnchorHz_>0 && std::abs(cents(cand.hz,releaseAnchorHz_))<35.0)) || unpluckedHarmGhost')]
def run_probes(items,filename):
 rows=[]
 for item in items:
  tag=item[0]
  if tag!='play':probe(*item)
  for mode in ('standard','strong'):
   sub=[r for r in refs if r['mode']==mode]
   data=''.join(path(r)+'\n' for r in sub)
   out=subprocess.check_output([b/tag,'48000',mode,'-','direct'],input=data,text=True).rstrip().split('\n\n')
   for r,block in zip(sub,out,strict=True):
    a,l,e=classify(block,int(r['id'].split('_')[1]),int(r['pad']))
    if tag=='play':assert [a,l]==[r['first_016'],r['late_016']]
    row=dict(probe=tag,id=r['id'],mode=mode,pad=r['pad'],first=a,late=l,end=e,first_delta=a.count('+')-r['first_016'].count('+'),late_delta=l.count('+')-r['late_016'].count('+'),wrong=(a+l+e).count('x'))
    if row['id']=='meta_049_3' and row['pad']=='0':print(tag,mode,a,l,e,flush=True)
    rows.append(row)
  write(results/filename,rows)
if __name__=='__main__':
 run_probes([('play',),*cases],'probes.csv')
