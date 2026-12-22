"""Screen interrupted tracks by source and replay. Never assign tracker failures from timestamps alone."""
import collections,re,sys
from score import catalog,read,write,matrix,results,name,pcm,math
import numpy as np
from functools import lru_cache
def ids(rows):return len({r['id']for r in rows})
byid={c['id']:c for c in catalog}
def db(x):return 10*math.log10(max(1e-14,float(np.mean(x*x))))
@lru_cache(maxsize=20)
def wave(k):
 x=np.fromfile(pcm(byid[k],48000,'direct'),dtype='=f4')[24000:].astype(float)
 return x
@lru_cache(maxsize=None)
def assess(k,start_ms,stop_ms):
 # Independent of the pitch published by the tuner. Restrict the query to a complete blank/wrong span.
 c=byid[k]
 x=wave(k)
 f=440*2**((int(c['midi'])-69)/12)
 start=max(0,math.ceil(48*start_ms))
 stop=min(len(x),math.floor(48*stop_ms))
 # Use the center of the missing interval. Include no preceding or following confirmed hop.
 n=min(7680,stop-start)
 idx=(stop+start-n)//2
 y=x[idx:idx+n].copy()
 y-=y.mean()
 early=db(x[round(.10*48000):min(round(.35*48000),start)]) if start>=7200 else db(x[:start])
 level=db(y)
 def blank(reason):return dict(db_early=round(early,2),db_mid=round(level,2),drop_db=round(early-level,2),cycles=round(n*f/48000,2),corr='',offset_c='',lines='',supported=0,evidence=reason)
 if n*f/48000<5:return blank('short')
 # Fractional-delay normalized autocorrelation around one nominal period. Search a wider band to avoid clipping offsets.
 center=48000/f
 a=max(2,int(center*2**(-100/1200))-1)
 b=math.ceil(center*2**(100/1200))+1
 size=1<<(2*len(y)-1).bit_length()
 auto=np.fft.irfft(abs(np.fft.rfft(y,size))**2,size)[a:b+1]
 energy=np.r_[0.,np.cumsum(y*y)]
 tau=np.arange(a,b+1)
 norm=auto/np.sqrt(np.maximum(1e-25,energy[n-tau]*(energy[n]-energy[tau])))
 i=int(np.argmax(norm))
 if i==0 or i==len(norm)-1:return blank('no_peak')
 l,m,h=norm[i-1:i+2]
 sub=.5*(h-l)/max(1e-15,2*m-l-h)
 cents=1200*math.log2(center/(i+a+sub))
 corr=float(m+.25*(h-l)*sub)
 r=blank('uncertain')
 r.update(corr=round(corr,5),offset_c=round(cents,3))
 if abs(cents)<50 and corr>=.80 and level>=-60:
  r['evidence']='falling' if early-level>=6 else 'periodic'
 if r['evidence'] in ('falling','periodic') and n*f/48000>=9:
  # Confirm a local fundamental or a coprime pair of partials, independent of the output.
  nf=1<<(8*len(y)-1).bit_length()
  amp=abs(np.fft.rfft(y*np.hanning(n),nf))
  base=nf*f/48000; lines=[];floor=amp.max()*10**(-24/20)
  for k in range(1,9):
   mid=base*k
   if mid+base*.48>=len(amp)-1:break
   left=math.ceil(mid*2**(-50/1200));right=math.floor(mid*2**(50/1200))
   peaks=[j for j in range(left,right+1) if amp[j-1]<amp[j]>=amp[j+1] and amp[j]>=floor]
   side=np.r_[amp[round(mid-.48*base):round(mid-.27*base)],amp[round(mid+.27*base):round(mid+.48*base)]]
   if peaks and max(amp[peaks])>=np.median(side)*10**(12/20):lines.append(k)
  r.update(lines=' '.join(map(str,lines)),supported=int(1 in lines or any(math.gcd(a,b)==1 for a in lines for b in lines)))
 return r
