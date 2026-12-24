"""Only export aggregate statistics, never the private recording."""
from collections import Counter
import itertools,sys,csv
from pathlib import Path
import numpy as np
def longest(arr):
 return max((len(list(g)) for k,g in itertools.groupby(arr) if k),default=0)
def stats(tag,p):
 a=np.loadtxt(f'base/{p}.csv',delimiter=',')
 x=np.loadtxt(f'{tag}/{p}.csv',delimiter=',')
 assert np.array_equal(x[:,0],a[:,0])
 t=x[:,0];k=x[:,2];q=a[:,2]
 e=t>=35; bad=e&(k!=-1)&(k!=40)
 before=(t<35)&(q!=k)
 ctrl=((t>18.25)&(t<20))|((t>25.1)&(t<27))
 first=(t>=35)&(t<36)
 z=(t>=71.315)&(t<=71.505)&(k==40)
 # Count only adjacent E2 samples. Do not bridge an unvoiced gap.
 same=(k==40)&(q==40)&e
 d=(same[1:]&same[:-1])
 c=x[z,4]
 j=x[(t>=71.27)&(t<71.59)&(k==40),4]
 if before.any():print(tag,p,Counter(zip(q[before].astype(int).tolist(),k[before].astype(int).tolist())).most_common(5))
 series=np.abs(np.diff(x[:,4]))[d]
 old=np.abs(np.diff(a[:,4]))[d]
 def events(z):return sum(k and len(list(g))>=3 for k,g in itertools.groupby(z))
 return dict(arm=tag,pad=p,n=int(sum(e)),other=int(sum(bad)),E2=int(sum(e&(k==40))),none=int(sum(e&(k==-1))),B3=int(sum(e&(k==59))),Bb5=int(sum(e&(k==82))),Fs5=int(sum(e&(k==78))),ultra=int(sum(e&(k>=95))),longest_bad=longest(bad),runs3=events(bad),control_B3=int(sum((k==59)&ctrl)),pre_edits=int(sum(before)),pre_B3_loss=int(sum(before&(q==59))),first_other=int(sum(first&bad)),first_Bb5=int(sum(first&(k==82))),gaps68=int(sum((t>=67.85)&(t<68.31)&(k!=40))),n71=len(c),range71=np.ptp(c) if len(c)>1 else None,step71=max(abs(np.diff(c))) if len(c)>1 else None,broad71=np.ptp(j) if len(j)>1 else None,matched_steps=len(series),step95_before=np.quantile(old,.95),step95=np.quantile(series,.95),gt1_before=sum(old>1),gt1=sum(series>1),gt3_before=sum(old>3),gt3=sum(series>3))
if __name__=='__main__':
 rows=[stats(tag,p) for tag in sys.argv[1:] for p in [0,286,572,858] if (Path(tag)/f'{p}.csv').exists()]
 with open('out/guitar.csv','w') as f:
  w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
