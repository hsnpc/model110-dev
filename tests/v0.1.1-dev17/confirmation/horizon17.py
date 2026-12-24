"""Repeat both lengths of dev16's original-speed and retimed control protocol."""
from confirm_inputs import *
import pandas as pd
# Keep the historical protocol untouched, replacing the driver for its second arm.
if __name__=='__main__':
    tmp=CACHE/'later'
    env=dict(os.environ,APP16=os.environ['APP17'],CORE16=os.environ['CORE17'])
    subprocess.run([sys.executable,T16/'confirmation/horizons.py',tmp],env=env,check=True)
    old=pd.read_csv(V16/'confirmation/horizons.csv')
    new=pd.read_csv(tmp/'horizons.csv')
    assert len(old)==len(new)==1920
    pd.testing.assert_frame_equal(old[old.version==15],new[new.version==15])
    keys='id family mode path cohort shift off rate pcm guide end_ms last_ms'.split()
    both=old[old.version==16].merge(new[new.version==16],on=keys,suffixes=('16','17'),validate='1:1')
    assert len(both)==960
    both['version17']=17
    assert both.other16.sum()==both.other17.sum()==0
    # changed and other fields are relative to dev15 in each arm.
    both.to_csv(OUT/'horizons.csv.gz',index=False)
    g=both.groupby(['cohort','end_ms'])
    fields='arrived eligible departed unresolved supported returned beyond1 over1_no_return'.split()
    summary=g[[k+v for v in ['16','17'] for k in fields]].sum()
    summary.to_csv(OUT/'horizon-summary.csv')
    print(summary.to_string())
