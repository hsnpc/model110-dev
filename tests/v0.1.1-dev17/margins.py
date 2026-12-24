"""Oscillating residual under different ratios, without moving the measured root."""
from pathlib import Path
import os,sys,subprocess,hashlib
import numpy as np,pandas as pd
S=Path(os.environ['GAPCACHE']);v=sys.argv[1]
rows=[]
for sr in (44100,48000):
    for sign in (1,-1):
        for strength in (.23,.4,.48,.5,.52):
            t=np.arange(round(sr*2.05))/sr-.25
            hz=440.*2**(-5/12)
            ph=2*np.pi*hz*t
            x=(.165*np.clip(t/.025,0,1)*(np.sin(ph)+strength*np.sin(2*ph*np.exp2(-sign*19./1200.)+.4))).astype('<f4').tobytes()
            gaps=[1.15,1.72,2.35,3.12,4.05,5,5.98,6.88,7.58,7.94]+[7.99,8.01]*7+[7,6,5,4,3,2,1,.4]
            raw=subprocess.run([S/('gap'+v),str(sr),'440','standard','mic',*[str(sign*z)for z in gaps]],input=x,capture_output=True,check=True)
            assert len(raw.stderr)
            last=0.
            for line in raw.stderr.decode().splitlines():
                i,sample,lag,corr,carrier,display,guide=map(float,line.split(','))
                err=1200*np.log2(display/hz)
                rows.append(dict(rate=sr,sign=sign,strength=strength,i=int(i),sample=int(sample),pcm=hashlib.sha256(x).hexdigest(),lag=lag,correction=corr,carrier=carrier,display=display,guide=guide,err=err,step=err-last if i>0 else np.nan))
                last=err
d=pd.DataFrame(rows)
d.to_csv(S/('margin'+v+'.csv'),index=False)
print(d.groupby(['strength','rate']).step.agg([lambda y:abs(y).max(),lambda y:sum(abs(y)>5)]))
