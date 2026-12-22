"""Inspect each new excursion over five cents against short-window source partials."""
from argparse import ArgumentParser
from collections import defaultdict
from functools import lru_cache
import gzip
import math
import numpy as np
from pathlib import Path

from compare import BASE, ident, read, suite, write


def offset(hz, guide):
    return 1200*math.log2(hz/guide)


def partials(pcm, center_ms, nominal):
    # The archived 100/160 ms reference can smooth across a rapid reversal.
    # Recheck the local spectral crest with two shorter independent spans.
    def lines(ms):
        half=ms*24
        center=round(48*center_ms)
        if center<half or center+half>len(pcm):
            return {}
        y=pcm[center-half:center+half]
        if np.mean(y*y)<1e-7:
            return {}
        n=65536
        mag=np.abs(np.fft.rfft((y-y.mean())*np.hanning(len(y)),n))
        best={}
        for order in range(1,6):
            f=nominal*order
            if f*1.05>=24000 or len(y)*f<48000*7:
                continue
            left=math.floor(0.95*f*n/48000)
            right=math.ceil(1.05*f*n/48000)
            i=left+np.argmax(mag[left:right+1])
            if i in (left,right) or mag[i] < 0.025*mag.max():
                continue
            a,m,b=np.log(np.maximum(mag[i-1:i+2],1e-15))
            peak=(i+.5*(b-a)/max(2*m-a-b,1e-15))*48000/n/order
            best[order]=peak
        return best
    a,b=lines(36),lines(60)
    result={}
    for k in a.keys() & b.keys():
        if abs(offset(a[k],b[k]))<=5:
            result[k]=math.sqrt(a[k]*b[k])
    return result


def review(a):
    by_stream=defaultdict(list)
    for r in read(a.out/'excursions.csv'):
        if float(r['peak_dev2'])>5>=float(r['peak_dev1']):
            by_stream[ident(r)].append(r)
    if not by_stream:
        return
    groups=defaultdict(list)
    for r in read(BASE/'bank/runs.csv.gz'):
        name='-'.join(r[k] for k in ('panel','rate','route','mode'))
        groups[name].append(r)
    old={(*ident(r),int(r['sample'])):float(r['dev1_hz']) for r in read(a.out/'changed.csv')}
    cache=a.work/'cache'/suite.sha(a.build/'core.a')

    @lru_cache(maxsize=8)
    def source(key):
        return np.fromfile(a.work/'pcm'/(key+'-48000-direct'),dtype='<f4')[24000:].astype(float)

    @lru_cache(maxsize=8192)
    def evidence(key,t):
        nominal=440*2**((int(suite.catalog[key]['midi'])-69)/12)
        return partials(source(key),t,nominal)

    report=[]
    for name,rs in groups.items():
        for i,r in enumerate(rs):
            key=ident(r)
            if key not in by_stream:
                continue
            raw=gzip.decompress((cache/f'{name}-{i-i%20}.gz').read_bytes()).strip().split(b'\n\n')[i%20]
            x=np.loadtxt(raw.splitlines(),delimiter=',',skiprows=1)
            for episode in by_stream[key]:
                first=int(np.flatnonzero(x[:,0]==int(episode['begin']))[0])
                stop=first+int(episode['hops'])
                for j in range(first-1,stop+1):
                    sample=int(x[j,0])
                    candidate=x[j,2]
                    original=old.get((*key,sample),candidate)
                    t=1000*((sample-int(r['pad']))/int(r['rate'])-.5)
                    step=(x[j,0]-x[j-1,0])*1000/int(r['rate']) if j else (x[1,0]-x[0,0])*1000/int(r['rate'])
                    row=dict(episode,position=j-first,sample=sample,ms=round(t,4),
                             hz1=round(original,6),hz2=round(candidate,6))
                    for tag,ms in (('callback',t),('window',t-1.5*step)):
                        fit=evidence(r['id'],ms)
                        freq=fit.get(1)
                        for k in range(1,6):
                            row[f'{tag}_{k}f']=round(fit[k],6) if k in fit else ''
                        row[f'{tag}_agree']=sum(abs(offset(v,freq))<=5 for v in fit.values()) if freq else ''
                        row[f'{tag}_e1']=round(offset(original,freq),5) if freq else ''
                        row[f'{tag}_e2']=round(offset(candidate,freq),5) if freq else ''
                    report.append(row)
    write(a.out/'peak-detail.csv',report)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for k in ('work','build','out'):
        p.add_argument('--'+k,type=Path,required=True)
    review(p.parse_args())