def events(r,tag):
 early=r['early'+tag];late=r['late'+tag];tail=r['end'+tag]
 t=early+late+tail
 scale=1000/int(r['rate'])
 at=lambda j:round((int(r['first_sample'])+j*int(r['step_samples']))*scale,4)
 if '+++' not in t:return
 for m in re.finditer(r'-{3,}|[udUDx]{3,}',t):
  i,j=m.span()
  if '+++' not in t[:i]:continue
  blank=t[i]=='-'
  prev=t[i-3:i]=='+++'
  returned=t[j:j+3]=='+++'
  typ=('blank' if blank else 'off')+'_'+('return' if returned else 'end' if j==len(t) else 'mixed')
  when='early' if j<=len(early) else 'tail' if i>=len(early+late) else 'late'
  st=at(i);end=min(float(r['available_ms']),at(j))
  old=dict(id=r['id'],family=r['family'],instrument=r['instrument'],note=r['note'],review=r['review'],full=int(float(r['available_ms'])>=1000),rate=r['rate'],route=r['route'],mode=r['mode'],version=tag,acquired_500=int('+++' in early),before3=int(prev),event=typ,part=when,start_ms=st,end_ms=end,hops=j-i,late_hops=max(0,min(j,len(early+late))-max(i,len(early))),run=t[i:j])
  old.update(assess(r['id'],st,end))
  yield old
def counts(rows,ev,key):
 a=list(rows); e=list(ev)
 d=dict(group=key,rows=len(a),sources=ids(a),late_hops=sum(len(r['late16']) for r in a))
 for tag in ('15','16'):
  acq=[r for r in a if '+++' in r['early'+tag]]
  d['acq'+tag]=len(acq)
  for s,pattern in [('ok',r'\+'),('blank','-'),('off','[xudUD]'),('oct','[udUD]')]:
   d[s+tag]=sum(len(re.findall(pattern,r['late'+tag]))for r in a)
  sel=[z for z in e if z['version']==tag and z['late_hops']>=3 and z['acquired_500']==1 and z['before3']==1]
  for k,u in [('blank',lambda z:z['event'].startswith('blank')),('return',lambda z:z['event']=='blank_return'),('end',lambda z:z['event']=='blank_end'),('off',lambda z:z['event'].startswith('off')),('periodic',lambda z:z['event'].startswith('blank') and z['evidence'] in ('periodic','falling')),('falling',lambda z:z['event'].startswith('blank') and z['evidence']=='falling'),('confirmed',lambda z:z['event'].startswith('blank') and z['evidence']=='falling' and z['supported'])]:
   f=[z for z in sel if u(z)]
   d[k+'_events'+tag]=len(f)
   d[k+'_ids'+tag]=ids(f)
 for k,fn in [('loss',lambda u,v:u=='+' and v!='+'),('gain',lambda u,v:u!='+' and v=='+'),('bad',lambda u,v:u in '+-' and v not in '+-')]:
  changes=[(r,sum(fn(x,y)for x,y in zip(r['late15'],r['late16'])))for r in a if r['late15']!=r['late16']]
  d[k+'_hops']=sum(n for r,n in changes)
  d[k+'_ids']=ids([r for r,n in changes if n])
 return d
if __name__=='__main__':
 allrows=[];all_ev=[];summary=[]
 for k in matrix:
  p=results/(name(*k)+'.csv')
  if not p.exists():
   assert '--partial'in sys.argv
   continue
  rows=read(p)
  assert len(rows)==3247
  clean=[r for r in rows if not r['review'] and float(r['available_ms'])>=1000]
  assert len(clean)==2984
  ev=[z for r in rows for tag in ('15','16') for z in events(r,tag)]
  used=[z for z in ev if z['full'] and not z['review']]
  summary.append(counts(clean,used,name(*k)))
  allrows+=rows;all_ev+=ev
  print(k,len(ev),summary[-1]['falling_ids16'],summary[-1]['loss_hops'],flush=True)
 def summarize(label,func):
  summary.append(counts([r for r in allrows if func(r)],[z for z in all_ev if func(z)],label))
 def full(r):return not r['review'] and (r['full'] if 'full'in r else float(r['available_ms'])>=1000)
 summarize('full',full)
 summarize('short',lambda r:not r['review'] and not full(r))
 summarize('review',lambda r:bool(r['review']))
 for family in sorted(set(c['family']for c in catalog)):
  summarize(family,lambda r:full(r) and r['family']==family)
 write(results/'summary.csv',summary)
 write(results/'events.csv',all_ev)
 write(results/'changed.csv',[r for r in allrows if r['late15']!=r['late16'] or r['end15']!=r['end16']])
