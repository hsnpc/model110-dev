"""Replay both frozen builds at native and attenuated levels. Run with tests/release16 on PYTHONPATH."""
import csv,os,json,math,subprocess,time,hashlib,sys,io,gzip
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
w=Path(os.environ['W']); out=w/'streams';out.mkdir(exist_ok=True)
v=Path(os.environ['V']);bank=Path(os.environ['R']);cc=Path(os.environ['C'])
catalog=list(csv.DictReader((v/'range/range/catalog.csv').open()))
assert len(catalog)==len({x['clip_sha256'] for x in catalog})==3247
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
cache=w/'pcm';cache.mkdir(exist_ok=True)
def pcm(c,rate,stage):
 return cache/f"{c['id']}-{rate}-{stage}"
def prep(c):
 path=bank/c['clip']
 assert sha(path)==c['clip_sha256']
 x,s=sf.read(path)
 assert s==int(c['sr']) and int(c['onset_clip_sample'])==s//2 and abs(len(x)/s-.5-float(c['available_ms'])/1000)<.000006
 for rate in (48000,44100):
  g=math.gcd(rate,s)
  y=resample_poly(x,rate//g,s//g,window=('kaiser',8.6))
  for suffix,gain in [('direct',1.),('mic',10**(-42/20))]:
   (y*gain).astype('=f4').tofile(pcm(c,rate,suffix))
builds=json.loads((v/'range/binary-digests.json').read_text())
def compile_derived():
 for t in (15,16):
  d=w/str(t)
  for k in ['play','core.a']:assert sha(d/k)==builds['v0'+str(t)][k]
  src=Path(os.environ['D'])/'tests/real/play.cpp'
  orig=src.read_text()
  assert orig.count('strong ? -68.0 : -66.0;')==1
  (d/'pro.cpp').write_text(orig.replace('strong ? -68.0 : -66.0;', '-66.0;'))
  inc=cc if t==16 else Path(os.environ['B'])/'app/src/main/cpp'
  subprocess.run(['g++','-O3','-std=c++17','-Werror','-Wall','-Wextra','-I'+str(inc),d/'pro.cpp',d/'core.a','-pthread','-o',d/'pro'],check=True)
def task(arg):
 rate,route,mode,i=arg
 batch=catalog[i:i+10]
 source=''.join(str(pcm(c,rate,route))+'\n' for c in batch)
 for t in (16,15):
  path=out/f'{rate}-{route}-{mode}-{i:04}-{t}.gz'
  if path.exists():continue
  binary=w/str(t)/('pro' if mode=='prostrong' else 'play')
  data=subprocess.check_output([binary,str(rate),('standard' if mode=='standard' else 'strong'),'-',route],input=source.encode())
  assert data.count(b'sample,tracked,')==len(batch) and data.endswith(b'\n\n')
  path.with_suffix('.tmp').write_bytes(gzip.compress(data,compresslevel=1,mtime=0))
  path.with_suffix('.tmp').rename(path)
 return len(batch)
matrix=[(s,k,m) for s,k in [(48000,'direct'),(48000,'mic'),(44100,'direct'),(44100,'mic')] for m in (['standard','strong','prostrong'] if k=='mic' else ['standard','strong'])]
if __name__=='__main__':
 compile_derived()
 start=time.monotonic()
 with ThreadPoolExecutor(int(os.environ.get('JOBS','8'))) as pool:
  if '--cached' not in sys.argv:list(pool.map(prep,catalog))
  for rate,route,mode in matrix:
   n=0
   for k in pool.map(task,[(rate,route,mode,i)for i in range(0,len(catalog),10)]):
    n+=k
    if n%500==0 or n==len(catalog): print(rate,route,mode,n,round(time.monotonic()-start),flush=True)
