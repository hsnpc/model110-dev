"""Compare repeated threshold crossings on a stationary two-partial input."""
import pandas as pd,numpy as np,os
from pathlib import Path
s=Path(os.environ['GAPCACHE'])
out=Path(os.environ['DEV'])/'validation/v0.1.1-dev17/controls'
out.mkdir(exist_ok=True,parents=True)
j=[]
for v,label in [('16','dev16'),('17','A8'),('Final','dev17')]:
    t=pd.read_csv(s/('margin'+v+'.csv')).assign(build=label)
    fields=['rate','sign','strength','i','sample','pcm','lag','carrier','guide']
    if j:pd.testing.assert_frame_equal(t[fields],j[0][fields],check_exact=True)
    j.append(t)
d=pd.concat(j)
d.to_csv(out/'crossings.csv.gz',index=False)
d['absstep']=abs(d.step)
q=d.groupby(['build','rate','sign','strength'],sort=False).agg(n=('step','count'),maximum=('absstep','max'),over5=('absstep',lambda x:(x>5).sum()),travel=('absstep','sum')).reset_index()
q.to_csv(out/'crossings-summary.csv',index=False)
print(q.groupby('build').agg(peak=('maximum','max'),over5=('over5','sum'),steps=('n','sum')))
