"""Replay only the flagged 48 kHz direct cases, testing transfer of four diagnostic changes."""
from subsets import *
from scan import subprocess,w
def nbad(t):return sum(c not in '+-' for c in t)
def triplet(t):return bool(re.search('[xudUD]{3}',t))
def grade(block,c):
 from score import tracks
 return tracks(block,48000,c)[:3]
q=read(results/'queue.csv')
rows=[]
for mode in ['standard','strong']:
 inputs=[r for r in read(results/f'48000-direct-{mode}.csv') if r['id'] in {z['id']for z in q if z['version']=='16' and z['rate']=='48000' and z['route']=='direct' and z['mode']==mode}]
 data=''.join(str(pcm(c,48000,'direct'))+'\n'for c in inputs)
 for tag in ['play','four','coast','flux','reentry','narrow']:
  blocks=subprocess.check_output([w/'16'/tag,'48000',mode,'-','direct'],input=data,text=True).strip().split('\n\n')
  for r,b in zip(inputs,blocks,strict=True):
   a,l,e=grade(b,byid[r['id']])
   x,y,z=r['early16'],r['late16'],r['end16']
   if tag=='play':assert (x,y,z)==(a,l,e)
   rows.append(dict(probe=tag,id=r['id'],family=r['family'],instrument=r['instrument'],note=r['note'],mode=mode,early=a,late=l,end=e,
     early_delta=a.count('+')-x.count('+'),late_delta=l.count('+')-y.count('+'),tail_delta=e.count('+')-z.count('+'),
     lost=sum(i=='+'and j!='+'for i,j in zip(y,l)),gained=sum(i!='+' and j=='+'for i,j in zip(y,l)),
     new_off=sum(i in '+-'and j not in '+-'for i,j in zip(x+y+z,a+l+e)),new_run=int(triplet(a+l+e)and not triplet(x+y+z)),full_delta=(a+l+e).count('+')-(x+y+z).count('+')))
write(results/'transfer.csv',rows)
sums=[]
for tag in ['play','four','coast','flux','reentry','narrow']:
 rr=[r for r in rows if r['probe']==tag]
 s=dict(probe=tag,n=len(rr),files=ids(rr),gain_files=ids([r for r in rr if r['gained']]),loss_files=ids([r for r in rr if r['lost']]),**{k:sum(r[k]for r in rr)for k in 'early_delta late_delta tail_delta gained lost new_off new_run full_delta'.split()})
 print(s,flush=True)
 sums.append(s)
write(results/'transfer-summary.csv',sums)
