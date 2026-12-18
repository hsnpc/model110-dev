#!/usr/bin/env python3
"""Paired time warps on 14 recordings. Measures changes relative to the same filtered recording."""
import argparse
import csv
import hashlib
import io
import tempfile
import subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import firwin, resample_poly
from dynamics import compile_driver
from score import write

IDS = ['iowa_bass_arco_ff_sule_e1', 'iowa_bass_pizz_ff_sule_e1',
       'iowa_cello_arco_ff_sulc_e2', 'iowa_cello_pizz_ff_sulc_e2',
       'iowa_violin_arco_ff_sule_e5', 'iowa_violin_pizz_ff_sule_e5',
       'iowa_bassoon_ff_c3', 'iowa_oboe_ff_a4', 'iowa_flute_nonvib_ff_c5',
       'iowa_horn_ff_c3', 'iowa_tuba_ff_g1', 'iowa_piano_mf_a4',
       'meta_092_3', 'meta_104_3']


def signal(row, directory):
    path = directory / row['clip']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=row['clip_sha256']:
        raise ValueError(path)
    x, rate = sf.read(path)
    assert len(x)>=round(1.68*rate) and x.ndim==1 and int(row['onset_clip_sample'])==rate//2
    # Keep the same centered anti-alias filter on the control and each variant.
    x = np.convolve(x, firwin(193,0.95,window=('kaiser',8.6)),mode='same')
    up = resample_poly(x,16,1,window=('kaiser',8.6))
    t = np.arange(round(1.65*rate))/rate-.5
    for offset in (0,-15,15):
        factor = np.exp2(offset*np.clip((t-.45)/.25,0.,1.)/1200)
        pos = np.r_[0,np.cumsum((factor[1:]+factor[:-1])*.5)]
        assert pos[-1]<len(x)-2
        u = 16 * pos
        i = np.floor(u).astype(int)
        w = u-i
        # Cubic interpolation on the oversampled waveform.
        a,b,c,d = up[np.maximum(0,i-1)],up[i],up[i+1],up[i+2]
        y = b+w*.5*((c-a)+w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d)))
        assert np.max(np.abs(y))<1.0
        yield rate, offset, y.astype('=f4').tobytes()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root',type=Path,required=True)
    ap.add_argument('--corpus',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--core-lib',type=Path)
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    with (args.corpus/'clips.csv').open() as f:
        clips={r['id']:r for r in csv.DictReader(f)}
    result=[]
    details=[]
    with tempfile.TemporaryDirectory() as temp:
        driver,_=compile_driver(args.app_root,args.core_lib,Path(temp))
        for id_ in IDS:
            sample=clips[id_]
            nominal=440*2**((int(sample['midi'])-69)/12)
            base={}
            for rate,shift,data in signal(sample,args.corpus):
                for mode in ('standard','strong'):
                    raw=subprocess.check_output([driver,str(rate),'440',mode],input=data)
                    trace=np.loadtxt(io.BytesIO(raw),delimiter=',')
                    t=trace[:,0]/rate-.5
                    if shift==0:
                        base[mode]=trace
                        continue
                    orig=base[mode]
                    assert np.array_equal(trace[:,0],orig[:,0])
                    assert np.array_equal(trace[t<.45],orig[t<.45])
                    expected=shift*np.clip((t-.45)/.25,0.,1.)
                    def pitch(f):
                        return 1200*np.log2(np.where(f[:,1]==1,f[:,2],np.nan)/nominal)
                    c0,c1=pitch(orig),pitch(trace)
                    delta=c1-c0
                    error=delta-expected
                    valid=(np.abs(c0)<50)&(np.abs(c1-expected)<50)
                    late=(t>=.95)&(t<1.15)
                    ok=late&valid
                    delayed=np.flatnonzero((t>=.45)&valid&(delta/shift>=.5))
                    def val(x):
                        return round(float(x),5) if np.isfinite(x) else None
                    start=dict(id=id_,sr=rate,mode=mode,shift_c=shift)
                    result.append(dict(start,clip_sha256=sample['clip_sha256'],
                        late_n=int(late.sum()),late_control_tracked=int((late&np.isfinite(c0)).sum()),
                        late_shifted_tracked=int((late&np.isfinite(c1)).sum()),late_valid_pairs=int(ok.sum()),
                        late_shift_median_c=val(np.median(delta[ok])) if ok.any() else None,
                        late_median_abs_error_c=val(np.median(np.abs(error[ok]))) if ok.any() else None,
                        midpoint_delay_ms=val(1000*t[delayed[0]]-575) if len(delayed) else None))
                    for i in np.flatnonzero(t>=.4):
                        details.append(dict(start,ms=val(1000*t[i]),expected_c=val(expected[i]),
                            control_c=val(c0[i]),warped_c=val(c1[i]),difference_c=val(delta[i]),
                            paired=int(valid[i])))
    write(args.out/'recorded.csv',result)
    write(args.out/'recorded-frames.csv',details)
    print(len(result),'paired comparisons')


if __name__=='__main__':
    main()
