"""Concatenate recordings at controlled boundaries to challenge note changes.
This is a test of acquisition, not a recording of a real legato transition.
"""
import numpy as np
import os,csv,sys,math,subprocess,io
from pathlib import Path
from scipy.signal import resample_poly
from native import bank,pcm
from concurrent.futures import ThreadPoolExecutor
f=Path(os.environ.get('GUITAR_PCM','mic48k.f32le'))
g=np.fromfile(f,dtype='<f4')
def seconds(a,b):
 return g[round((a-.0426667)*48000):round((b-.0426667)*48000)]
def raw(r):
 a=np.frombuffer(pcm(r),dtype='<f4')
 sr=int(r['sr']);m=math.gcd(48000,sr)
 return resample_poly(a,48000//m,sr//m,window=('kaiser',8.6)).astype('<f4')
cat=list(csv.DictReader(open(bank/'catalog.csv')))
base={r['id']:r for r in csv.DictReader(open('out/real-base.csv'))}
clean=[r for r in cat if not r['review'] and base[r['id']]['lock']=='1' and base[r['id']]['wrong3']=='0']
tests=[]
for at in [35.2,52.16,68.05]:
 for idx,on in enumerate((18.25,25.1)):
  for pad in (0,286,572,858):
   tests.append(('B3-'+str(idx+1),59,at,0,pad,seconds(on-.07,on+1.15),.07,'B3'))
for fam in sorted(set(r['family'] for r in clean)):
 pool=[r for r in clean if r['family']==fam]
 for r in sorted(pool,key=lambda r:(-int(r['midi']),r['id']))[:3]:
  y=raw(r)[24000-3360:24000+48000]
  for gain in [0,-24]:
   for at in [52.16,68.05]:
    tests.append((r['id'],int(r['midi']),at,gain,0,y,.07,fam))
def run(test):
 name,midi,at,gain,pad,a,lead,fam=test
 low=seconds(at-1.45,at)
 data=np.concatenate([low,a*10**(gain/20)]).astype('<f4').tobytes()
 result=dict(id=name,family=fam,midi=midi,at=at,gain=gain,pad=pad)
 for version in ('base','product'):
  y=subprocess.check_output([version+'/runner','-66','0','0',str(pad)],input=data)
  a=np.loadtxt(io.BytesIO(y),delimiter=',');t=a[:,0]-.0426667-len(low)/48000-lead
  target=440*2**((midi-69)/12)
  ok=(abs(1200*np.log2(np.maximum(a[:,3],1)/target))<50)&(t>=0)
  z=np.where(ok[2:]&ok[1:-1]&ok[:-2])[0]
  result[version+'_hits']=int(sum(ok))
  result[version+'_ms']=round(1000*t[z[0]+2],3) if len(z) else ''
 return result
with ThreadPoolExecutor(2) as p,open('out/handoff.csv','w') as f:
 for i,r in enumerate(p.map(run,tests)):
  if i==0:w=csv.DictWriter(f,r.keys());w.writeheader()
  w.writerow(r)
print(len(tests))
