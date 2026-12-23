"""Cancellation across an entire harmonic series, with matched true and false motion."""
from pathlib import Path
import sys
import numpy as np
from trough import TROUGH, capture, sha


def plans():
    for seed, (a4, midi, off, amount) in enumerate([
            (390,51,35.,3.), (490,55,-43.,-4.), (415,63,-11.,10.),
            (432,70,26.,-10.), (441,79,-35.,20.), (470,84,47.,-20.)]):
        sr,hop = ((48000,1144),(44100,1050))[seed%2]
        base = a4*np.exp2((midi-69)/12+off/1200)
        gap = (.72,1.18,1.84)[seed%3]
        lead = round((44.5+.07*(seed%3-1))*hop-TROUGH*sr)
        t = np.arange(-lead,round(1.76*sr))/sr
        p = (t-TROUGH) * np.pi*gap
        for scene in ('near_sine','rich'):
            for ratio in (.95,.98,1.):
                for action in ('still','false_upper','turn','turn_upper'):
                    shift = amount if action.startswith('turn') else 0.
                    upper = (2+seed%2) if action.endswith('upper') else 0
                    change = shift * np.clip((t-TROUGH+.02)/.04,0.,1.)
                    center = base * np.exp2(change/1200.)
                    wave = np.zeros_like(t)
                    for k in range(1,6):
                        hz = center * k
                        if k==upper:
                            extra = -np.sign(amount)*18*np.interp(t-TROUGH,[-.12,-.04,.04,.12],[0,1,1,0])
                            hz = hz * np.exp2(extra/1200.)
                        phase = np.cumsum(hz)*(2*np.pi/sr) + .83*k + seed
                        amp = k**(-1.1) * (.10 if scene=='near_sine' and k>1 else 1.)
                        # All partials of the other voice have opposite polarity
                        # when the two fundamentals cross the cancellation phase.
                        wave += amp * (np.sin(phase-k*p) - ratio*np.sin(phase+k*p))
                    wave *= .24*(1-np.exp(-np.maximum(t,0.)/.008))/(1+ratio)
                    assert max(abs(wave))<1
                    # PCM energy ratio uses the predefined host clock. The
                    # frontend decimation filter changes the internal energy.
                    power = np.mean(np.square(wave[:48*hop].reshape(48,hop)),axis=1)
                    depth = power[44]/min(power[41],power[47])
                    pcm = wave.astype('<f4').tobytes()
                    meta = dict(seed=seed,scene=scene,ratio=ratio,rate=sr,ref=a4,nominal=base,
                                off=off,lead=lead,gap_hz=gap,root_floor=(1-ratio)/(1+ratio),
                                span_ms=40,power_ratio=depth,action=action,delta=shift,offset_ms=0,
                                upper=upper,pcm=sha(pcm))
                    yield meta,pcm


if __name__=='__main__':
    capture(Path(sys.argv[1]),Path(sys.argv[2]),plans,432)
