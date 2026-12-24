import sys,os
from pathlib import Path
import pandas as pd,numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
def triple(z):return bool(np.any(z[2:]&z[1:-1]&z[:-2]))
def stats(r,x):
 ts=(x[:,0]-r.onset_clip_sample)/r.sr
 w=(ts>=0)&(ts*1000<r.available_ms)
 t=ts[w]
 y=x[w]
 ok=y[:,1]==1
 freq=440*2**((r.midi-69)/12)
 cents=1200*np.log2(np.maximum(y[:,2],1e-8)/freq)
 good=ok&(abs(cents)<50);bad=ok&~good
 hi=ok&(cents>900);lo=ok&(cents< -900)
 z=np.where(sw(good,3).all(axis=1))[0]
 post=bad[z[0]+3:] if len(z) else bad[:0]
 ident=good&(abs(y[:,3]-freq)<.01)&(t>=.25)
 v=sw(ident,8).all(axis=1)
 spread=np.ptp(sw(cents,8),axis=1)
 speed=np.diff(cents)
 rev=np.where((speed[:-1]*speed[1:]<0)&sw(ident,3).all(axis=1),np.minimum(abs(speed[:-1]),abs(speed[1:])),0)
 return dict(id=r.id,family=r.family,instrument=r.instrument,note=r.note,flag=int(not pd.isna(r.review)),n=len(t),correct=int(sum(good)),wrong=int(sum(bad)),miss=int(sum(~ok)),lock=int(len(z)>0),t3=t[z[0]+2]*1000 if len(z) else np.nan,empty=int(not ok.any()),wrong3=int(triple(bad)),high=int(triple(hi)),low=int(triple(lo)),after=int(triple(post)),v8=sum(v),span5=sum(v&(spread>5)),span9=sum(v&(spread>9)),large=int(any(v&(spread>9))),revs1=sum(rev>1),revs3=sum(rev>3),revs5=sum(rev>5),peak=spread[v].max(initial=0))
def main(tag):
 ls=[];times=0
 for r in pd.read_csv(Path(os.environ['AUDIO'])/'catalog.csv').itertuples():
  f=Path(tag)/'real'/(r.id+'.npy')
  if not f.exists():continue
  x=np.load(f);base=np.load(Path('base')/'real'/f.name)
  d=stats(r,x)
  d['edits']=sum(x[:,2]!=base[:,2])
  d['labels']=sum(np.any(x[:,[1,3]]!=base[:,[1,3]],axis=1))
  d['rings']=sum(np.any(x[:,6:]!=base[:,6:],axis=1))
  ls.append(d)
 v=pd.DataFrame(ls)
 v.to_csv('out/real-'+tag+'.csv',index=False)
 print(tag,len(v),v.drop(columns=['t3','peak']).sum(numeric_only=True).to_dict(),v.t3.quantile([.5,.9]).round(3).values,flush=True)
 if tag=='base':return
 a=pd.read_csv('out/real-base.csv').set_index('id').loc[v.id].reset_index()
 for k in ['lock','wrong3','high','low','after','large']:
  print(k,'lost/add',sum(v[k]<a[k]),sum(v[k]>a[k]),end=' ')
 print('\nedits',sum(v.edits>0))
 print(v[v.labels>0].groupby('instrument').size().to_dict())
 print('slower',sum(v.t3>a.t3+.01),'faster',sum(v.t3<a.t3-.01))
if __name__=='__main__':
 for tag in sys.argv[1:]:main(tag)
