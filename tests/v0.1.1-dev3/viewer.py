"""Export an offline callback explorer. No HTML is packaged in the Android assets."""
from collections import defaultdict
import csv,gzip,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parents[1]/'validation/v0.1.1-dev2/continuity'
sys.path.insert(0,str(ROOT.parent/'v0.1.1-dev2/continuity'))
from probe import signal
def read(f):
    with (gzip.open(f,'rt') if f.suffix=='.gz' else f.open()) as src:return list(csv.DictReader(src))
def series(y):
    return [round(float(v),5) if np.isfinite(v) else None for v in y]
def data(out):
    a=np.load(BASE/'baseline.npz')['native'];j=0
    def changes(folder):
        return {(r['seed'],r['mode'],int(r['frame'])):float(r['now'])-float(r['prev']) for r in read(folder/'changed.csv')if r['scene']=='waver'}
    v2=changes(BASE)
    v3={(r['seed'],r['mode'],int(r['frame'])):float(r['dev3'])-float(r['dev2']) for r in read(out/'continuity/changed.csv')}
    for z in read(BASE/'baseline.csv'):
        b=a[j:j+int(z['rows'])];j+=len(b)
        if z['scene']!='waver':continue
        i=int(z['seed']);m=z['mode']
        _,sr,f,ref,t,c=signal(i,'waver')
        x=b[:,0]/sr
        y=1200*np.log2(np.maximum(.01,b[:,5])/f)
        y2=y+[v2.get((str(i),m,q),0.)for q in range(len(x))]
        y3=y2+[v3.get((str(i),m,q),0.)for q in range(len(x))]
        keep=(x>=.5)&(x<1.80)
        yield ['Oscillator',f'{f:.1f} Hz  ·  {(1.9,2.2,2.7,3.1)[i%4]:g} Hz modulation',m,'Known instantaneous pitch',
               *[series(q[keep])for q in (1000*x,np.interp(x,t,c),y2,y3)]]
    h=out/'holdout'
    changed=defaultdict(list)
    for z in read(h/'changed-frames.csv'):
        changed[z['key'],z['mode'],z['path']].append(z)
    with np.load(h/'traces.npz') as src:
        for (k,m,s),group in changed.items():
            q=k+'_'+m+'_'
            t,y2,_,center,wave,where,spectral,_,lo,hi=src[q+s]
            y3=y2.copy()
            for z in group:
                i=int(z['idx'])
                assert np.isclose(y2[i],float(z['dev2']),atol=1e-5)
                y3[i]=float(z['dev3'])
            dry=src[q+'dry']
            ref=np.interp(where,dry[0],np.where(abs(dry[1])<=50,dry[1],np.nan),left=np.nan,right=np.nan)
            clip=group[0]['id'].replace('_',' ')
            watch=(t>=.185)&(t<.96)
            for heading,guide in [('Mapped dry pitch',ref),('Independent partial',spectral)]:
                ok=watch&np.isfinite(y2)&np.isfinite(y3)&(abs(guide)<=50)&(abs(y2-center-wave)<=50)&(abs(y3-center-wave)<=50)
                def crop(y):return series(np.where(ok,y,np.nan)[watch])
                if ok.any():
                    yield ['Recording',clip+' · '+s,m,heading,series(t[watch]*1e3),crop(guide+center+wave),crop(y2),crop(y3)]
    if (out/'motion/stop-view.csv').exists():
        for mode in ('prostrong','basic'):
            rows=[z for z in read(out/'motion/stop-view.csv') if z['mode']==mode]
            if rows: yield ['Stop','Iowa piano E3 · 20 c down',mode,'Mapped dry pitch',*[series([float(r[k])for r in rows])for k in ('ms','guide_c','dev2','dev3')]]
    if (out/'curves/confirm.csv').exists():
        with np.load(out/'curves/confirm.npz') as reader:
            entries=reader['native']
        at=0
        for r in read(out/'curves/confirm.csv'):
            n=int(r['frames'])
            x,guide,before,after=entries[at:at+n].T
            at+=n
            if r['mode']!='standard':continue
            keep=(x>=float(r['start'])-.225)&(x<float(r['stop'])+.5)
            label=f"{int(r['seed'])+1} · {float(r['hz']):.1f} Hz · {float(r['delta']):+g} c over {1000*(float(r['stop'])-float(r['start'])):.0f} ms"
            yield ['After vibrato',label,r['mode'],'Known pitch',
                   *[series(q[keep])for q in ((x-float(r['start']))*1000,guide,before,after)]]
        assert at==len(entries)
if __name__=='__main__':
    folder=Path(sys.argv[1]);rows=list(data(folder))
    page=(ROOT/'viewer.html').read_text().replace('/*PAYLOAD*/[]',json.dumps(rows,allow_nan=False,separators=(',',':')).replace('</','<\\/'))
    (folder/'index.html').write_text(page)
    print('Views:',len(rows))
