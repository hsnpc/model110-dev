"""Low-register source guides from two long windows, independent of tracker output."""
import argparse,sys,math,gzip,itertools
from pathlib import Path
from collections import defaultdict
import numpy as np
import score as s
b=s.b
def lines(x,f):
    size=131072
    if np.mean(x*x)<1e-7:return {}
    a=abs(np.fft.rfft((x-x.mean())*np.hanning(len(x)),size))
    peaks=np.where((a[1:-1]>a[:-2])&(a[1:-1]>=a[2:])&(a[1:-1]>=.04*a.max()))[0]+1
    output={}
    for order in range(1,9):
        expected=f*order*size/48000
        near=peaks[abs(peaks-expected)<expected*.05]
        if not len(near):continue
        k=near[np.argmax(a[near])]
        l,m,r=np.log(np.maximum(a[k-1:k+2],1e-16))
        hz=(k+.5*(r-l)/max(2*m-l-r,1e-14))*48000/size/order
        if abs(s.cents(hz,f))<50:output[order]=(hz,20*math.log10(a[k]/a.max()))
    return output
def measure(path,c):
    avail=round(float(c['available_ms'])*48)
    x=np.fromfile(path,dtype='<f4')[24000:24000+avail].astype(float)
    f=440*2**((int(c['midi'])-69)/12)
    for ms in (300,500,700,900):
        n=ms*48
        if n+12000>len(x):continue
        a,d=(lines(x[n-h:n+h],f) for h in (8640,12000))
        q={j:math.sqrt(a[j][0]*d[j][0]) for j in sorted(a.keys()&d.keys()) if abs(s.cents(a[j][0],d[j][0]))<=5}
        # The lower orders take precedence when several pairs agree.
        pair=next(((i,j) for i,j in itertools.combinations(q,2) if i>1 and math.gcd(i,j)==1 and abs(s.cents(q[i],q[j]))<=12),None)
        direct=1 in q
        kind='root' if direct else 'upper_only' if pair else 'inconclusive'
        guide=q[1] if direct else math.sqrt(q[pair[0]]*q[pair[1]]) if pair else 0.
        yield dict(id=c['id'],note=c['note'],family=c['family'],review=c['review'],tick=ms,kind=kind,guide=s.zero(guide),
                   orders=' '.join(str(k) for k in q),pair=' '.join(map(str,pair or ())),
                   root_db=round(min(a[1][1],d[1][1]),3) if direct else '')
def main(a):
    out=a.out
    cache=a.work/'cache'/b.sha(a.build/'core.a')
    runs=s.load(out/('native.csv.gz' if (out/'native.csv.gz').exists() else 'runs.csv.gz'))
    ref=defaultdict(list)
    for c in b.catalog.values():
        if c['band']=='A0-B1':
            ref[c['id']]=list(measure(a.work/'pcm'/(c['id']+'-48000-direct'),c))
    assert len(ref)==175
    b.save(out/'bass-guides.csv',[r for rows in ref.values() for r in rows])
    cells=defaultdict(list)
    groups=defaultdict(list)
    errors=[]
    for r in runs:
        if r['panel']=='native':groups[r['rate'],r['route'],r['mode']].append(r)
    for (rate,route,mode),rows in groups.items():
        for i in range(0,len(rows),20):
            batch=rows[i:i+20]
            if not any(r['id'] in ref for r in batch):continue
            path=cache/f'native-{rate}-{route}-{mode}-{i}.gz'
            samples=gzip.decompress(path.read_bytes()).strip().split(b'\n\n')
            for r,block in zip(batch,samples,strict=True):
                if r['id'] not in ref:continue
                assert s.digest(block)==r['sha']
                c=b.catalog[r['id']]
                t,hz=s.clock(block,int(rate),0,float(c['available_ms']),0)
                for g in ref[r['id']]:
                    if not g['guide']:continue
                    j=int(np.argmin(abs(t-g['tick'])))
                    assert abs(t[j]-g['tick'])<12.1
                    err=s.cents(hz[j],g['guide']) if hz[j] else np.nan
                    errors.append(dict(id=r['id'],rate=rate,route=route,mode=mode,tick=g['tick'],kind=g['kind'],ms=s.zero(t[j]),hz=s.zero(hz[j]),error=s.zero(err)))
                    for k,v in [('all','all'),('family',c['family']),('mode',mode),('route',route),('time',g['tick']),('rate',rate)]:
                        cells[g['kind']+'_'+k,v].append(err)
    assert len(errors)==10*sum(bool(r['guide']) for rows in ref.values() for r in rows)
    s.savegz(out/'bass-errors.csv.gz',errors)
    b.save(out/'bass-summary.csv',s.summarize_precision(cells))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('out','work','build'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
