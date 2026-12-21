"""Move one string while another rings at a stable physical frequency."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import numpy as np

from composite import driver, traces, rec, num, MODES

LEAD = .5
END = 2.6
START = .9
TIME = .35


def jobs():
    for midi in (29, 40, 50, 64, 81, 90):
        for sr, ref, cents in ((48000, 390, -27.5), (44100, 442, 49.9), (48000, 490, 31.2)):
            f = ref*2**((midi-69)/12+cents/1200)
            for ratio in (.48, .88):
                # More exposed and more balanced pairs. Keep low beat rates playable.
                spacing = min(2.47, f*(2**(24/1200)-1))
                for path, delta in [('still',0.),('open',12.),('close',-1200*np.log2(1+spacing/f))]:
                    yield dict(midi=midi,rate=sr,ref=ref,offset_c=cents,path=path,stationary_hz=f,
                               initial_hz=f+spacing,move_c=delta,quiet_ratio=ratio)


def render(job):
    sr = job['rate']
    f, g = job['stationary_hz'], job['initial_hz']
    t = np.arange(round(sr*END))/sr
    moving = g*np.exp2(np.interp(t,[START,START+TIME],[0,job['move_c']])/1200)
    first = 2*np.pi*f*t
    second = np.r_[0.,np.cumsum(np.pi*(moving[:-1]+moving[1:])/sr)]
    # Set the first-order phase difference to pi at the start of travel.
    second += np.pi-2*np.pi*(g-f)*START
    quiet = job['quiet_ratio']
    y = np.zeros_like(t)
    for k in (1,2,3,4,5,6):
        envelope = .16/k**1.2*(1-np.exp(-t/.008))*10**(-(15+3*k)*t/(20*END))
        y += envelope*(np.sin(k*second+.17*k)+quiet*np.sin(k*first+.17*k+.26*(k-1)))
    envelope = np.sqrt(1+quiet**2+2*quiet*np.cos(second-first))/(1+quiet)
    assert envelope[round(sr*START)] <= .36
    assert max(abs(y)) < 1
    return np.pad(y,(round(sr*LEAD),0)).astype('<f4'),t,moving,envelope


def summarize(row,t, measured, g, amp):
    f = row['stationary_hz']
    low = np.minimum(f,g)
    high = np.maximum(f,g)
    voiced = measured > 0
    beyond = np.maximum(0,1200*np.log2(np.maximum(measured/high,low/np.maximum(.001,measured))))
    target = 1200*np.log2(np.maximum(measured,.001)/g)
    late = t >= START + TIME + .20
    valley = (amp <= .40) & (t >= .60)
    after = t >= START
    close = (abs(target)<=1.) & voiced
    # A fixed source already occupies the destination in a closing trial.
    # Crossing is only interpretable for opening pairs with a previous upper lock.
    old = (t>=START-.18)&(t<START)
    old_ok = rec.first3(old & close) is not None
    cross = None
    valid = row['path']=='open' and old_ok
    if valid:
        cross = rec.first3(after & (abs(target)<50.) &
                           (measured>=row['initial_hz']*2**(row['move_c']/2400)))
    return dict(held_upper=int(old_ok),opening_eligible=int(valid),
                cross_ms=num((t[cross]-START-TIME/2)*1000) if cross is not None else '',
                inside_late=int(rec.first3(late & voiced & (beyond<=1.)) is not None),
                upper_late=int(rec.first3(late & close) is not None),
                late_n=sum(late), late_outside=sum(late & voiced & (beyond>.5)),
                late_blank=sum(late & ~voiced), valley_n=sum(valley),
                valley_blank=sum(valley & ~voiced), valley_outside=sum(valley & voiced & (beyond>.5)),
                valley_max_c=num(np.max(beyond[valley & voiced])) if any(valley & voiced) else '')


def run(args,exe):
    rows = []
    originals = {}
    with gzip.open(args.out/'hops.csv.gz','wt',newline='') as sink:
        w = csv.writer(sink)
        w.writerow('job mode ms fixed_hz movable_hz measured_hz envelope'.split())
        for index,row in enumerate(jobs()):
            pcm,t0,g0,amp0 = render(row)
            for mode,pcm_hash,digest,trace in traces(exe,pcm,row['rate'],row['ref']):
                t = trace[:,0]/row['rate']-LEAD
                if row['path']=='still':
                    originals[mode] = trace
                else:
                    np.testing.assert_array_equal(trace[t<START],originals[mode][t<START])
                g = np.interp(t,t0,g0)
                amp = np.interp(t,t0,amp0)
                summary = summarize(row,t,trace[:,2],g,amp)
                rows.append(dict(job=index,mode=mode,**row,pcm_sha256=pcm_hash,
                                 stream_sha256=digest,**summary))
                for k in np.flatnonzero(t>=0):
                    w.writerow([index,mode,*map(num,(t[k]*1000,row['stationary_hz'],g[k],trace[k,2],amp[k]))])
    assert len(rows)==324
    rec.csv_write(args.out/'trials.csv',rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','out'):
        p.add_argument('--'+k, type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = driver(args.app,args.core,Path(tmp))
        run(args, exe)
        meta = dict(core=rec.digest(args.core),probe=rec.digest(exe),source=rec.digest(Path(__file__)),
                    composite=rec.digest(Path(__file__).with_name('composite.py')),numpy=np.__version__)
        (args.out/'identity.json').write_text(json.dumps(meta,indent=2)+'\n')
