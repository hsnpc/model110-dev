"""Check static pairs throughout sustain, including the time outside minima."""
from pathlib import Path
import argparse
import csv
import gzip
import json
from collections import defaultdict
from math import log2
import numpy as np
from baseline import D,F,digest,read,save

def group(folder):
    rows=defaultdict(list)
    with gzip.open(folder/'frames.csv.gz','rt')as f:
        for z in csv.DictReader(f):
            if float(z['ms'])>=650:
                rows[z['id']].append(float(z['measured_c'] or 'nan'))
    return rows

def checks(folder):
    old=D/'validation/v009/motion/beat-holdout009'
    assert digest(old/'frames.csv.gz')==json.loads((F/'motion/summary.json').read_text())['beat-holdout']['sha256']
    assert read(old/'plan.csv')==read(folder/'plan.csv')
    base,current=group(old),group(folder)
    assert base.keys()==current.keys() and len(base)==60
    result=[]
    for c in read(folder/'plan.csv'):
        k=c['id']
        hz=440*2**(({'A2':45,'E2':40,'A4':69}[c['key']]-69)/12)
        b=float(c['beat'])/2
        low,high=1200*log2((hz-b)/hz),1200*log2((hz+b)/hz)
        a,x=np.asarray(base[k]),np.asarray(current[k])
        assert a.shape==x.shape
        row=dict(id=k,mode=c['mode'],n=len(a),max_change_c=round(float(np.nanmax(abs(a-x))),5))
        for name,y in (('v017',a),('v018',x)):
            gap=np.maximum(0,np.maximum(low-y,y-high))
            values=dict(blank=sum(~np.isfinite(y)),over_half=sum(gap>.5),over1=sum(gap>1),
                        over5=sum(gap>5),worst_c=round(float(np.nanmax(gap)),5),
                        range90_c=round(float(np.diff(np.nanpercentile(y,[5,95]))[0]),5))
            row.update({key+'_'+name:v for key,v in values.items()})
        result.append(row)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    a=parser.parse_args()
    values=checks(a.directory)
    save(a.directory/'stability.csv',values)
    for field in ('blank','over_half','over1','over5','range90_c','worst_c'):
        old,new=[np.array([float(r[field+'_'+tag])for r in values])for tag in ('v017','v018')]
        print(field,old.sum(),new.sum(),(new-old).max(),(new-old).min())
