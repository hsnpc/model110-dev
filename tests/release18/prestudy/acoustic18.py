"""Cross-check the single-partial endpoint labels against other lines of the source.
The nominal guide selects the search region, never a fitter initialization or engine input.
"""
from preflight import *
from trace_build import WORK
import json
from scipy.signal import find_peaks,resample_poly
from collections import Counter
def main():
    s=read(D/'tests/release14/field/turns.csv');obs=read(F/'field/components.csv')
    target=sorted({int(z['turn']) for z in read(OUT/'field-windows.csv')})
    meta=json.loads((D/'tests/release14/field/sources.json').read_text())['2608']
    x=np.fromfile(WORK/'pcm/2608.f32',dtype='<f4')
    assert replay.p.digest(WORK/'pcm/2608.f32')==meta['pcm_sha256']
    signal=resample_poly(x,1,4)
    data=[]
    for k in target:
        tmpl=s[k-1]
        g=float(tmpl['to_hz']);labeled=int(tmpl['component'])
        # Center the window inside the final 300 ms, at least 25 ms away from both edges.
        for span in (150,250):
            tick=round((float(tmpl['end_s'])-.15)*48000)
            shift=next(d for i,d in reversed(meta['clock_offsets']) if tick>=i+d)
            start=round((tick-shift)/4)-6*span
            y=signal[start:start+12*span].astype(float)
            nfft=65536
            sp=20*np.log10(np.maximum(1e-15,abs(np.fft.rfft((y-y.mean())*np.hanning(len(y)),nfft))*4/len(y)))
            pk=find_peaks(sp)[0]; pk=pk[(pk>0)&(pk<len(sp)-1)]
            mag=sp[pk]
            a,b,c=sp[pk-1],mag,sp[pk+1]
            freq=(pk+.5*(a-c)/(a+c-2*b))*12000/nfft
            strongest=max(mag)
            for h in range(1,9):
                if h*g>5200:continue
                mid=h*g
                width=min(.4*g,max(mid*(2**(70/1200)-1),16.))
                candidates=np.flatnonzero(abs(freq-mid)<width)
                candidates=sorted(candidates,key=lambda i:-mag[i])
                z=dict(turn=k,ms=span,guide_order=labeled,goal=g,order=h,frequency='',db='',margin='',relative_db='',normalized='',offset_c='',unambiguous=0)
                if len(candidates)>0:
                    i=candidates[0]
                    margin=mag[i]-mag[candidates[1]]if len(candidates)>1 else 99.
                    z.update(frequency=round(freq[i],4),db=round(mag[i],3),margin=round(margin,2)if margin!=99. else '',
                        relative_db=round(mag[i]-strongest,2),normalized=round(freq[i]/h,4),offset_c=round(1200*math.log2(freq[i]/mid),3),
                        unambiguous=int(mag[i]>=-64 and margin>=6 and mag[i]-strongest>=-28))
                data.append(z)
    write('field-partials',data)
    stats=[]
    for k in target:
        a=[r for r in data if r['turn']==k]
        reliable=[]
        for o in sorted({r['order']for r in a}):
            obs=[r for r in a if o==r['order']]
            if all(t['unambiguous'] for t in obs) and abs(obs[0]['offset_c']-obs[1]['offset_c'])<=3.:
                reliable.append(obs[-1])
        alt=[r for r in reliable if r['order']!=r['guide_order']]
        close=[z['order']for z in alt if abs(z['offset_c'])<=5]
        any_orders=' '.join(str(z['order'])for z in reliable)
        q=dict(turn=k,guide=a[0]['guide_order'],goal=a[0]['goal'],consistent_orders=any_orders,
               alternative_orders_near=' '.join(map(str,close)),others=len(close),**{'c'+str(i):next((r['offset_c'] for r in reliable if r['order']==i),'')for i in range(1,9)})
        stats.append(q)
    write('field-spectrum',stats)
    print('Different usable order within 5 cents',sum(r['others']>0 for r in stats),'of',len(stats))
if __name__=='__main__':main()
