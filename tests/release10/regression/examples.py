"""Inspect a few post hoc direct examples. These windows do not change scoring."""
import argparse
import csv
import gzip
from pathlib import Path
import sys

import numpy as np
from scipy.signal import find_peaks

DEV=Path(__file__).resolve().parents[3]
BASE=DEV/'validation/v009/regression/range'
sys.path.insert(0,str(DEV/'tests/range'))
import run

EXAMPLES=('orch_trumpetsus_067_v3_e91663','iop_bassflute_ff_c4b4_066',
          'plk_han_065_023','ext_kalimba_082_4ecdb347',
          'orch_oboesusnv_065_v3_58d69a','orch_violinensspic_066_v1_ea4dca',
          'ext_renaissanceorgan_064_b9f3cd67','ext_tenorrecorder_064_276838e8')

def peaks(pcm,center,rate):
    # Centered 50 ms diagnostics only. No access to future frames in the native core.
    half=round(.025*rate)
    x=pcm[center-half:center+half]
    taper=np.hanning(len(x))
    n=65536
    a=20*np.log10(1e-12+np.abs(np.fft.rfft(taper*x,n))*2/sum(taper))
    i=find_peaks(a,distance=round(n*30/rate),prominence=2.0)[0]
    i=i[(i>n*30/rate)&(i<n*5000/rate)]
    i=i[np.argsort(-a[i])[:8]]
    h=(i+0.5*(a[i-1]-a[i+1])/(a[i-1]-2*a[i]+a[i+1]))*rate/n
    return {f'p{k}_{key}':round(float(v),3) for k,p in enumerate(zip(h,a[i]),1)
            for key,v in zip(('hz','dbfs'),p)}

def main(a):
    clips={c['id']:c for c in run.read(BASE/'catalog.csv')}
    plan={p['id']:p for p in run.read(BASE/'native.csv')}
    data=[]
    for version in (BASE,a.out/'range'):
        with gzip.open(version/'native/frames.csv.gz','rt') as f:
            data.append({(r['case'],r['mode'],r['ms']):r for r in csv.DictReader(f)
                         if r['case'].removeprefix('raw_') in EXAMPLES})
    assert len(data[0])==len(EXAMPLES)*42 and data[0].keys()==data[1].keys()
    result=[]
    for x in EXAMPLES:
        c,p=clips[x],plan[x]
        pcm,onset,_,_=run.render(c,p,a.audio)
        sr=int(p['rate'])
        for key,b in data[0].items():
            if key[0]!=p['case']:continue
            a2=data[1][key]
            sample=onset+round(float(b['ms'])*sr/1000)
            result.append(dict(id=x,source=c['source'],note=c['note'],mode=b['mode'],ms=b['ms'],
                            status009=b['status'],status010=a2['status'],hz009=b['hz'],hz010=a2['hz'],
                            target009=b['target_hz'],target010=a2['target_hz'],**peaks(pcm,sample,sr)))
    with (a.out/'illustrative-frames.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in result for k in r)))
        w.writeheader();w.writerows(result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    main(p.parse_args())
