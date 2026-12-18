#!/usr/bin/env python3
"""Fine-turn first-ring phase direction and publication delay. Excludes two-line spectra."""
import csv
import gzip
import math
import itertools
import argparse
from score import write,first_run
from dynamics import KEYS
from pathlib import Path


def first_ring(rows):
    k={name:rows[0][name] for name in ('key','scene','motion','sr','ref','mode')}
    hz=int(k['ref'])*2**((KEYS[k['key']]-69)/12)
    pairs=[]
    prev=None
    for r in rows:
        t=float(r['ms'])
        if t<600:
            prev=r
            continue
        value=None
        if r['phase_error_rad'] and abs(float(r['target_c']))<1e-4:
            angle=float(r['phase_rad'])-float(prev['phase_rad'])
            phase_hz=math.remainder(angle,math.tau)/(math.tau*(t-float(prev['ms']))/1000)
            if hz+phase_hz>0:
                value=1200*math.log2((hz+phase_hz)/hz)
        pairs.append(dict(ms=t,phase_c=value,ref=float(r['reference_c']),
                          pitch_c=float(r['measured_c']) if r['measured_c'] else None))
        prev=r
    # Both components traverse the same physical zero at t=1550 ms in 'fine'.
    out=dict(k,total=len(pairs),valid=sum(p['phase_c'] is not None for p in pairs))
    for field in ('pitch_c','phase_c'):
        if k['motion']=='fine':
            considered=[p for p in pairs if p['ms']>=950]
            stop=first_run(considered,lambda p:p[field] is not None and 0 < p[field] < 50)
            out[field+'_positive3_ms']=round(stop-1550,4) if stop is not None else None
            usable=[p for p in pairs if p[field] is not None and abs(p['ref'])>=.5]
            out[field+'_offzero_n']=len(usable)
            out[field+'_opposite_n']=sum(p[field]*p['ref']<0 and abs(p[field])>=.1 for p in usable)
        else:
            out[field+'_positive3_ms']=out[field+'_offzero_n']=out[field+'_opposite_n']=None
        out[field+'_peak_abs_err']=round(max((abs(p[field]-p['ref']) for p in pairs
                                        if p[field] is not None),default=float('nan')),6)
        if math.isnan(out[field+'_peak_abs_err']):
            out[field+'_peak_abs_err']=None
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',type=Path,required=True)
    d=ap.parse_args().run
    groups=[]
    with gzip.open(d/'frames.csv.gz','rt') as f:
        for _,rs in itertools.groupby(csv.DictReader(f),lambda r:tuple(r[x] for x in
                ('key','scene','motion','sr','ref','mode'))):
            rows=list(rs)
            if rows[0]['scene']!='strings' and rows[0]['motion'] in ('fine','still'):
                groups.append(first_ring(rows))
    write(d/'phase.csv',groups)


if __name__=='__main__':
    main()
