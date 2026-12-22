"""Render independent pitch movements and fixed controls for the long settling panel."""
import argparse
import csv
import hashlib
import io
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import firwin

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
sys.path.insert(0, str(DEV/'tests/release16/motion'))
import composite as c
from composite import rec
OLD = DEV/'validation/v017/motion'
AMPLITUDES = (.5,1.,3.,5.,10.,20.)
REFERENCES = (390,415,432,440,442,466,490,437.6)
OFFSETS = (-56.4,-55.6,-50.3,-49.7,-33.7,-9.1,5.6,22.3,49.7,50.3,55.6,56.4)
T0, END = .4, 1.136
# Fixed sweep windows, in seconds relative to the original onset.
CURVES = dict(
    dry=([.25,.49],[0,0]), fixed=([.25,.49],[0,0]),
    slow=([.22,.49],[0,1]), quick=([.405,.485],[0,1]),
    pause=([.19,.28,.405,.49],[0,.55,.55,1]),
    reverse=([.185,.285,.385,.49],[0,-1,-1,1]),
    through=([.30,.49],[0,1]))
MODES = c.MODES


def sources(bank):
    digests={z['id']:z['sha256'] for z in rec.read(bank/'sources.csv')}
    excluded={digests[z['id']] for panel in ('composite','disjoint','recorded')
              for z in rec.read(OLD/(panel+'-trials.csv'))}
    for z in rec.read(DEV/'tests/release17/fades/panel.csv'):
        excluded.update((z['a_sha'],z['b_sha']))
    for z in rec.read(DEV/'validation/v017/duets/base/roster.csv'):
        excluded.update(digests[z[k]] for k in ('fixed','moving'))
    catalog=rec.read(bank/'catalog.csv')
    chosen=[]
    for f,family in enumerate(sorted({z['family']for z in catalog})):
        options=[z for z in catalog if z['family']==family and not z['review']
                 and float(z['available_ms'])>=1198 and abs(float(z['ref_delta_c']))<=32]
        for j in range(12):
            split=('development','reserved')[j//6]
            taken=[r for r in chosen if r['split']==split and r['family']==family]
            def rank(z):
                return (sum(r['band']==z['band'] for r in taken),
                        sum(r['instrument']==z['instrument'] for r in taken),
                        hashlib.sha256(('settling18/'+z['id']).encode()).digest())
            z=min((z for z in options if digests[z['id']]not in excluded),key=rank)
            excluded.add(digests[z['id']])
            i=len(chosen)
            # The acoustic speed is independent of reference frequency. A4
            # affects the grid, never the physical pitch of these recordings.
            ref=REFERENCES[(f+j)%8]
            off=OFFSETS[(5*j+f)%12]
            amp=AMPLITUDES[(j+f)%6]
            direction=1 if (j//2+f+j//6)%2 else -1
            chosen.append(dict(index=i,id=z['id'],split=split,upstream=digests[z['id']],
                family=family,instrument=z['instrument'],band=z['band'],midi=int(z['midi']),
                ref=ref,off=off,rate=(44100,48000)[(f//2+j)%2],amount=amp*direction,
                pad_index=(2*f+j)%9,depth=(.55,.96,.83)[(j+2*f)%3],dip=(.32,.39,.465)[(f+j)%3],
                drift=float(z['ref_delta_c'])))
    assert len({r['upstream'] for r in chosen})==len(chosen)==96
    return chosen


def synthetic():
    rows=[]
    for j in range(36):
        rows.append(dict(index=j+96,id='tone%02d'%j,split='calibrated',upstream='',
                     family='Generated',instrument='Harmonic',band='generated',
                     midi=(38,57,72,86,50,68)[(j%6+j//6)%6],ref=REFERENCES[(j+j//6)%8],
                     off=OFFSETS[(j*5+j//6)%12],rate=(44100,48000)[(j+j//6)%2],
                     amount=AMPLITUDES[j%6]*(1 if (j//6)%2 else -1),pad_index=j%9,
                     depth=(.4,.85,.96)[j//12],dip=(.32,.39,.465)[(j%6+j//12)%3],drift=0.))
    return rows


def prepare(bank,z,row):
    sr=row['rate']
    generated=z is None
    lead=T0
    pad=round(row['pad_index']*{44100:1050,48000:1144}[sr]/9)
    if not generated:
        nominal,t,_,synth=c.render_source(bank,z,row['off'],440,sr)
        x,rate=sf.read(bank/z['clip'])
        x=np.convolve(x,firwin(193,.76*min(1.,sr/rate),window=('kaiser',8.6)),'same')
        ref_t,ref_c=rec.source_reference(x,rate,z)
        ref_t=ref_t/(2**(row['off']/1200))
    else:
        t=np.arange(-round(lead*sr),round(1.61*sr))/sr
        nominal=row['ref']*2**((row['midi']-69)/12+row['off']/1200)
        ref_t=np.array([0.,1.61])
        ref_c=np.zeros(2)
    # Smooth single-notch amplitude modulation, with identical unturned control.
    m=row['depth']
    gain=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2
    for path,(times,levels) in CURVES.items():
        amp=row['amount'] if path not in ('dry','fixed') else 0.
        target=np.interp(t,times,levels)*amp
        if generated:
            hz=nominal*np.exp2(target/1200.)
            phase=np.r_[0.,np.cumsum(np.pi*(hz[:-1]+hz[1:])/sr)]
            amp0=np.where(t>=0,.15*(1.-np.exp(-np.maximum(0,t)/.010)),0.)
            pcm=sum(amp0/k**1.07 * np.exp(-(.44+.08*k)*t)*np.sin(k*phase+.43*k)
                    for k in range(1,9) if k*nominal<sr*.4)
            mapped=t
        else:
            pcm,mapped=synth(target,False)
        if path in ('fixed','through'):
            pcm=pcm*gain
        pcm=np.pad(pcm.astype('<f4'),(pad,0))
        assert abs(pcm).max()<1.
        yield (path,pcm,nominal,t,mapped,target,gain,lead+pad/sr,ref_t,ref_c)


def capture(row,catalog,bank,exe,scratch):
    rows=[]
    z=catalog.get(row['id'])
    sr=row['rate']
    signals={}
    for path,pcm,nominal,t,mapped,target,gain,lead,rt,rc in prepare(bank,z,row):
        for mode,digest,trace,a in c.traces(exe,pcm,sr,row['ref']):
            x=a[:,0]/sr-lead
            prefix=path+'_'+mode
            if path not in ('dry','fixed'):
                ref='fixed' if path=='through' else 'dry'
                before=x<CURVES[path][0][0]
                np.testing.assert_array_equal(a[before],signals[ref+'_'+mode][before])
            signals[prefix]=a
            clock=np.interp(x,t,mapped)
            signals[path]=np.array([x,clock,np.interp(x,t,target),np.interp(x,t,gain),
                                      rec.interpolate(rt,rc,clock)])
            rows.append(dict(**row,path=path,mode=mode,nominal=nominal,
                             pcm_sha256=digest,stream_sha256=trace))
    np.savez_compressed(scratch/(row['id']+'.npz'),**signals)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','audio','core','scratch','out'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--workers',type=int,default=2)
    p.add_argument('--development-only',action='store_true')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    args.scratch.mkdir(exist_ok=True,parents=True)
    c.END=END
    catalog={z['id']:z for z in rec.read(args.audio/'catalog.csv')}
    roster=sources(args.audio)+synthetic()
    if args.development_only:
        roster=[r for r in roster if r['split']=='development']
    if args.check:
        roster=[roster[0],roster[-1]]
    rec.csv_write(args.out/'panel.csv',roster)
    runs=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=c.driver(args.app,args.core,Path(tmp))
        with ThreadPoolExecutor(args.workers) as pool:
            jobs=pool.map(lambda r:capture(r,catalog,args.audio,exe,args.scratch),roster)
            for i,part in enumerate(jobs):
                runs.extend(part)
                if (i+1)%4==0: print(i+1,len(roster),flush=True)
        meta=dict(core=rec.digest(args.core),driver=rec.digest(exe),numpy=np.__version__,
                  panel=rec.digest(Path(__file__)),composite=rec.digest(Path(c.__file__)),
                  recorded=rec.digest(Path(rec.__file__)),cases=len(runs))
    rec.csv_write(args.out/'inputs.csv',runs)
    (args.out/'identity.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__': main()
