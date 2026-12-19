"""Measure motion of the visually observed 1f band in select sustained intervals."""
import numpy as np
from pathlib import Path
import csv
import sys

windows={'84':[(19,30,83.3),(35,43,89.3),(44,54,121.1),(56,63,143.1),(65,72,156.3),(84,89,183.0)],
         '41':[(96,100,181.3),(102,105,195.6),(109,111,176.5)]}

def analyze(n,root,writer):
    # Gray arrays correspond to a 40 fps sample from the 1080 x 2340 screen.
    x=np.memmap(root/(n+'.gray'),dtype='u1',mode='r').reshape(-1,304,480)
    a=np.fromfile(root/(n+'.f32'),'<f')
    d=np.genfromtxt(root/(n+'.8.csv'),delimiter=',',skip_header=1)
    y=16 if n=='84' else 11
    v=x[:,y:y+7,160:320].astype('f').mean(axis=1)
    v-=v.mean(axis=1,keepdims=True)
    k=np.abs(np.fft.rfft(v,axis=1,n=1024)).mean(axis=0).argmax()
    assert 24<=k<=28
    cmpl=v@np.exp(-2j*np.pi*np.arange(160)*k/1024)/160
    speed=-np.angle(cmpl[1:]*cmpl[:-1].conj())*40/(2*np.pi)
    for start,end,partial in windows[n]:
        # Measure partial energy in a +/- few Hz effective window, step 25 ms.
        centers=np.arange(start*40,end*40)*1200
        bins=np.hanning(9600)*np.exp(-2j*np.pi*np.arange(9600)*partial/48000)
        levels=20*np.log10(np.abs(np.lib.stride_tricks.sliding_window_view(a,9600)[centers-4800]@bins)/2400+1e-12)
        for i in range(0,len(centers),8):
            t=start+i/40
            zone=slice(start*40+i,start*40+i+8)
            part=d[(d[:,0]>=t*48000)&(d[:,0]<(t+.2)*48000)&(d[:,1]==1)]
            writer.writerow([n, start, f'{t:.3f}', f'{t+.2:.3f}', f'{speed[zone].mean():.3f}',
                             f'{np.min(abs(cmpl[zone])):.2f}',partial,f'{np.mean(levels[i:i+8]):.2f}',
                             len(part),f'{np.median(part[:,2]):.2f}' if len(part) else ''])
        s=speed[40*start:40*end].reshape(-1,8).mean(axis=1)
        m=abs(cmpl[40*start:40*end])
        print(n,start,end,len(s), 'speed min/median/max',np.round(np.percentile(s,[0,50,100]),2),
              'min contrast',round(m.min(),2),'partial dB range',round(np.ptp(levels),1))

if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else '..')
    with open('strobe.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['clip','block_start_s','start_s','end_s','observed_1f_bars_per_sec','min_contrast','analyzed_audio_line_hz','line_level_dbfs','v8_replay_voiced_frames','v8_replay_median_hz'])
        for n in windows:
            analyze(n,root,w)
