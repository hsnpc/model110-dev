"""Acoustic spot checks for 1000032588.mp4. Requires NumPy and SciPy."""
from pathlib import Path
import sys, csv
import numpy as np
from scipy.signal import find_peaks, resample_poly

# Coarse guides from spectral inspection. First time in PCM seconds, 200 ms steps.
# The guides bound peak searches and are never returned as measurements.
SECTIONS = [
    ('low_up_1', 32.2, [73,75,77,78,78,78,81,82,83,84,85.5,86,86,87,87]),
    ('low_up_2', 46.2, [75,76,79,81,83,84,84,84]),
    ('low_up_3', 53.4, [77,77,77,77,77,80,81,83,84,85,85,86,86.5,87,87,87]),
    ('low_down', 90.4, [102,102,96,91,88,85,82,79,78,78,78,78]),
    ('low_up_4', 95.0, [90,92,95,96,97,98,98.5,98.5,98.5]),
    ('middle_down',151.6,[133,132,131,130,129,129,128,127,126,124.5,123.5,122.5,122,122]),
    ('sustain',170.6,[142]*16),
    ('upper_up',204.4,[313,313,314,314,335,349,361,369,375,375,375]),
    ('upper_down_1',215.4,[386,384,364,356,348,347,344,344]),
    ('upper_down_2',230.2,[376,371,358,355,348,347,346,343,329,329]),
]

def peaks(y):
    n=6000
    z=20*np.log10(abs(np.fft.rfft(y*np.hanning(len(y)),n))*4/len(y)+1e-12)
    s=find_peaks(z,distance=6,height=-68)[0]
    a,b,c=z[s-1],z[s],z[s+1]
    d=(a-c)*.5/(a+c-2*b)
    return (s+d)*12000/n,b-.25*(a-c)*d

def measure(x):
    with open('ramps.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['section','pcm_s','video_s','coarse_hz','evidence_count']+
                   [k for h in [1,2,3,4,5,8] for k in (f'p{h}_hz',f'p{h}_dbfs')])
        for label,start,hints in SECTIONS:
            for j,hint in enumerate(hints):
                t=start+j*.2
                i=round(t*12000)
                f,db=peaks(x[i-1080:i+1080])
                lines=[]
                refs=[]
                for h in [1,2,3,4,5,8]:
                    r=f/h
                    ok=(np.abs(r-hint)<max(2.8/h,.016*hint)+(.01*hint if h>=5 else 0)) & (abs(f-273)>1.2)
                    if not ok.any():
                        lines+=['','']
                        continue
                    u=np.argmax(np.where(ok,db,-np.inf))
                    lines += [f'{f[u]:.2f}',f'{db[u]:.1f}']
                    if h<=3:refs.append(r[u])
                mid=np.median(refs) if len(refs)>=2 else None
                w.writerow([label,f'{t:.2f}',f'{t+.0605:.4f}',f'{mid:.2f}' if mid else '',len(refs)]+lines)

def sustain(x):
    a,b=170.5,174.
    y=x[round(12000*a):round(12000*b)]
    z=20*np.log10(abs(np.fft.rfft(y*np.hanning(len(y)),120000))*4/len(y)+1e-10)
    p=find_peaks(z)[0]
    for g in [142,573,863,1155]:
        j=p[np.abs(p/10-g)<6]
        print(g,', '.join(f'{k/10:.1f} Hz ({z[k]:.1f} dBFS)' for k in j[np.argsort(-z[j])[:2]]))
    n=2160
    f=[142,573,863,1155]
    y=x[round(12000*a)-n//2:round(12000*b)+n//2]
    frames=np.lib.stride_tricks.sliding_window_view(y,n)[::240]
    filt=np.hanning(n)[:,None]*np.exp(-2j*np.pi*np.outer(np.arange(n)/12000,f))
    v=20*np.log10(abs(frames@filt)*4/n+1e-9)
    t=np.arange(len(v))*.02+a
    p,o=find_peaks(-v[:,1],distance=10,prominence=4)
    with open('sustain.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['pcm_s','video_s']+[f'band_{h}_dbfs' for h in f]+['trough_prominence_573_db'])
        d=dict(zip(p,o['prominences']))
        for j,bands in enumerate(v):
            w.writerow([f'{t[j]:.2f}',f'{t[j]+.0605:.4f}']+[f'{q:.2f}' for q in bands]+[f'{d[j]:.1f}' if j in d else ''])

def fine(x):
    # Follow the same partial over small steps. Compare ratios rather than dividing by
    # harmonic number, to avoid interpreting string stiffness as a change in pitch.
    anchors=np.array([710,853,1142,1583])
    hz=[]
    seconds=np.arange(18500,18941,2)/100
    for t in seconds:
        i=round(t*12000)
        f,db=peaks(x[i-1080:i+1080])
        positions=[]
        for h in anchors:
            ok=(f>h*.992)&(f<h*1.042)
            u=np.argmax(np.where(ok,db,-np.inf))
            positions.append(f[u] if ok.any() else np.nan)
        hz.append(positions)
    hz=np.array(hz)
    plateaus=[(185,185.5),(186.0,186.8),(187.3,188.0),(188.45,189.2)]
    base=np.nanmedian(hz[seconds<=185.5],axis=0)
    relative=1200*np.log2(hz/base)
    aggregate=np.array([np.nanmedian(line) if np.isfinite(line).sum()>=2 else np.nan for line in relative])
    with open('fine.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['pcm_s','video_s','p5_hz','p6_hz','p8_hz','p11_hz','change_cents'])
        for t,fr,c in zip(seconds,hz,aggregate):
            w.writerow([f'{t:.2f}',f'{t+.0605:.4f}']+[f'{v:.2f}' if np.isfinite(v) else '' for v in [*fr,c]])
    level=[]
    for a,b in plateaus:
        v=aggregate[(seconds>=a)&(seconds<=b)]
        level.append(np.nanmedian(v))
        print(a,b,level[-1],np.nanpercentile(v,[10,90]))
    for j in range(3):
        ok=(seconds>=plateaus[j][1])&(seconds<=plateaus[j+1][0])&(aggregate>(level[j]+level[j+1])/2)
        print('step',j+1,'PCM',seconds[ok][0],'video',seconds[ok][0]+.0605)

if __name__=='__main__':
    x=resample_poly(np.fromfile(Path(sys.argv[1] if len(sys.argv)>1 else '../88.f32'),'<f'),1,4)
    measure(x)
    sustain(x)
    fine(x)
