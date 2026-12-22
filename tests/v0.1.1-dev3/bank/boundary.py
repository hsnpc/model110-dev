"""Exploratory upper-partial estimates when a centered long guide would cross a clip edge."""
from functools import lru_cache
import math
from statistics import median

import numpy as np

from baseline import read, write
from compare import suite
from natural import cents
from rings import KEY


def spectrum(x, sample, span, nominal):
    half = span*24
    if sample-half<0 or sample+half>len(x):
        return {}
    part = x[sample-half:sample+half]
    if np.mean(part**2)<1e-7:
        return {}
    nfft = 65536
    mag = np.abs(np.fft.rfft((part-part.mean())*np.hanning(len(part)),nfft))
    out = {}
    for order in range(2,6):
        f = nominal*order
        if f*1.05>=24000 or len(part)*f < 48000*7:
            continue
        left = math.floor(.95*f*nfft/48000)
        right = math.ceil(1.05*f*nfft/48000)
        j = left+int(np.argmax(mag[left:right+1]))
        if j in (left,right) or mag[j]<.025*mag.max():
            continue
        a,b,c = np.log(np.maximum(mag[j-1:j+2],1e-15))
        out[order] = (j+.5*(c-a)/max(2*b-a-c,1e-15))*48000/nfft/order
    return out


def inspect(pcm, dest):
    if not (dest/'local.csv').exists():
        return

    @lru_cache(maxsize=32)
    def source(clip):
        return np.fromfile(pcm/(clip+'-48000-direct'),dtype='<f4')[24000:].astype(float)

    rows=[]
    for r in read(dest/'local.csv'):
        clip = r['id']
        c = suite.catalog[clip]
        t = (int(r['sample'])-int(r['pad']))/int(r['rate'])-.5
        if 80<=1000*t<=float(c['available_ms'])-80:
            continue
        nominal = 440*2**((int(c['midi'])-69)/12)
        x = source(clip)
        sample = round(48000*t)
        spectra = {span:spectrum(x,sample,span,nominal) for span in (12,16,18)}
        for a,b in ((12,16),(16,18)):
            p,q = spectra[a],spectra[b]
            before,after = float(r['dev2_hz']),float(r['dev3_hz'])
            lines = {k:math.sqrt(p[k]*q[k]) for k in p.keys() & q.keys() if abs(cents(p[k],q[k]))<=5}
            f = median(lines.values()) if lines else 0.
            agreed = [v for v in lines.values() if abs(cents(v,f))<=5]
            guide = median(agreed) if len(agreed)>=3 else None
            rows.append(dict({k:r[k] for k in (*KEY,'sample','ms')},short_ms=a,long_ms=b,
                      **{f'order_{k}_hz':lines.get(k,'') for k in range(2,6)},
                      agreed=len(agreed),favor_dev2=sum(abs(cents(before,v))<abs(cents(after,v)) for v in agreed),
                      favor_dev3=sum(abs(cents(after,v))<abs(cents(before,v)) for v in agreed),
                      guide_hz=guide or '',dev2_c=cents(before,guide) if guide else '',
                      dev3_c=cents(after,guide) if guide else ''))
    if rows:
        write(dest/'boundary.csv',rows)
