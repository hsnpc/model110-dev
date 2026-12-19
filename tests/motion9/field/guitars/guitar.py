"""Measure rising and falling open-string pitch crossings in two guitar clips."""
import numpy as np, csv
from pathlib import Path
P = Path(__file__).resolve().parent
offset={86:.034708,87:.040792}
def load(n):
    x=np.fromfile(P.parent/f'{n}.f32','<f')
    ui=np.loadtxt(P.parent/f'{n}.ui.csv',delimiter=',',usecols=(0,2),skiprows=1).T
    parts=[]
    for k in [7,8]:
        a=np.loadtxt(P.parent/f'{n}.{k}.csv',delimiter=',',skiprows=1)
        parts.append((a[:,0]/48000+offset[n],a[:,2]))
    return x,[ui,*parts]

def peaks(x,t,n,ms=120):
    i=round((t-offset[n])*48000)
    L=ms*24
    y=x[i-L:i+L]
    z=20*np.log10(np.abs(np.fft.rfft(y*np.hanning(len(y)),48000))+.00001)
    j=np.where((z[1:-1]>z[:-2])&(z[1:-1]>z[2:]))[0]+1
    j=j[np.argsort(-z[j])][:24]
    f=j+0.5*(z[j-1]-z[j+1])/(z[j-1]+z[j+1]-2*z[j])
    return f,z[j]-z[j[0]]

cache={n:load(n) for n in offset}
cases=[
    (86,7.25,8.55,80,-1,[3,4,5,6,7,8],'rapid low drop and display gap'),
    (86,20.4,21.4,81.5,-1,[2,3,4,5,6,7,8],'low fall'),
    (86,77.12,78.25,81.5,1,[3,4,5,6,7,8],'small low rise'),
    (86,99.4,100.5,108,1,[3,4,6,7,8],'low rise before interference'),
    (87,18.48,19.75,82,1,[2,3,5,7,8],'low rise'),
    (87,23.82,25.3,82,-1,[2,3,5,8],'low fall'),
    (87,145.45,146.65,244,-1,[2,3,4,5,6],'upper fall'),
    (87,148.0,149.65,244,1,[2,3,4,5,6,7,8],'upper rise')
]
def estimate(x,n,t,thr,ids,ms):
    f,z=peaks(x,t,n,ms)
    support=[]
    for p in ids:
        k=np.flatnonzero((np.abs(f/p-thr)<min(.07*thr,.48*thr/p))&(z>=-30))
        if k.size:support.append((p,f[k[0]]/p))
    if len(support)<3: return np.nan, support
    h=np.array([v for p,v in support])
    if np.sum(abs(h-np.median(h))<thr*.01)<3:return np.nan,support
    return np.median(h),support

def crossing(t,h,start,end,thr,d):
    good=(t>=start)&(t<=end)&(abs(h-thr)<thr*.1)&((h-thr)*d>=0)
    k=np.flatnonzero(good[2:]&good[1:-1]&good[:-2])
    return float(t[k[0]]) if len(k) else None

def report():
    with open(P/'crossings.csv','w') as c,open(P/'tracks.csv','w') as u:
        w=csv.writer(c)
        w.writerow('clip,start_s,end_s,event,threshold_hz,direction,audio_100ms_s,audio_120ms_s,audio_160ms_s,display_s,v7_s,v8_s,display_minus_audio_ms,v7_minus_audio_ms,v8_minus_audio_ms'.split(','))
        q=csv.writer(u)
        q.writerow('clip,time_s,estimated_hz,display_hz,v7_hz,v8_hz,partial_order_and_hz_divided_by_order'.split(','))
        for n,start,end,thr,d,ids,desc in cases:
            x,ds=cache[n]
            tt=np.arange(round(start*100),round(end*100)+1)/100
            times=[]
            for ms in (100,120,160):
                est=[]
                for t in tt:
                    h,support=estimate(x,n,t,thr,ids,ms)
                    est.append(h)
                    if ms==120:q.writerow([n,t,round(h,3) if np.isfinite(h) else '',*[round(b[np.argmin(abs(a-t))],3) for a,b in ds],' '.join('%d/%.2f'%v for v in support)])
                times.append(crossing(tt,np.array(est),start,end,thr,d))
            obs=[crossing(a,b,start,end,thr,d) for a,b in ds]
            w.writerow([n,start,end,desc,thr,d,*times,*[round(t,4) if t is not None else '' for t in obs],*[int(round((t-times[1])*1000)) if t is not None and times[1] is not None else '' for t in obs]])
if __name__=='__main__':report()
