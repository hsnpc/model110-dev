"""Compare on a shared acquisition denominator and create a queue for physical verification."""
from report import *
from collections import Counter
def accepted(r):
 return int(r['full']) and not r['review'] and int(r['late_hops'])>=3 and int(r['before3']) and int(r['acquired_500']) and r['event'].startswith('blank')
def supported(r):
 return r['evidence']=='falling' and int(r['supported'])
def trial(r):return r['id'],str(r['rate']),r['route'],r['mode']
def all_data():
 allrows=[r for k in matrix if (results/(name(*k)+'.csv')).exists() for r in read(results/(name(*k)+'.csv'))]
 return {trial(r):r for r in allrows}
if __name__=='__main__':
 data=all_data()
 full={k:r for k,r in data.items()if not r['review']and float(r['available_ms'])>=1000}
 common={k for k,r in full.items()if '+++'in r['early15'] and '+++'in r['early16']}
 ev=read(results/'events.csv')
 c=[r for r in ev if accepted(r)]
 q=[]
 for r in c:
  if not supported(r): continue
  k=trial(r)
  t=data[k]
  q.append(dict(**r,common=int(k in common),lost=sum(a=='+'and b!='+' for a,b in zip(t['late15'],t['late16'])),gained=sum(a!='+'and b=='+' for a,b in zip(t['late15'],t['late16'])),late15=t['late15'],late16=t['late16']))
 write(results/'queue.csv',q)
 agg=[]
 for family in ['all']+sorted({r['family']for r in full.values()}):
  group={k:r for k,r in full.items()if family=='all'or r['family']==family}
  def ng(s):return len({k[0] for k in s})
  row=dict(family=family,files=ng(group),common_trials=len(common&group.keys()),common_sources=ng(common&group.keys()))
  for ver in ('15','16'):
   rows=[r for r in q if r['version']==ver and trial(r)in group]
   matched=[r for r in rows if trial(r)in common]
   row['acquired'+ver]=ng({k for k,r in group.items()if '+++'in r['early'+ver]})
   row['blank'+ver]=ids([r for r in c if r['version']==ver and trial(r)in group])
   row['supported'+ver]=ids(rows)
   row['matched'+ver]=ids(matched)
   row['matched_trials'+ver]=len({trial(r)for r in matched})
   row['matched_hops'+ver]=sum(int(r['late_hops'])for r in matched)
   for event in ('return','end','mixed'):
    row[event+ver]=ids([r for r in rows if r['event']=='blank_'+event])
   row['seen_twice'+ver]=sum(n>=2 for n in Counter(k[0] for k in {trial(r)for r in rows}).values())
   row['starts_500_'+ver]=ids([r for r in rows if float(r['start_ms'])>=500])
  agg.append(row)
 write(results/'families.csv',agg)
 # Assess output changes during the exact duration lost, not the entire following tail.
 lost=[]
 for k,r in data.items():
  a=r['early15']+r['late15']+r['end15']
  b=r['early16']+r['late16']+r['end16']
  mask=''.join('L'if u=='+'and v!='+' else '.'for u,v in zip(a,b))
  for m in re.finditer('L+',mask):
   i,j=m.span()
   il=max(i,len(r['early15']))
   if il>=j:continue
   step=1000/int(r['rate'])
   at=lambda s:min((int(r['first_sample'])+s*int(r['step_samples']))*step,float(r['available_ms']))
   st=at(il);end=at(j)
   z=dict(id=k[0],note=r['note'],instrument=r['instrument'],rate=k[1],route=k[2],mode=k[3],full=int(k in full),common=int(k in common),from_ms=round(at(i),3),from_500_ms=round(st,3),to_ms=round(end,3),loss_total=j-i,loss_late=max(0,min(j,len(r['early15'])+len(r['late15']))-il),loss_end=max(0,j-max(i,len(r['early15'])+len(r['late15']))))
   z.update(assess(k[0],round(st,4),round(end,4)))
   lost.append(z)
 write(results/'losses.csv',lost)
