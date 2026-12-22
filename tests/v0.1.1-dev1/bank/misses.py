"""Isolate never-voiced and never-locked trials with two local root estimates."""
import argparse,csv,gzip
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks

def rows(path):
    with gzip.open(path,'rt') as fd:return list(csv.DictReader(fd))
def save(path,values):
    with path.open('w',newline='') as fd:
        w=csv.DictWriter(fd,list(values[0]),lineterminator='\n'); w.writeheader();w.writerows(values)
def estimate(x,f,onset,span):
    half=24*span
    center=48*onset
    if center<half or center+half>len(x):return None
    y=x[center-half:center+half]
    y=y-y.mean()
    rms=np.sqrt(np.mean(y*y))
    if rms<1e-4:return None
    nfft=32768
    m=abs(np.fft.rfft(y*np.hanning(len(y)),nfft))
    peaks=find_peaks(m)[0]
    fc=1200*np.log2(peaks*48000/nfft/f)
    near=peaks[abs(fc)<65]
    if not len(near):return None
    i=near[np.argmax(m[near])]
    if m[i]<m.max()*.2:return None
    left,mid,right=np.log(np.maximum(1e-15,m[i-1:i+2]))
    hz=(i+.5*(right-left)/(2*mid-left-right))*48000/nfft
    err=1200*np.log2(hz/f)
    if abs(err)>=50:return None
    return err,20*np.log10(rms)
def main(d,pcm,catalog):
    table=rows(d/('runs.csv.gz' if (d/'runs.csv.gz').exists() else 'native.csv.gz'))
    rs=[r for r in table if r['panel']=='native']
    assert len(rs)==32470
    usable=defaultdict(list)
    for r in rows(d/'spectral.csv.gz'):
        if int(r['eligible']):usable[r['id']].append(float(r['ms']))
    # A shorter second test for the highest registers, where the first 150 ms can matter.
    focus={}
    for r in rs:
        k=r['id']
        if k in focus or r['band'] not in ('C6-B6','C7-C8'):continue
        x=np.fromfile(pcm/(k+'-48000-direct'),dtype='<f4')[24000:].astype(float)
        f=440*2**((int(catalog[k]['midi'])-69)/12)
        for t in (48,72,96,120,144,168):
            a=estimate(x,f,t,40)
            b=estimate(x,f,t,64)
            good=bool(a and b and abs(a[0]-b[0])<=5)
            focus.setdefault(k,[]).append(dict(id=k,ms=t,level=round(a[1],4) if a else '',
              c40=round(a[0],5) if a else '',c64=round(b[0],5) if b else '',consistent=int(good)))
    save(d/'treble-lines.csv',[r for g in focus.values() for r in g])
    table=[]; counts=defaultdict(Counter); clips=defaultdict(set)
    for r in rs:
        k=r['id']
        x=r['early']+r['late']+r['end']
        short=''.join(str(z['consistent']) for z in focus.get(k,[]))
        attack='111' in short
        general=len(usable[k])>=2
        empty=not x.strip('-')
        miss='+++' not in x
        values=dict(attempts=1,locked=int(not miss),no_output=int(empty),never_locked=int(miss),
          evidence=int(general),empty_evidence=int(general and empty),failed_evidence=int(general and miss),
          attack_evidence=int(attack),empty_attack=int(attack and empty),failed_attack=int(attack and miss))
        for g,v in [('all','all'),('band',r['band']),('family',r['family']),('chain','-'.join((r['rate'],r['route'],r['mode']))),
                    ('band-chain',r['band']+'-'+r['route']+'-'+r['mode']),('review','flagged'if r['review']else 'clean')]:
            counts[g,v].update(values)
            if empty and general:clips[g,v,'empty'].add(k)
            if empty and attack:clips[g,v,'early'].add(k)
        if miss:
            table.append(dict(**{a:r[a]for a in ('id','rate','mode','route','family','instrument','note','band','review')},
              empty=int(empty),supported_ticks=len(usable[k]),short_trace=short,track=x))
    save(d/'misses.csv',table)
    output=[dict(axis=g,value=v,**c,empty_evidence_clips=len(clips[g,v,'empty']),empty_attack_clips=len(clips[g,v,'early']))for (g,v),c in counts.items()]
    save(d/'miss-summary.csv',output)
    for r in output:
        if r['axis'] in ('all','band'):print(r)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path);p.add_argument('pcm',type=Path)
    a=p.parse_args()
    with (Path(__file__).resolve().parents[3]/'validation/v016/range/range/catalog.csv').open() as h:
        catalog={v['id']:v for v in csv.DictReader(h)}
    main(a.out,a.pcm,catalog)
