from pathlib import Path
import pandas as pd,numpy as np,json
O=Path('out')
H=Path('report/transfer')
def pair(a,b,cols):
 return {c:int((~(a[c].eq(b[c]) | (a[c].isna() & b[c].isna()))).sum()) for c in cols}
def latency(a,b,c):
 x,y=a[c],b[c]
 return dict(n=len(x),before=int(x.count()),after=int(y.count()),lost=int((x.notna()&y.isna()).sum()),added=int((y.notna()&x.isna()).sum()),different=int(((x-y).abs()>1e-6).sum()),before_ms=x.quantile([.5,.9]).tolist(),after_ms=y.quantile([.5,.9]).tolist())
def totals(g,cols):return {k:int(g[k].sum()) for k in cols}
def compare():
 r={}
 a,b=[pd.read_csv(O/('history'+t+'.csv')) for t in ['17','22']]
 assert a.pcm.equals(b.pcm) and len(a)==2880
 r['history']=pair(a,b,'stream aux arrived eligible_after departed unresolved hold terminal3 valid arrival_ms'.split())
 r['arrival']=latency(a,b,'arrival_ms')
 r['settle']=[totals(v,'arrived eligible_after departed unresolved over5_run hold terminal3 valid'.split()) for v in (a,b)]
 a,b=[pd.read_csv(H/('hold-streams'+t+'.csv')) for t in ['17','22']]
 assert a.pcm.equals(b.pcm) and len(a)==576
 r['hold_streams']=pair(a,b,['output','detection_changed','rings_changed'])
 a,b=[pd.read_csv(H/('holds'+t+'.csv')) for t in ['17','22']]
 r['reverse']=latency(a,b,'correct')
 a,b=[pd.read_csv(f'transfer/series/{t}/streams.csv') for t in ['base','product']]
 assert a.pcm.equals(b.pcm) and len(a)==1728
 r['series_streams']=pair(a,b,['stream','detection','rings'])
 a,b=[pd.read_csv(O/f'series-{t}.csv') for t in ['base','product']]
 assert len(a)==len(b)==1152
 r['series']=latency(a,b,'half_ms')
 a,b=[pd.read_csv(t+'/unisons.csv') for t in ['base','product']]
 assert len(a)==864 and a.pcm.equals(b.pcm)
 r['beats']=pair(a,b,'stream labels harmonics'.split())
 be=[]
 for shape in ['fixed','one','all']:
  for t,v in zip([17,18],[a,b]):
   g=v[v['shape']==shape]
   be.append(dict(arm=t,shape=shape,n=len(g),**totals(g,[c for c in g if c.endswith(('step1','step5','outside1','outside5','lost'))])))
 pd.DataFrame(be).to_csv(O/'unisons.csv',index=False)
 r['fixed']=[{k:g[k] for k in ('late_step1','dip_step1','full_step1','full_outside5','full_lost')} for g in be[:2]]
 cal=pd.read_csv('calproduct/score/calibration.csv.gz')
 old=pd.read_csv(Path(__import__('os').environ['DEV'])/'validation/v0.1.1-dev17/confirmation/calibration.csv.gz')
 assert len(cal)==480 and cal.pcm.equals(old.pcm) and cal.stream16.equals(old.stream17)
 r['calibration']={'changes':int((cal.stream16!=cal.stream17).sum()),'checks':totals(cal,'support90016 support90017 support120016 support120017 in90016 in90017 in120016 in120017'.split())}
 ar=pd.read_csv(O/'bank-product.csv')
 assert len(ar)==901
 r['bank']={'sources':ar.source.value_counts().to_dict(),'n_instruments':ar.instrument.nunique(),'n_original':ar.id.nunique(),'changes':totals(ar,'mono ring'.split()),'t3':latency(ar.rename(columns={'b_t3':'t3'}),ar.rename(columns={'r_t3':'t3'}),'t3')}
 for p in ['b_','r_']:
  r['bank'][p]=totals(ar,[p+k for k in 'lock bad octave empty after correct miss windows r1 r3 r5'.split()])
 if (O/'handoff.csv').exists():
  k=pd.read_csv(O/'handoff.csv')
  assert len(k)==120
  for kind,g in [('B3',k[k.family=='B3']),('other',k[k.family!='B3'])]:
   r[kind]=latency(g.rename(columns={'base_ms':'t3'}),g.rename(columns={'product_ms':'t3'}),'t3')
 return r
if __name__=='__main__':
 s=compare()
 (O/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
 print(s)
