from pathlib import Path
import os,sys
import pandas as pd,numpy as np
p=Path(os.environ['DEV'])
out=Path('out')
out.mkdir(exist_ok=True)
def hist(n):
 from paired16 import trials,rate
 items=[]
 for i in range(96):
  for meta,k,t,stop,move,ref,drift,ds,prior in trials(i,[n],'history','legacy'):
   q,_,_=rate(t,stop,move,ds[0][k],ref,drift,meta['amount'])
   items.append({**meta,**q,'unresolved':int(q['over1_run'] and not q['terminal3']),'stream':str(ds[0][k+'_hash']),'pcm':str(ds[0][k.rsplit('_',1)[0]+'_pcm']),'aux':str(ds[0][k+'_aux'])})
 v=pd.DataFrame(items)
 v.to_csv(out/f'history{n}.csv',index=False)
 print('history',n,len(v),v['arrived eligible_after departed unresolved over5_run terminal3 hold valid'.split()].sum().to_dict(),flush=True)
 r=pd.read_csv('report/transfer/holds'+n+'.csv')
 print('reverse',r.correct.count(),r.correct.quantile([.5,.9]).round(4).values,flush=True)
def series(tag):
 sys.path.insert(0,str(p/'tests/v0.1.1-dev13/transfer'))
 import panel13 as panel
 rows=[]
 for r in panel.read(Path('plans/series/plan.csv')):
  k=r['key']
  with np.load('transfer/series/base/'+k+'.npz') as x, np.load('transfer/series/'+tag+'/'+k+'.npz') as y:
   for mode in panel.PROFILES:
    for sign in (-1,1):
     res=panel.arms(r,y[f'{sign}_{mode}'],x['0_'+mode],y['0_'+mode],sign)
     rows.append(dict(key=k,id=r['id'],mode=mode,sign=sign,family=r['family'],**res))
 v=pd.DataFrame(rows);v.to_csv(out/f'series-{tag}.csv',index=False)
 print('series',tag,len(v),v.half.sum(),pd.to_numeric(v.half_ms).quantile([.5,.9]).round(4).values,flush=True)
def beats(tag):
 v=pd.read_csv(tag+'/unisons.csv')
 ref=pd.read_csv('base/unisons.csv')
 assert v.pcm.equals(ref.pcm)
 print(tag,'changed',sum(v.stream!=ref.stream),sum(v.labels!=ref.labels),sum(v.harmonics!=ref.harmonics),'fixed',v[v['shape']=='fixed'][['late_step1','dip_step1','full_lost','full_outside5']].sum().to_dict())
for arg in sys.argv[1:]:
 f,t=arg.split('/')
 globals()[f](t)
