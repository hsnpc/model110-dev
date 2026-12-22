"""Shift both acoustic and detector windows to distinguish robust effects from edge placement."""
from itertools import product
from pathlib import Path
import argparse
import numpy as np

from measure import DEFAULT, edge_motion, restore, p, read, save, pct
from source import analyze, evidence

SHIFTS = (-25, 0, 25)


def main(args):
    lines = {0:read(args.lines/'observations.csv')}
    if args.pcm:
        shifted = [dict(shift_ms=shift,**r) for shift in (-25,25)
                   for r in analyze(args.pcm/'2608.f32',shift)]
        save(args.out/'observations-shifted.csv',shifted)
    else:
        shifted = read(args.lines/'observations-shifted.csv')
    for shift in (-25,25):
        lines[shift] = [r for r in shifted if int(r['shift_ms'])==shift]
        assert len(lines[shift])==len(lines[0])
    streams = [v for k,v in restore(args.native,not args.candidate).items() if k[0]=='2608']
    assert len(streams)==27
    scenarios,results = [],[]
    for x,y in product(SHIFTS,repeat=2):
        signals = [r for r in lines[x] if r['edge']=='start']+[r for r in lines[y] if r['edge']=='end']
        data = evidence(signals,check_historical=y==0)[1]
        for spec in p.field.TURNS:
            k = spec['turn']
            rows = [edge_motion(t,a[:,2],spec,data[k],x,y) for t,a in streams]
            errors = [r['move_error_c'] for r in rows if r['paired']]
            scenarios.append(dict(turn=k,start_shift_ms=x,end_shift_ms=y,common_orders=data[k]['common_orders'],
                                  consensus=data[k]['consensus'],source_c=data[k]['acoustic_move_c'],
                                  native_available=sum(r['both'] for r in rows),paired=len(errors),
                                  within5=sum(r['within5'] for r in rows),median_error_c=pct(errors)))
    for spec in p.field.TURNS:
        k = spec['turn']
        items = [r for r in scenarios if r['turn']==k]
        ok = [r for r in items if r['consensus']]
        med = [r['median_error_c'] for r in ok if r['paired']]
        results.append(dict(turn=k,configs=len(items),source_consensus=len(ok),scorable=len(med),
                            min_native_pairs=min((r['paired'] for r in ok),default=''),
                            median_error_low_c=min(med,default=''),median_error_high_c=max(med,default=''),
                            beyond_5_negative=sum(q< -5 for q in med),beyond_5_positive=sum(q>5 for q in med),
                            inside_5=sum(abs(q)<=5 for q in med)))
    save(args.out/'shifts.csv',scenarios)
    save(args.out/'shift-summary.csv',results)


if __name__=='__main__':
    opt = argparse.ArgumentParser(description=__doc__)
    opt.add_argument('--native',type=Path,default=DEFAULT/'native')
    opt.add_argument('--out',type=Path,required=True)
    opt.add_argument('--lines',type=Path,default=DEFAULT)
    opt.add_argument('--candidate',action='store_true')
    opt.add_argument('--pcm',type=Path)
    args = opt.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    main(args)
