"""Paired results and bootstrap over distinct original files."""
from pathlib import Path
import os,sys,csv,json
import pandas as pd,numpy as np
O=Path('out')
bank=Path(os.environ['AUDIO'])
src=pd.read_csv(bank/'sources.csv').set_index('id').sha256
cat=pd.read_csv(bank/'catalog.csv').set_index('id')
def get(name):return pd.read_csv(O/name)
def real(tag):
 a,b=[get('real-'+arm+'.csv').set_index('id') for arm in ['base',tag]]
 assert a.index.equals(b.index) and len(a)==3247 and a.instrument.nunique()==71 and a.family.nunique()==8
 measures='n correct wrong miss lock empty wrong3 high low after v8 span5 span9 large revs1 revs3 revs5'.split()
 gr=[]
 def add(level,key,ix):
  x,y=a.loc[ix],b.loc[ix]
  row=dict(group=level,key=key,family=x.family.iloc[0] if x.family.nunique()==1 else '',clips=len(ix),files=src.loc[ix].nunique())
  for prefix,z in [('base',x),('final',y)]:
   for m in measures:row[prefix+'_'+m]=int(z[m].sum())
   row[prefix+'_p50']=z.t3.median()
   row[prefix+'_p90']=z.t3.quantile(.9)
  for m in ['lock','wrong3','high','low','after','large']:
   row[m+'_lost']=sum(y[m]<x[m]);row[m+'_new']=sum(y[m]>x[m])
  row.update(edits=int(y.edits.sum()),labels=int(y.labels.sum()),rings=int(y.rings.sum()),slower=sum(y.t3>x.t3+.001),faster=sum(y.t3<x.t3-.001))
  gr.append(row)
 add('total','all',a.index);add('total','no_review',a.index[a.flag==0])
 add('total','from_C6',a.index[cat.loc[a.index].midi>=84])
 add('total','from_C7',a.index[cat.loc[a.index].midi>=96])
 for key in ['family','instrument']:
  for name,ix in a.groupby(key).groups.items():add(key,name,ix)
 pd.DataFrame(gr).to_csv(O/f'groups-{tag}.csv',index=False)
 cols=measures+['t3']
 d=b[cols]-a[cols]
 d['edits']=b.edits;d['labels']=b.labels;d['rings']=b.rings
 d.insert(0,'instrument',a.instrument)
 d[(d.edits>0)|(d.labels>0)|(d.rings>0)].to_csv(O/f'changes-{tag}.csv')
 def bootstrap(field,metric):
  if metric=='clip':num,den=(b[field]-a[field]),pd.Series(1,index=a.index)
  else:num,den=b[field]-a[field],a[metric]
  tab=pd.DataFrame(dict(inc=num,den=den)).groupby(src).sum()
  assert tab.den.sum()==den.sum()
  s=tab.to_numpy()
  rng=np.random.default_rng(11018)
  # Difference in event counts per 1000 baseline units.
  vals=[]
  for _ in range(50):
   sample=s[rng.integers(len(s),size=(100,len(s)))].sum(axis=1)
   vals.extend(1000*sample[:,0]/sample[:,1])
  return dict(field=field,per1000=metric,sources=len(s),delta=1000*num.sum()/den.sum(),lo=np.quantile(vals,.025),hi=np.quantile(vals,.975))
 ci=[bootstrap(field,den) for den,fs in [('clip','lock wrong3 high low after large'),('n','correct wrong miss'),('v8','span5 span9')] for field in fs.split()]
 pd.DataFrame(ci).to_csv(O/f'bootstrap-{tag}.csv',index=False)
 print('real',tag, {k:v for k,v in gr[0].items() if k.startswith('final_')})
def history(ver):
 a,b=[get('history'+k+'.csv') for k in ['17',ver]]
 assert len(a)==2880 and a.pcm.equals(b.pcm)
 rows=[]
 for key,g in [('all',a),*a.groupby('family'),*a.groupby('mode'),*a.groupby('path'),('up',a[a.amount>0]),('down',a[a.amount<0]),('fine',a[abs(a.amount)<=1])]:
  h=b.loc[g.index]
  r=dict(group=key,n=len(g),edits=sum(g.stream!=h.stream),aux=sum(g.aux!=h.aux))
  for m in 'arrived eligible_after departed unresolved over5_run terminal3 hold valid absolute_c'.split():
   r[m+'_17']=g[m].sum();r[m+'_18']=h[m].sum()
  rows.append(r)
 pd.DataFrame(rows).to_csv(O/f'motion-{ver}.csv',index=False)
 print(rows[0])
def main():
 for s in sys.argv[1:]:
  if s.isdigit():history(s)
  else:real(s)
if __name__=='__main__':main()
