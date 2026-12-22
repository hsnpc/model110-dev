"""Native bank sweep on both builds. The default uses the frozen v016 pilot tracks."""
import sys,os,subprocess,math,csv,hashlib,io,gzip,time,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here=Path(__file__).resolve().parent
dev=here.parents[2]
lab=Path(os.environ['LAB']);ref=dev/'validation/v017/pilot'
out=Path(os.environ['OUT']);out.mkdir(exist_ok=True,parents=True)
os.environ.update(W=str(lab),C=str(Path(os.environ['APP'])/'app/src/main/cpp'),V=str(dev/'validation/v016'),R=os.environ['AUDIO'],RESULTS=str(ref))
sys.path.insert(0,str(here.parent/'pilot'))
from scan import matrix,catalog,pcm,prep,sha,cc,bank
from score import read,write,tracks,name
byid={c['id']:c for c in catalog}
jobs=int(os.environ.get('JOBS',4))
def build(b,cpp):
 source=(dev/'tests/real/play.cpp').read_text()
 t=b/'pro.cpp'
 t.write_text(source.replace('strong ? -68.0 : -66.0;','-66.0;'))
 subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp),t,b/'core.a','-pthread','-o',b/'pro'],check=True)
def replay(b,rate,route,mode,files):
 cmd=[b/('pro'if mode=='prostrong' else 'play'),str(rate),'standard'if mode=='standard'else 'strong','-',route]
 x=subprocess.check_output(cmd,input=''.join(str(file)+'\n'for file in files),text=True)
 return x.strip().split('\n\n')
def mark(hz,midi):
 if hz<=0:return '-'
 e=round(1200*math.log2(hz/(440*2**((midi-69)/12))),4)
 if abs(e)<50:return '+'
 if abs(abs(e)-1200)<100:return 'd'if e<0 else 'u'
 if abs(abs(e)-2400)<100:return 'D'if e<0 else 'U'
 return 'x'
def full(b,mat,version):
 rate,route,mode=mat
 stem=name(*mat)
 def work(i):
  batch=catalog[i:i+10]
  raw=replay(b,*mat,[pcm(c,rate,route)for c in batch])
  rows=[]
  for c,x in zip(batch,raw,strict=True):
   a,l,e,j,h=tracks(x,rate,c)
   row=dict(id=c['id'],first_sample=j,step_samples=h,early=a,late=l,end=e,sha=hashlib.sha256(x.encode()).hexdigest())
   rows.append(row)
  return rows
 with ThreadPoolExecutor(jobs)as pool:
  rows=[r for group in pool.map(work,range(0,len(catalog),10))for r in group]
 for r,base in zip(rows,read(ref/(stem+'.csv')),strict=True):
  assert all(str(r[k])==base[k] for k in ['id','first_sample','step_samples'])
  if version==16:assert all(r[s]==base[s+'16'] for s in ('early','late','end'))
 write(out/(stem+'-'+str(version)+'.csv'),rows)
 print(stem,version,len(rows),time.ctime(),flush=True)
def offsets(mode):
 # Every pilot positive gets every rate/route/mode. Additional controls cover all other family labels.
 eligible={r['id']for r in read(ref/'queue.csv')if r['version']=='16'}
 assert mode in ['panel','balanced','exhaustive']
 if mode!='exhaustive':
  for label in {c['instrument']for c in catalog}:
   g=[c for c in catalog if c['instrument']==label and not c['review']]
   if g:eligible.add(min(g,key=lambda c:c['clip_sha256'])['id'])
 targets=[c for c in catalog if (c['id'] in eligible)==(mode=='panel') or mode=='exhaustive']
 # Assign each remaining recording to one signal chain by a round-robin
 # permutation within each instrument, without consulting detector outputs.
 cells={}
 for label in sorted({c['instrument']for c in targets}):
  group=sorted((c for c in targets if c['instrument']==label),key=lambda c:c['clip_sha256'])
  shift=len(cells)
  for j,c in enumerate(group):cells[c['id']]=matrix[(j+shift)%len(matrix)]
 old=Path(os.environ['OLD_BIN']);new=Path(os.environ['BIN'])
 def task(arg):
  import tempfile
  c,mat=arg
  rate,route,m=mat
  hop={44100:1050,48000:1144}[rate]
  data=pcm(c,rate,route).read_bytes()
  with tempfile.TemporaryDirectory(dir=lab) as td:
   fs=[]
   for j in range(1,9):
    p=Path(td)/str(j)
    p.write_bytes(bytes(round(hop*j/9)*4)+data);fs.append(p)
   a=replay(old,*mat,fs)
   b=replay(new,*mat,fs)
  rs=[]
  for j,(f,g) in enumerate(zip(a,b,strict=True),1):
   pad=round(hop*j/9)
   row=dict(id=c['id'],family=c['family'],rate=rate,route=route,mode=m,pad=pad)
   for tag,block in [('16',f),('17',g)]:
    t=['','','']
    for line in csv.DictReader(block.splitlines()):
     s=int(line['sample'])-rate//2-pad
     if s<0 or s>=round(float(c['available_ms'])*rate/1000):continue
     t[min(2,2*s//rate)]+=mark(float(line['hz']) if int(line['tracked'])else 0,int(c['midi']))
    row.update({'early'+tag:t[0],'late'+tag:t[1],'end'+tag:t[2]})
   rs.append(row)
  return rs
 for mat in matrix:
  prefix='offset' if mode=='panel' else mode
  p=out/(prefix+'-'+name(*mat)+'.csv')
  selected=[c for c in targets if mode!='balanced' or cells[c['id']]==mat]
  if p.exists():continue
  with ThreadPoolExecutor(jobs)as pool:
   rows=[r for batch in pool.map(task,[(c,mat)for c in selected])for r in batch]
  write(p,rows)
  print(p.stem,len(rows),time.ctime(),flush=True)
if __name__=='__main__':
 action=sys.argv[1]
 if action=='prep':
  with ThreadPoolExecutor(jobs)as pool:list(pool.map(prep,catalog))
 elif action=='build':
  build(Path(os.environ['BIN']),cc)
  build(Path(os.environ['OLD_BIN']),Path(os.environ['OLD_APP'])/'app/src/main/cpp')
 elif action=='offset':offsets(sys.argv[2])
 elif action=='run':
  tag=int(sys.argv[2]);b=Path(os.environ['BIN' if tag==17 else 'OLD_BIN'])
  for mat in matrix:
   if (out/(name(*mat)+'-'+str(tag)+'.csv')).exists():continue
   full(b,mat,tag)
