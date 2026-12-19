#!/usr/bin/env python3
"""Time-domain pitch sweeps over stratified instrument recordings."""
import argparse
import csv
import gzip
import hashlib
import io
import itertools
import json
import os
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import firwin, resample_poly

HERE = Path(__file__).resolve().parent
LEAD = 0.5
END = 1.10
MODES = ('standard','strong')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def manifest(corpus):
    """Select without engine results; balance family/register, kind, source, dynamic."""
    groups = defaultdict(list)
    for r in read(corpus/'catalog.csv'):
        if not r['review'] and float(r['available_ms']) >= 1150:
            groups[(r['family'],r['band'])].append(r)
    chosen, kind, source, dynamic = [], Counter(), Counter(), Counter()
    for group, values in sorted(groups.items()):
        for _ in range(min(3,len(values))):
            r = min(values,key=lambda h:(kind[group[0],h['kind']],
                    source[group[0],h['source']],dynamic[group[0],h['dynamic']],
                    hashlib.sha256(('motion9:'+h['id']).encode()).hexdigest()))
            chosen.append(r)
            values.remove(r)
            kind[group[0],r['kind']] += 1
            source[group[0],r['source']] += 1
            dynamic[group[0],r['dynamic']] += 1
    return chosen


def paths(r, index):
    # A balanced schedule gives every source small, moderate, late and wide
    # motion, plus alternating additional reversal. All changes start after
    # onset; preserve the source's actual attack, amplitude and partial ratios.
    sign = 1 if (index%2)==0 else -1
    if int(r['midi'])>=108:
        sign_wide = -1
    elif int(r['midi'])<=21:
        sign_wide = 1
    else:
        sign_wide = sign
    yield 'control', [(0,0),(END,0)]
    yield 'fine', [(0,0),(.30,0),(.55,sign*(.5,1,3,5)[(index//2)%4]),(END,sign*(.5,1,3,5)[(index//2)%4])]
    medium = -sign*(10,20,40)[(index//2)%3]
    yield 'medium', [(0,0),(.28,0),(.52,medium),(END,medium)]
    late = -sign*(3,10,20)[(index//2)%3]
    yield 'late', [(0,0),(.60,0),(.79,late),(END,late)]
    wide = sign_wide*(70,125)[(index//2)%2]
    yield 'wide', [(0,0),(.25,0),(.52,wide),(END,wide)]
    if index%2==0:
        # Reverse once; evaluate both the initial swing and final plateau.
        reversal = -sign*20
        yield 'reverse', [(0,0),(.25,0),(.44,reversal),(.58,reversal),(.80,-.60*reversal),(END,-.60*reversal)]


def load(r, corpus):
    path = corpus/r['clip']
    if digest(path)!=r['clip_sha256']:
        raise ValueError(f'Changed audio: {path}')
    x, sr = sf.read(path)
    assert x.ndim==1 and int(r['onset_clip_sample'])==round(LEAD*sr)
    # Common anti-aliasing (up to 125 cents positive travel), and phase
    # continuous fractional delay on a 16x polyphase-interpolated signal.
    x = np.convolve(x,firwin(193,.90,window=('kaiser',8.6)),mode='same')
    peak=np.max(np.abs(x))
    if peak > .90:
        x *= .90/peak
    up=resample_poly(x,16,1,window=('kaiser',8.6))
    return x, up, sr


def render(up,sr,curve):
    t=np.arange(round((LEAD+END)*sr))/sr-LEAD
    c=np.interp(t,*zip(*curve))
    f=np.exp2(c/1200)
    pos=np.r_[0.,np.cumsum(.5*(f[:-1]+f[1:]))]
    u=16*pos
    i=np.floor(u).astype(int)
    w=u-i
    assert i[-1]+2<len(up)
    a,b,d,e=up[np.maximum(i-1,0)],up[i],up[i+1],up[i+2]
    y=b+.5*w*((d-a)+w*((2*a-5*b+4*d-e)+w*(-a+3*b-3*d+e)))
    assert np.max(np.abs(y))<1.
    return y.astype('<f4'),t,c,pos/sr-LEAD


def source_reference(x,sr,r):
    """Independent approximate source-F0 path, never used to tune an engine.

    Harmonic peak agreement around the catalog label gives a conservative
    diagnostic reference. Ambiguous/insufficient evidence stays NaN.
    """
    center=float(r['line_hz'])
    nominal=440*2**((int(r['midi'])-69)/12)
    if abs(1200*np.log2(center/nominal))>60: center=nominal
    # At very low F0, use at least 10 cycles when clip length allows.
    width=min(.26,max(.09,10/center))
    n=round(width*sr/2)
    win=np.hanning(2*n+1)
    fft=1<<int(np.ceil(np.log2(len(win)*8)))
    ts=np.arange(.12,1.075,.02)
    estimates=[]
    for t in ts:
        j=int(round((LEAD+t)*sr))
        if j-n<0 or j+n>=len(x):
            estimates.append(np.nan); continue
        mag=np.abs(np.fft.rfft(x[j-n:j+n+1]*win,n=fft))
        peak=mag.max()
        support=[]
        for m in range(1,9):
            f=center*m
            k=round(f*fft/sr)
            d=max(2,round(k*.05))
            if k+d>=len(mag)-1: break
            p=k-d+np.argmax(mag[k-d:k+d+1])
            if p<=0 or p>=len(mag)-1 or mag[p]<.025*peak or mag[p]<1e-7:
                continue
            if mag[p]<=mag[p-1] or mag[p]<=mag[p+1]:
                continue
            z=np.log(mag[p-1:p+2]+1e-20)
            hz=(p+.5*(z[0]-z[2])/(z[0]-2*z[1]+z[2]))*sr/fft/m
            cents=1200*np.log2(hz/center)
            support.append((m,cents,mag[p]))
        if len(support)>=2:
            vals=np.array([j[1] for j in support])
            # Use a consensus cluster, allowing minor stretch and window tilt.
            cen=max(vals,key=lambda v: int(np.sum(abs(vals-v)<=12)))
            keep=abs(vals-cen)<=12
            estimate=np.median(vals[keep]) if keep.sum()>=2 else np.nan
        else:
            estimate=np.nan
        estimates.append(estimate+1200*np.log2(center/nominal))
    return ts,np.asarray(estimates)


def interpolate(t,values,target):
    # A NaN at either bracketing frame suppresses interpolation. Do not bridge
    # missing detections or absent independent spectral evidence.
    return np.interp(target,t,values,left=np.nan,right=np.nan)


def run_native(play, path, sr, mode):
    response=subprocess.check_output([str(play),str(sr),mode,str(path),'direct'])
    a=np.loadtxt(io.BytesIO(response),delimiter=',',skiprows=1)
    assert a.ndim==2 and a.shape[1]==6
    return a


def as_cents(a, nominal):
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.where(a[:,1]==1,1200*np.log2(a[:,2]/nominal),np.nan)


def first3(mask):
    k=np.flatnonzero(mask[2:] & mask[1:-1] & mask[:-2])
    return int(k[0]) if len(k) else None


def number(v, digits=5):
    return round(float(v),digits) if v is not None and np.isfinite(v) else ''


def csv_write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def metric(t, cur, base, expected, source_curve, curve, path):
    # A coarse note-relative error allows continuous large pitch movements.
    # Fallback outside reliable spectral evidence uses catalog deviation.
    is_tracked=np.isfinite(cur)
    err=cur-source_curve-expected
    valid=np.isfinite(base)&(abs(base-source_curve)<=50)&is_tracked
    paired=valid&(abs(err)<=50)
    delta=cur-base
    rel_error=delta-expected
    post=t>=curve[1][0]
    end=curve[-2][0]
    plateau=t>=min(end+.12,.97)
    # For reversal score first-ramp crossing during that same swing only.
    initial=curve[2][1] if path!='control' else 0
    cross_t=(curve[1][0]+curve[2][0])/2 if path!='control' else np.nan
    cross_valid=paired&post
    if path=='reverse': cross_valid&=(t<=curve[4][0])
    cross=np.flatnonzero(cross_valid & (np.sign(initial)*delta>=abs(initial)/2))
    i=first3(plateau&paired&(abs(rel_error)<=1.0))
    late_ok=plateau&paired
    return dict(post_frames=int(post.sum()),post_missing=int((post&~is_tracked).sum()),
                post_wrong=int((post&is_tracked&(abs(err)>50)).sum()),
                post_octave=int((post&is_tracked&(abs(abs(err)-1200)<=60)).sum()),
                post_double_octave=int((post&is_tracked&(abs(abs(err)-2400)<=60)).sum()),
                post_pair_eligible=int((post&valid).sum()),post_valid_pairs=int((post&paired).sum()),
                late_frames=int(plateau.sum()),late_pairs=int(late_ok.sum()),
                late_delta_median_c=number(np.median(delta[late_ok]) if late_ok.any() else None),
                late_error_median_c=number(np.median(abs(rel_error[late_ok])) if late_ok.any() else None),
                late_abs_error_max_c=number(np.max(abs(rel_error[late_ok])) if late_ok.any() else None),
                settled_1c=int(i is not None),
                settle_delay_ms=number((t[i+2]-end)*1000 if i is not None else None,2),
                midpoint_delay_ms=number((t[cross[0]]-cross_t)*1000 if path!='control' and len(cross) else None,2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus',type=Path,required=True)
    p.add_argument('--play',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--manifest',type=Path,default=HERE/'manifest.csv')
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    play=args.play.resolve()
    if args.manifest.exists():
        rows=read(args.manifest)
        expected=manifest(args.corpus)
        assert [x['id'] for x in rows]==[x['id'] for x in expected]
        assert [x['clip_sha256'] for x in rows]==[x['clip_sha256'] for x in expected]
    else:
        rows=manifest(args.corpus)
        csv_write(args.manifest,rows)
    csv_write(args.out/'manifest.csv',rows)
    metadata=dict(play_sha256=digest(play),manifest_sha256=digest(args.manifest),
                  generator_sha256=digest(Path(__file__)),clips=len(rows),modes=MODES,
                  lead_s=LEAD,duration_s=END,numpy=np.__version__, stage='direct MIC, automatic at A4 440')
    (args.out/'run.json').write_text(json.dumps(metadata,indent=2)+'\n')
    metrics=[]
    with tempfile.TemporaryDirectory() as td,gzip.open(args.out/'frames.csv.gz','wt',newline='') as ff:
        path=Path(td)/'audio.f32'
        writer=csv.writer(ff)
        writer.writerow('id family band mode path sr sample t_s source_t_s expected_c source_spectral_c source_reference_c warped_c control_mapped_c paired'.split())
        for index,r in enumerate(rows):
            x,up,sr=load(r,args.corpus)
            nominal=440*2**((int(r['midi'])-69)/12)
            source_t,source_c=source_reference(x,sr,r)
            controls={}
            for name,curve in paths(r,index):
                y,st,cp,mp=render(up,sr,curve)
                path.write_bytes(y.tobytes())
                pcm_hash=digest(path)
                for mode in MODES:
                    trace=run_native(play,path,sr,mode)
                    if name=='control':
                        controls[mode]=trace
                        continue
                    orig=controls[mode]
                    np.testing.assert_array_equal(trace[:,0],orig[:,0])
                    clock=trace[:,0]/sr-LEAD
                    before=clock<curve[1][0]
                    np.testing.assert_array_equal(trace[before],orig[before])
                    times=np.interp(clock,st,mp)
                    expected=np.interp(clock,st,cp)
                    c0=as_cents(orig,nominal)
                    c1=as_cents(trace,nominal)
                    base=interpolate(clock,c0,times)
                    ind=interpolate(source_t,source_c,times)
                    reference=np.where(np.isfinite(ind),ind,float(r['ref_delta_c']))
                    k=dict(id=r['id'],family=r['family'],band=r['band'],kind=r['kind'],
                           source=r['source'],mode=mode,path=name,sr=sr,pcm_sha256=pcm_hash,
                           start_s=curve[1][0],first_target_c=curve[2][1],final_c=curve[-1][1])
                    metrics.append(dict(k,**metric(clock,c1,base,expected,reference,curve,name),
                                       independent_ref_frames=int(np.sum(np.isfinite(ind)&(clock>=curve[1][0])))))
                    is_pair=np.isfinite(base)&(abs(base-reference)<=50)&np.isfinite(c1)&(abs(c1-reference-expected)<=50)
                    for i in np.flatnonzero(clock>=curve[1][0]):
                        writer.writerow([r['id'],r['family'],r['band'],mode,name,sr,int(trace[i,0]),number(clock[i]),number(times[i]),
                            number(expected[i]),number(ind[i]),number(reference[i]),number(c1[i]),number(base[i]),int(is_pair[i])])
            if index%5==4 or index==len(rows)-1:
                csv_write(args.out/'trials.csv',metrics)
                print(f'{index+1}/{len(rows)} clips, {len(metrics)} comparisons',flush=True)
    print('completed',len(metrics),flush=True)

if __name__=='__main__': main()
