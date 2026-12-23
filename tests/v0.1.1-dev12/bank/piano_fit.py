"""Diagnostic only. Fit stiff-string partials to changed piano readings without using tuner output."""
from functools import lru_cache
from statistics import mean
import math
import numpy as np

from reference import read, write
from compare import suite
import bass


def cents(a,b):
    return 1200*math.log2(a/b)


def fit(points):
    # Fit (partial_hz / order)^2 = first_hz^2 + slope * (order^2 - 1).
    pairs = [(k*k-1, value*value) for k, value in points.items()]
    x, y = [mean(u) for u in zip(*pairs)]
    slope = sum((a-x)*(b-y) for a,b in pairs) / sum((a-x)**2 for a,b in pairs)
    first = y - slope*x
    assert first > 0
    rms = math.sqrt(mean(cents(math.sqrt(first + slope*a), math.sqrt(b))**2 for a,b in pairs))
    return math.sqrt(first), slope / (first - slope), rms


def compare(root, dest):
    @lru_cache(maxsize=8)
    def source(clip):
        n = round(float(suite.catalog[clip]['available_ms'])*48)
        return np.fromfile(root/'lab/pcm'/(clip+'-48000-direct'),dtype='<f4')[24000:24000+n].astype(float)

    @lru_cache(maxsize=4096)
    def estimate(clip, center):
        samples = source(clip)
        nominal = 440*2**((int(suite.catalog[clip]['midi'])-69)/12)
        blank = dict(orders='', first='', stiffness='', rms='', sensitivity='', method='outside')
        if center < 3840 or center+3840 > len(samples):
            return blank
        short,long = [bass.lines(samples[center-n:center+n], nominal) for n in (2400,3840)]
        points = {k:math.sqrt(short[k][0] * long[k][0]) for k in sorted(short.keys() & long.keys())
                  if nominal*k >= 70 and abs(cents(short[k][0], long[k][0])) <= 5}
        orders = ' '.join(map(str,points))
        if len(points) < 4 or min(points) > 3:
            return blank | dict(method='sparse',orders=orders)
        hz,b,rms = fit(points)
        sensitivity = max(abs(cents(fit({k:v for k,v in points.items() if k != drop})[0],hz))
                          for drop in points)
        method = 'supported' if 0 <= b <= .01 and rms <= 1.5 and sensitivity <= 1.5 else 'uncertain'
        return dict(orders=orders,first=hz,stiffness=b,rms=rms,sensitivity=sensitivity,method=method)

    rows = []
    for row in read(dest/'changed.csv'):
        if row['family'] != 'Piano':
            continue
        rate = int(row['rate'])
        hop = 1050 if rate == 44100 else 1144
        for delay in (0,1.5):
            t = (int(row['sample'])-int(row['pad'])-delay*hop)/rate - .5
            guide = estimate(row['id'],round(48000*t))
            z = row | dict(delay_hops=delay, center_ms=round(t*1000,4)) | guide
            for tag in ('dev9','dev12'):
                z[tag+'_error'] = (cents(float(row[tag+'_hz']),guide['first'])
                                   if guide['method']=='supported' else '')
            rows.append(z)
    if rows:
        write(dest/'piano-fit.csv',rows)
