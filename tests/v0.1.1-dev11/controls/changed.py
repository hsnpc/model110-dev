"""Recover truth at every changed callback of the historical synthetic panel."""
from pathlib import Path
import sys
from mix import read, save

left,right,output=map(Path,sys.argv[1:])
def gather(path):return read(path/'observed/controls/synthetic/frames.csv.gz')
a,b=map(gather,(left,right))
entries=[]
for index,(old,new) in enumerate(zip(a,b,strict=True),1):
    if old==new:continue
    assert all(old[k]==new[k] for k in old if k!='measured_c')
    ref=float(old['reference_c'])
    x,y=(float(r['measured_c']) for r in (old,new))
    entries.append(dict(data_row=index,id=old['id'],ms=old['ms'],reference_c=ref,dev9=x,dev11=y,
                    delta_abs=abs(y-ref)-abs(x-ref)))
save(output/'synthetic-edits.csv',entries)
print(len(entries),'changed readings,',sum(r['delta_abs']>0 for r in entries),'further from truth')
