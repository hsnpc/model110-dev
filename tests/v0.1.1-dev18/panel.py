"""Re-run the dev17 direct panel, then stress native and balanced starts.
Replay dev17 and validate both its pitch and strobe digests before comparison.
"""
import gzip,csv,sys,os,hashlib,math,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import soundfile as sf
import numpy as np
from scipy.signal import resample_poly
D=Path(os.environ['DEV'])
V=D/'validation'
B=Path(os.environ['AUDIO'])
sys.path.insert(0,str(D/'tests/v0.1.1-dev2/bank'))
import rings
tag=sys.argv[1]
def read(f):
 with (gzip.open(f,'rt') if str(f).endswith('.gz') else open(f)) as h:return list(csv.DictReader(h))
sha=rings.sha
def key(r):return tuple(r[k] for k in rings.KEY)
ref={key(r):r for r in read(V/'v0.1.1-dev17/regression/bank/replays.csv')}
manifest={r['file']:r['sha256'] for r in read(V/'v0.1.1-dev15/bank/inputs.csv.gz')}
cat={r['id']:r for r in read(B/'catalog.csv')}
raw=read('out/real-base.csv')
priority={r['id'] for r in raw if r['wrong3']=='1' or r['lock']=='0' or r['revs5']!='0'}
worst={}
for r in raw:
 rank=tuple(int(r[k]) for k in ['after','wrong','revs5','span9','miss'])
 ins=r['instrument']
 if ins not in worst or rank>worst[ins][0]:worst[ins]=(rank,r['id'])
stress=set(k for _,k in worst.values())
rows=[]
for r in read(V/'v0.1.1-dev16/regression/bank/strobes.csv.gz'):
 k=key(r)
 if k in ref:r.update(mono=ref[k]['dev17'],rings=ref[k]['rings'],source='dev17')
 elif r['panel']=='native' and r['id'] in priority and r['rate']=='48000' and r['route']=='mic' and r['mode']=='prostrong':r['source']='risk'
 elif r['panel']=='balanced' and r['id'] in stress and r['route']=='mic' and r['mode']=='standard':r['source']='offset'
 else:continue
 rows.append(r)
assert len(ref)==sum(r['source']=='dev17' for r in rows)==366
def render(r):
 z=cat[r['id']];path=B/z['clip']
 assert sha(path.read_bytes())==z['clip_sha256']
 a,s=sf.read(path)
 sr=int(r['rate']);g=math.gcd(sr,s)
 a=resample_poly(a,sr//g,s//g,window=('kaiser',8.6))
 data=(a*(1 if r['route']=='direct' else 10**(-42/20))).astype('=f4').tobytes()
 assert sha(data)==manifest['-'.join(r[k] for k in ['id','rate','route'])]
 return bytes(4*int(r['pad']))+data
def run(exe,r,path):
 raw=subprocess.check_output([exe,r['rate'],r['mode'],'-',r['route']],input=(str(path)+chr(10)).encode())
 parts=[line.split(b'|',1) for line in raw.strip().splitlines()]
 assert len(parts)==1+int(r['hops']),(key(r),len(parts),r['hops'],parts[0][0][:40])
 return b'\n'.join(x[0] for x in parts),sha(b'\n'.join(x[1] for x in parts[1:]))
def score(r,data):
 sr=int(r['rate']);pad=int(r['pad']);z=cat[r['id']]
 f0=440*2**((int(z['midi'])-69)/12)
 e=[];time=[];prev=None;d=None;rev=[0,0,0];valid=0
 for row in data.splitlines()[1:]:
  t,on,h,n,*_=row.split(b',')
  t=int(t)-sr//2-pad
  if 0<=t<round(sr*float(z['available_ms'])/1000):
   time.append(t*1000/sr)
   e.append(round(1200*math.log2(float(h)/f0),4) if int(on) else None)
  if not int(on) or prev!=n:d=None
  else:
   a=1200*math.log2(float(h)/v)
   if d is not None:
    valid+=1
    if d*a<0:
     for j,lim in enumerate((1,3,5)):rev[j]+=min(abs(a),abs(d))>lim
   d=a
  prev=n if int(on) else None;v=float(h)
 seq=''.join('-' if c is None else '+' if abs(c)<50 else 'x' for c in e)
 octs=''.join('y' if c is not None and min(abs(abs(c)-1200),abs(abs(c)-2400))<100 else '-' for c in e)
 lock=seq.find('+++')
 return dict(lock=int(lock>=0),empty=int(seq.count('-')==len(seq)),octave=int('yyy' in octs),bad=int('xxx' in seq),after=int(lock>=0 and 'xxx' in seq[lock+3:]),correct=seq.count('+'),miss=seq.count('-'),t3=round(time[lock+2],4) if lock>=0 else '',windows=valid,r1=rev[0],r3=rev[1],r5=rev[2])
apps={'base':Path('app17'),tag:Path('app18')}
players={t:rings.player(apps[t],Path(t)/'core.a',Path(t)/'ring') for t in apps}
def case(r):
 with tempfile.TemporaryDirectory() as td:
  path=Path(td)/'x';path.write_bytes(render(r))
  new,nr=run(players[tag],r,path)
  old,orr=run(players['base'],r,path)
  assert sha(old)==r['mono'] and orr==r['rings'],(key(r),sha(old),r['mono'],orr,r['rings'])
  return {**{k:r[k] for k in (*rings.KEY,'source')},'instrument':cat[r['id']]['instrument'],'family':cat[r['id']]['family'],'old':sha(old),'new':sha(new),'mono':int(old!=new),'ring':int(orr!=nr),**{prefix+k:x for prefix,block in [('b_',old),('r_',new)] for k,x in score(r,block).items()}}
print(len(rows),flush=True)
if 'smoke' in sys.argv:rows=rows[:2]
with ThreadPoolExecutor(int(os.environ.get('JOBS','4'))) as pool,open('out/bank-'+tag+('.test' if 'smoke' in sys.argv else '.csv'),'w') as h:
 for i,row in enumerate(pool.map(case,rows)):
  if i==0:w=csv.DictWriter(h,row.keys());w.writeheader()
  w.writerow(row)
  if i%100==99:print(i+1,flush=True)
