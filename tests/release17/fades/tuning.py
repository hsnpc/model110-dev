"""Cross-check six reference settings on unchanged audio and inspect dual spectral lines."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
import statistics
import numpy as np

from render import read,save,sha


def spectral_lines(r,build):
    path=build/'pcm'/(r['job']+'.f32')
    assert sha(path)==r['pcm_sha256']
    x=np.fromfile(path,'=f4').astype(float)[int(r['lead']):]
    hz=float(r['hz'])
    n=1<<20
    freq=np.fft.rfftfreq(n,1/int(r['rate']))
    mag=abs(np.fft.rfft(x*np.hanning(len(x)),n))
    mag/=max(mag.max(),1.e-12)
    peaks=(mag>np.roll(mag,1))&(mag>np.roll(mag,-1))&(mag>.01)
    lines=[]
    for k in range(1,6):
        band=peaks&(freq>hz*k*.95)&(freq<hz*k*1.05)
        indices=np.flatnonzero(band)
        top=indices[np.argsort(-mag[indices])[:2]]
        for j in sorted(top):
            lines.append(dict(id=r['id'],job=r['job'],order=k,hz=round(freq[j],6),
                              fundamental_hz=round(freq[j]/k,6),rel_db=round(20*np.log10(mag[j]),4),
                              cents=round(1200*np.log2(freq[j]/(k*hz)),4)))
    return lines


def examine(build,out,name):
    rows={r['job']:r for r in read(out/'inputs.csv')}
    raw=json.loads(gzip.decompress((build/(name+'-raw.json.gz')).read_bytes()))
    reference=read(out/'v016-reference.csv')
    # Exploratory source review selected from v016 alone. Do not use this file for training.
    suspect=max(reference,key=lambda r:int(r['over_five']))['id']
    case=next(r for r in rows.values() if r['scene']=='reference' and r['id']==suspect)
    peaks=spectral_lines(case,build)
    assert len(peaks)==10
    save(out/'reference-peaks.csv',peaks)
    low,high=[p['fundamental_hz']for p in peaks if p['order']==1]
    results=[]
    for z in raw:
        r=rows[z['job']]
        if r['scene']!='reference' or r['id']!=suspect:continue
        values=[]
        for f in csv.DictReader(io.StringIO(z['block'])):
            if int(f['sample'])<int(r['lead']) or int(f['tracked'])!=1:continue
            hz=float(f['hz'])
            values.append((hz,1200*math.log2(hz/low),1200*math.log2(hz/high)))
        assert values
        dist=[max(0,-a,b)for _,a,b in values]
        results.append(dict(id=r['id'],mode=z['mode'],ref=r['ref'],voiced=len(values),
                            outside1=sum(x>1 for x in dist),outside5=sum(x>5 for x in dist),
                            max_outside=round(max(dist),5),median_hz=round(statistics.median(h for h,_,_ in values),5)))
    assert len(results)==18
    save(out/(name+'-two-lines.csv'),results)
    print(suspect,len(results),low,high,sum(x['voiced']for x in results),
          sum(x['outside1']for x in results),sum(x['outside5']for x in results))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--name',choices=['v016','v017'],required=True)
    args=p.parse_args()
    examine(args.build,args.out,args.name)
