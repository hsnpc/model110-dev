"""Re-measure hand selected string attacks in 48 kHz mono float PCM.

No tracker output or note order was used. The lists below are a transcription
of broadband novelty peaks and approximate partial spacing from spectral
inspection. They are NOT expected labels for other recordings. High means
sufficient for a coarse pitch check, not a claim of cent-level truth.
Question marks denote an uncertain event, root or octave, kept for review.
"""
from pathlib import Path
import csv
import sys
import numpy as np
from scipy.signal import find_peaks

events = {'41': """
1.56 25.3?
8.55 25.3?
17.24 25.8?
24.765 25.8?
28.205 33.8
30.18 33.8
33.02 31.6
36.01 38.8
38.695 45.2
40.255 49
41.88 54.7
43.78 59
45.91 79.2
47.645 80?
48.64 80
53.88 24.9?
56.31 25?
60.05 25?
63.295 25.3?
68.76 25?
72.655 25.6?
79.92 33.8
89.585 31.6
92.505 38.8
94.58 45.3
101.03 49
105.985 54.7
108.575 59
111.69 79.2
114.87 80
117.11 89.5
119.08 99
120.91 87.5?
122.355 114.5
123.965 114.5
125.68 65.5?
128.19 133.5
129.865 111.6
131.455 136.5
132.965 101.5
134.67 98?
135.85 99?
136.535 100?
137.06 99?
138.365 168?
140.02 314
141.97 147?
142.60 148?
143.56 152?
146.645 113?
148.225 152
149.69 152
151.10 232
152.235 224?
153.71 147
154.705 152
156.35 231
158.5 286?
160.055 390?
160.93 404
161.83 983
163.41 1100
164.845 1290
165.93 1100
167.62 1290
168.58 1290
170.365 1282
171.34 1282?
172.425 1431
173.63 1547
174.795 1734
175.86 894
177.245 2154
177.985 2154
179.365 2471?
180.28 2471?
181.415 2315?
182.53 2290
183.18 2290
183.67 2290
""", '84': """
2.46 36.4?
17.97 83.3
32.30 89.4
43.28 121.2
54.605 143
63.715 156.3
72.685 160
81.605 158
83.65 182.4
89.98 191.5
94.47 210
98.56 217
102.7 234.7
106.6 245
108.725 257
110.71 257?
111.645 245
114.875 257
117.295 247
119.51 256
122.075 278
123.95 330
126.26 314
128.385 335.7
131.18 354
132.97 379.5
135.67 403
137.815 405.6
140.025 484.5
142.47 498
144.34 498
145.875 502
147.895 498?
148.19 502
149.005 553
150.495 592
153.72 553
154.44 592
157.24 592
158.49 592?
159.105 647.5
161.35 686
163.595 780
166.91 795
168.51 861
169.965 949.5
172.05 861
173.15 795
174.59 686
175.445 647.5
176.305 592
177.035 592
177.86 553
178.67 498
180.315 406
181.145 379.5
181.885 336
182.57 330
183.54 256
189.59 217
191.415 592
193.13 780
194.695 502
196.255 379.5
"""}

def measure(x,t,hint):
    # Fit low-order partials allowing a bounded upward inharmonic shift.
    d=.42 if hint<150 else (.30 if hint<850 else .21)
    y=x[round(48000*(t+.03)):round(48000*(t+.03+d))]
    a=np.abs(np.fft.rfft(y*np.hanning(len(y)),48000))
    p=find_peaks(a,height=a.max()*.009,distance=4)[0]
    log=np.log(1e-10+a)
    f=p+.5*(log[p-1]-log[p+1])/(log[p-1]-2*log[p]+log[p+1])
    items=[]
    for k in range(1, 13 if hint<60 else 8):
        freq=hint*k
        ok=(f>=freq-max(1.65,freq*.008)) & (f<=freq+max(1.65,freq*(.008+min(.022,.0011*(k*k-1)))))
        if not np.any(ok):continue
        j=np.argmax(ok*a[p])
        items.append((k,f[j],20*np.log10(a[p[j]]/a.max())))
    if not items:return hint,False,'No supporting partial found'
    # Search for a coherent group of lines, then extrapolate to order one.
    k,v,db=np.array(items).T
    geom=np.arange(0,.00451,.00005)[:,None]
    estimates=v/k/np.sqrt(1+(k*k-1)*geom)
    test=np.median(estimates,axis=1)
    dev=np.abs(estimates/test[:,None]-1)
    costs=np.mean(np.minimum(dev,.012),axis=1)+np.abs(test/hint-1)*.23 + .18*geom[:,0]
    b=costs.argmin()
    valid=dev[b]<.011
    if k[0]==1 and db[0]>-25 and abs(v[0]/hint-1)<.012 and hint>180: hz=v[0]
    else:hz=test[b]
    supported=(valid.sum()>=3 and np.gcd.reduce(k[valid].astype(int))==1) or (hint>500 and valid.sum()>=2 and k[0]==1 and k[1]==2 and valid[0] and valid[1])
    ev=' '.join(f'{order}x~{freq:.1f}Hz({db0:+.0f}dB)' for (order,freq,db0),use in zip(items,valid) if use)
    return hz,supported,ev

def main(root):
    with open('anchors.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(('clip','onset_s','hz','confidence','evidence'))
        for n,ev in events.items():
            x=np.fromfile(root/(n+'.f32'),'<f')
            for line in ev.strip().splitlines():
                t,raw=line.split()
                hint=float(raw.rstrip('?'))
                hz,ok,evidence=measure(x,float(t),hint)
                level='high' if ok and '?' not in raw and abs(hz/hint-1)<.012 else 'review'
                w.writerow((n,f'{float(t):.3f}',f'{hz:.2f}',level,evidence))
if __name__=='__main__':
    main(Path(sys.argv[1] if len(sys.argv)>1 else '..'))
