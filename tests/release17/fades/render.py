"""Deterministic recording transformations for the v0.0.17 fade panel."""
from fractions import Fraction
from hashlib import sha256
import math
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly
import soundfile as sf

from select_panel import DEV, REFS, read, save

HERE = Path(__file__).resolve().parent
MODES = ('standard','prostrong','basic','pickup')
EDGES = ('kw_021_H','meta_021_2','iowa_piano_ff_c8','meta_108_3')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def rms(y):
    return max(1e-12, float(np.sqrt(np.mean(y*y))))


def render(audio, row, rate, aim, lead, length):
    src = audio/row['clip']
    assert sha(src) == row['clip_sha256']
    x,s = sf.read(src)
    assert x.ndim==1 and s==int(row['sr'])
    guide = 440 * 2**((int(row['midi'])-69)/12 + float(row['ref_delta_c'])/1200)
    frac = Fraction(rate/s*guide/aim).limit_denominator(8192)
    up,dn = frac.numerator,frac.denominator
    delivered = guide*rate*dn/(s*up)
    assert abs(1200*math.log2(delivered/aim)) < .02, (row['id'], delivered, aim)
    origin = int(row['onset_clip_sample'])
    pad = (-origin)%dn
    y = resample_poly(np.pad(x,(pad,0)),up,dn,window=('kaiser',8.6))
    start = (origin+pad)*up//dn
    assert start>=lead and len(y)>=start+length,(row['id'],len(y)-start,length)
    return y[start-lead:start+length],delivered


def support(x,rate,hz):
    # Use only post-onset samples. Query the 150 ms preceding each hop.
    # This independent mask covers a nominal spectral line or two coprime orders.
    n=round(rate*.15)
    y=x[-n:].copy()
    y-=np.mean(y)
    if len(y)!=n or n*hz<rate*5 or rms(y)<.00032:
        return '-'
    nf=1<<(4*n-1).bit_length()
    mag=np.abs(np.fft.rfft(y*np.hanning(n), nf))
    # Reject ambiguous peaks close to another partial.
    base=hz*nf/rate
    orders=[]
    for k in range(1,9):
        mid=k*base
        if mid+base*.5>=len(mag):break
        lo,hi=math.ceil(mid*2**(-50/1200)),math.floor(mid*2**(50/1200))
        j=lo+np.argmax(mag[lo:hi+1])
        if mag[j]<mag[j-1] or mag[j]<mag[j+1] or mag[j]<.06*mag.max():continue
        side=np.r_[mag[round(mid-.48*base):round(mid-.29*base)],mag[round(mid+.29*base):round(mid+.48*base)]]
        if mag[j]>4*np.median(side):orders.append(k)
    return '+' if 1 in orders or any(math.gcd(a,b)==1 for a in orders for b in orders) else '-'


def generate(audio, folder):
    cat={r['id']:r for r in read(DEV/'validation/v016/range/range/catalog.csv')}
    src={r['id']:r['sha256']for r in read(audio/'sources.csv')}
    panel=read(HERE/'panel.csv')
    assert len(panel)==48
    unique={src[r[k]]for k in ('id','partner')for r in panel}|{src[k]for k in EDGES}
    assert len(unique)==100
    rows=[]
    def add(x,scene,a,rate,lead,freq,ref,off,route,partner='',step=0,second=0,nextref=0,phase=0):
        assert np.max(np.abs(x))<=1.
        pcm=(x*(10**(-42/20) if route=='mic' else 1.)).astype('=f4')
        num=len(rows)
        path=folder/f'{num}.f32'
        pcm.tofile(path)
        hop={44100:1050,48000:1144}[rate]
        # The activity mask is computed from the waveform without tracker output.
        mask=''
        if scene in ('dry','fade6','fade12','fade24'):
            mask=''.join(support(x[lead:n],rate,freq)for n in range(hop,len(x)+1,hop)
                         if lead+rate//2<=n<lead+rate)
        switch=256*round((lead+.5*rate)/256)if nextref else 0
        rows.append(dict(job=num,scene=scene,family=a['family'],instrument=a['instrument'],
                         id=a['id'],partner=partner,step=step,ref=ref,next_ref=nextref,
                         switch_sample=switch,rate=rate,lead=lead,phase=phase,offset=off,route=route,
                         hz=freq,second_hz=second,mask=mask,samples=len(x),pcm_sha256=sha(path)))
    for row in panel:
        a,b=[cat[row[k]]for k in ('id','partner')]
        assert row['a_sha']==src[a['id']] and row['b_sha']==src[b['id']]
        ref,rate,phase,step=map(int,[row[k]for k in ('ref','rate','phase','step')])
        lead=round(.33*rate)+round(phase*{44100:1050,48000:1144}[rate]/9)
        off=float(row['offset'])
        nominal=ref*2**((int(a['midi'])-69)/12+off/1200)
        x,hz=render(audio,a,rate,nominal,lead,rate)
        x*=.27/np.max(abs(x))
        t=(np.arange(len(x))-lead)/rate
        def emit(y,scene,**kw):
            add(y,scene,a,rate,lead,hz,kw.pop('ref',ref),off,row['route'],phase=phase,**kw)
        emit(x,'dry')
        for db in (6,12,24):
            emit(x*10**(-db*np.clip((t-.32)/.5,0,1)/20),'fade'+str(db))
        # Constructed dampers reach digital zero exactly at 500 ms, with no engine mute flag.
        for duration,scene in ((.006,'mute'),(.12,'damp')):
            gain=.5-.5*np.cos(np.pi*np.clip((.5-t)/duration,0,1))
            cut=x*gain
            emit(cut,scene)
        restart=lead+round(.63*rate)
        # Independent physical attack from a second sample for handoff. Preserve
        # the ringing first source while the incoming line gains prominence.
        for scene,onset in [('restart',restart),('handoff',lead+round(.5*rate))]:
            layer=cut.copy() if scene=='restart' else x*10**(-24*np.clip((t-.48)/.46,0,1)/20)
            n=len(layer)-onset
            pre=round(.03*rate)
            if scene=='restart':
                y=x[lead-pre:lead+n].copy()
                f=hz
            else:
                y,f=render(audio,b,rate,nominal*2**(step/12),pre,n)
                y*=.27/np.max(abs(y))
            y[:pre]*=.5-.5*np.cos(np.pi*np.arange(pre)/pre)
            layer[onset-pre:]+=y
            emit(layer,scene,partner=b['id'] if scene=='handoff' else a['id'],
                 step=step if scene=='handoff' else 0,second=f)
        if int(row['ref_sweep']):
            for alt in REFS:emit(x,'reference',ref=alt)
            before,after=(390,490)if int(row['index'])%2==0 else (490,390)
            emit(x,'live',ref=before,nextref=after)
    for i,k in enumerate(EDGES):
        a=cat[k]
        midi=12 if i<2 else 108
        for j,ref in enumerate(REFS):
            for off0 in (0,49.9,55.75,60.):
                off=off0 if i>=2 else -off0
                rate=(44100,48000)[(i+j)%2]
                lead=round(.32*rate)
                aim=ref*2**((midi-69)/12+off/1200)
                x,hz=render(audio,a,rate,aim,lead,rate)
                x*=.15/np.max(abs(x))
                add(x,'C0' if midi==12 else 'C8',a,rate,lead,hz,ref,off,'direct')
    assert len(rows)==592
    save(folder/'inputs.csv',rows)
    return rows
