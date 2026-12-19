from reference import *
a=np.fromfile('../85.f32',np.float32)
ev=transcribe()
w=csv.writer(sys.stdout)
w.writerow(['onset_s','midi','root_peak_hz','lo_peak_hz','mid_peak_hz','lo_minus_root_db','mid_minus_root_db','lo_2nd_hz','root_decay_db_120ms'])
for start,m,sec in ev:
 if m<95 or start==29.15:continue
 x=a[round((start+.005)*48000):round((start+.125)*48000)]
 y=a[round((start+.125)*48000):round((start+.245)*48000)]
 z=20*np.log10(abs(np.fft.rfft(x*np.hanning(len(x)),48000))+1e-9); s=20*np.log10(abs(np.fft.rfft(y*np.hanning(len(y)),48000))+1e-9)
 peak=lambda l,h: l+np.argmax(z[l:h])
 k=peak(round(hz(m-.4)),round(hz(m+.45)))
 lo=peak(40,320); mid=peak(900,1150)
 lo2=max([j for j in range(40,320) if abs(j-lo)>16],key=lambda j:z[j])
 diff=max(s[k-14:k+15])-z[k]
 w.writerow([start,m,k,lo,mid,round(z[lo]-z[k],1),round(z[mid]-z[k],1),lo2,round(diff,1)])
