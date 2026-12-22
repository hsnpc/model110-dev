"""Reproduce signed errors from two archived scratch runs."""
import os
import sys
from pathlib import Path
import numpy as np

DEV = Path(os.environ['DEV'])
sys.path.insert(0, str(DEV/'tests/release18/motion'))
from settle import c, rec

left,right,out = map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
panel = DEV/'validation/v018/motion'
inputs = rec.read(panel/'v018/inputs.csv')
for key,path,guide,name in [
    ('orch_bassoonvib_055_v2_cb6cf2','reverse','dry','bassoon'),
    ('orch_clarinetsus_089_v3_13355c','through','fixed','clarinet')]:
    row = next(r for r in inputs if r['id']==key)
    traces = [dict(np.load(root/(key+'.npz'))) for root in (left,right)]
    t,clock,shift,*_ = traces[0][path]
    guide = c.near_at(t,np.load(panel/'v017/controls.npz')[key+'_'+guide+'_standard'],clock)
    v18,v19 = [rec.as_cents(x[path+'_standard'],float(row['nominal']))-guide-shift for x in traces]
    rows = [dict(after_stop_ms=round(tm,3),v018_error_c=round(x,6),v0_1_0_error_c=round(y,6),
                 in_window=int(tm>=100))
            for tm,x,y in zip((t-.49)*1000,v18,v19) if -100<=tm<=600]
    rec.csv_write(out/(name+'.csv'),rows)
