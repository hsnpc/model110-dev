"""Reproduce reference for the piano recording 1000032585. Requires mono 48 kHz little-endian float32 PCM and NumPy. No engine/GUI data used.
Seeds below were transcribed from 10 ms hop spectral growth, partials and chromatic order, then checked against each attack.
Timing is acoustic, relative to decoded sample zero, not a key contact timestamp.
"""
import sys, csv
import numpy as np
from pathlib import Path
UP = """
10.63 10.86 11.03 11.31 11.54 11.81 11.97 12.15 12.38 12.60 12.95 13.21
13.50 13.69 13.91 14.15 14.39 14.66 14.92 15.16 15.39 15.63 15.87 16.12
16.35 16.55 16.77 17.01 17.25 17.48 17.71 17.95 18.20 18.44 18.71 18.98
19.26 19.54 19.77 20.05 20.33 20.57 20.89 21.09 21.37 21.58 21.79 22.00
22.22 22.42 22.63 22.89 23.08 23.31 23.52 23.70 23.94 24.11 24.33 24.55
24.73 24.92 25.10 25.32 25.49 25.75 25.90 26.07 26.29 26.47 26.60 26.81
26.99 27.16 27.33 27.53 27.66 27.81 28.02 28.16 28.43 28.60 28.73 28.94
29.15 29.41 29.66 29.98"""
DOWN = """
31.15 31.42 31.64 31.87 32.14 32.37 32.62 32.87 33.15 33.37 33.65 33.80
34.04 34.25 34.47 34.68 34.87 35.11 35.32 35.51 35.76 35.96 36.18 36.37
36.60 36.82 37.02 37.27 37.45 37.69 37.90 38.13 38.37 38.57 38.85 38.99
39.22 39.47 39.68 39.89 40.10 40.36 40.57 40.77 41.04 41.23 41.50 41.66
41.93 42.17 42.36 42.61 42.81 43.07 43.37 43.63 43.90 44.16 44.43 44.59
44.85 45.09 45.34 45.59 45.77 46.01 46.24 46.51 46.75 46.99 47.23 47.44
47.75 48.04 48.31 48.58 48.81 49.06 49.32 49.59 49.89 50.09 50.38 50.57
50.85 51.13 51.93 52.39"""
EXTRA = """
56.17 82
56.74 87
57.30 92
57.86 97
59.05 106
59.82 102
60.88 98
61.30 101
62.15 105
62.90 108
63.35 107
63.97 105
64.23 103
64.54 101
64.87 100
65.50 108
65.85 106
66.09 105
66.38 103
66.62 101
66.92 100
67.25 98
67.82 106
68.37 108
68.92 107
69.50 105
72.20 108
72.98 95
73.34 97
73.65 99
73.97 100
74.28 102
74.62 104
74.97 106
75.36 107
77.55 96
77.92 98
78.23 100
78.53 101
78.89 103
79.23 105
79.58 107
79.91 108
81.26 108
81.78 107
82.22 105
82.40 103
83.27 101
83.57 100
84.16 98
84.77 96
85.64 103
86.00 105
86.96 105
87.31 107
88.24 107
88.60 108
90.28 108
90.62 108
90.95 107
91.29 105
91.61 103
91.96 103
92.46 101
92.64 100
92.98 108
93.31 108
93.62 107
93.93 105
94.24 103
94.55 103
95.06 101
95.24 100
95.89 100
96.32 100
96.70 100
97.06 100
97.31 101
97.61 103
98.70 101
98.98 100
99.21 98
99.67 98
100.15 98
100.90 100
101.16 101
102.27 100
102.53 98
102.80 96
103.27 108
104.15 105
104.58 103
105.30 101
105.50 100
105.94 101
106.40 100
107.26 98
108.06 96
109.88 107
110.53 106
110.98 104
111.19 102
112.39 100
112.71 99
113.37 97
114.06 95
114.98 102
115.35 104
116.28 104
116.63 106
117.50 106
117.81 107
119.62 107
119.95 107
120.29 106
120.60 104
120.91 102
121.29 102
121.78 100
121.97 99
122.38 107
122.70 107
123.01 106
123.32 104
123.64 102
123.95 102
124.44 100
124.62 99
125.38 99
126.36 100
126.71 102
127.60 100
127.81 99
128.36 97
129.20 99
129.52 100
130.38 99
130.58 97
130.78 95
131.30 107
132.49 104
132.81 102
133.48 100
133.68 99
134.05 100
134.47 99
135.17 97
135.94 95"""
def hz(m):return 440*2**((m-69)/12)
def note(m):return 'C C# D D# E F F# G G# A A# B'.split()[m%12]+str(m//12-1)
def transcribe():
 assert len(UP.split())==len(DOWN.split())==88
 events=[(float(t),21+i,'up') for i,t in enumerate(UP.split())]+[(float(t),108-i,'down') for i,t in enumerate(DOWN.split())]
 for line in EXTRA.strip().splitlines():
  t,m=line.split();events.append((float(t),int(m),'extra'))
 return events
def estimate(x,m):
 z=abs(np.fft.rfft(x*np.hanning(len(x)),96000))
 p=np.flatnonzero((z[1:-1]>z[2:])&(z[1:-1]>=z[:-2]))+1
 h=np.arange(1, min(15,int(1300/hz(m)))+1) if m<58 else np.arange(1,2)
 freqs=[];levels=[];orders=[]
 for j in h:
  f=hz(m)*j; cents=1200*np.log2(p*.5/f)
  ok=p[(cents>-61)&(cents<(66 if j<4 else 96))]
  if len(ok)==0: continue
  k=ok[np.argmax(z[ok])]
  if z[k]<.006*z.max():continue
  u,v,w=np.log(z[k-1:k+2]+1e-10)
  fobs=(k+.5*(u-w)/(u-2*v+w))*.5
  freqs.append(fobs/j);levels.append(z[k]);orders.append(j)
 if not freqs:return np.nan,'none',0
 orders=np.array(orders);freqs=np.array(freqs);levels=np.array(levels)
 if m>=58 or (orders[0]==1 and m>=48 and levels[0]>=levels.max()*.14):
  return freqs[0],'line',1
 # Estimate the intercept of a stretched string comb from prominent local maxima.
 # Allow a few stronger adjacent-note tails to disagree with the majority.
 co=1200*np.log2(freqs/hz(m))
 H=orders**2-1
 b=np.linspace(0,.96 if m<33 else .55,49)
 base=np.arange(-45,26)
 err=co[None,None,:]-H[None,None,:]*b[:,None,None]-base[None,:,None]
 wt=(levels/levels.max())**.36
 score=np.sum(wt*np.exp(-.5*(err/9)**2),axis=-1)
 j,k=np.unravel_index(score.argmax(),score.shape)
 support=np.count_nonzero(abs(err[j,k])<18)
 return hz(m)*2**(base[k]/1200),'comb',support
if __name__=='__main__':
 a=np.fromfile(sys.argv[1] if len(sys.argv)>1 else '../85.f32','<f4')
 events=transcribe()
 w=csv.writer(sys.stdout)
 w.writerow('section,onset_s,midi,note,hz,cents,confidence,method,support'.split(','))
 for i,(time,m,group) in enumerate(events):
  end=min(time+(.210 if m<55 else .150),events[i+1][0]-.008 if i+1<len(events) else time+.18)
  x=a[round(48000*(time+.011)):round(48000*end)]
  f,method,support=estimate(x,m)
  conf='high'
  if method=='comb' and support<3:conf='moderate'
  if time in [15.63,29.15,67.82,66.38,123.01,110.53,47.75]:conf='moderate'
  if time==29.15:conf='uncertain'
  w.writerow([group,f'{time:.3f}',m,note(m),f'{f:.2f}',f'{1200*np.log2(f/hz(m)):.1f}',conf,method,support])
