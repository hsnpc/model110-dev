#!/usr/bin/env python3
"""Strict small-motion diagnostics on post-motion frame tables from run.py."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
from compare import load,frame_rows,write,groups,KEYS,END,percentile

def evaluate(p):
    trials=load(p/'trials.csv')
    frames=defaultdict(list)
    for r in frame_rows(p):
        frames[tuple(r[k] for k in KEYS)].append(r)
    result=[]
    for r in trials:
        rows=frames[tuple(r[k] for k in KEYS)]
        t=np.asarray([float(z['t_s']) for z in rows])
        c=np.asarray([float(z['expected_c']) for z in rows])
        d=np.asarray([float(z['warped_c'])-float(z['control_mapped_c']) if z['paired']=='1' else np.nan for z in rows])
        target=float(r['first_target_c'])
        final=float(r['final_c'])
        tol=min(1.,.25*abs(final))
        late=t>=min(END[r['path']]+.12,.97)
        reached=late&(abs(d-c)<=tol)
        ok=np.flatnonzero(reached[2:]&reached[1:-1]&reached[:-2])
        # The fine +/-0.5c cases must actually move within +/-0.125c, so
        # a frozen center cannot qualify as a successful fine settlement.
        crossing=(np.sign(target)*d>=abs(target)*.5)
        if r['path']=='reverse':crossing&=(t<=.58)
        hit=np.flatnonzero(crossing[2:]&crossing[1:-1]&crossing[:-2])
        first_end=.44 if r['path']=='reverse' else END[r['path']]
        result.append(dict(id=r['id'],family=r['family'],band=r['band'],mode=r['mode'],path=r['path'],
                           final_c=final,scaled_tolerance_c=tol,scaled_settled=int(len(ok)>0),
                           scaled_settle_delay_ms=round((t[ok[0]+2]-END[r['path']])*1000,2) if len(ok) else '',
                           three_frame_midpoint_delay_ms=round((t[hit[0]]-(first_end+float(r['start_s']))*.5)*1000,2) if len(hit) else ''))
    write(p/'response.csv',result)
    return result

def summarize(rows):
    result=[]
    for (g,k),r in sorted(groups(rows).items()):
        def sample(key):return [float(z[key]) for z in r if z[key]!='']
        mids=sample('three_frame_midpoint_delay_ms')
        settle=sample('scaled_settle_delay_ms')
        result.append(dict(group=g,label=k,trials=len(r),scaled_settled=len(settle),
                           scaled_settle_p50_ms=percentile(settle),
                           midpoint_3_frames=len(mids),midpoint_3_p50_ms=percentile(mids),
                           midpoint_3_p90_ms=percentile(mids,90)))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('candidate',type=Path,nargs='?')
    args=p.parse_args()
    a=evaluate(args.baseline)
    sa=summarize(a)
    write(args.baseline/'response-summary.csv',sa)
    if args.candidate:
        b=evaluate(args.candidate)
        sb=summarize(b)
        write(args.candidate/'response-summary.csv',sb)
        assert [tuple(r[k] for k in KEYS) for r in a]==[tuple(r[k] for k in KEYS) for r in b]
        rs=[]
        for (g,k),zs in sorted(groups(a).items()):
            ks=set(tuple(r[j] for j in KEYS) for r in zs)
            new=[r for r in b if tuple(r[j] for j in KEYS) in ks]
            gains=sum(not x['scaled_settled'] and y['scaled_settled'] for x,y in zip(zs,new))
            losses=sum(x['scaled_settled'] and not y['scaled_settled'] for x,y in zip(zs,new))
            old_cross=sum(x['three_frame_midpoint_delay_ms']!='' for x in zs)
            new_cross=sum(x['three_frame_midpoint_delay_ms']!='' for x in new)
            delays=[float(y['three_frame_midpoint_delay_ms'])-float(x['three_frame_midpoint_delay_ms'])
                    for x,y in zip(zs,new) if x['three_frame_midpoint_delay_ms']!='' and y['three_frame_midpoint_delay_ms']!='']
            rs.append(dict(group=g,label=k,trials=len(zs),scaled_settled_old=sum(x['scaled_settled'] for x in zs),
                           scaled_settled_new=sum(x['scaled_settled'] for x in new),scaled_settled_gains=gains,
                           scaled_settled_losses=losses,midpoint_3_old=old_cross,midpoint_3_new=new_cross,
                           common_midpoint_3=len(delays),midpoint_delta_p50_ms=percentile(delays),
                           midpoint_delta_p90_ms=percentile(delays,90)))
        write(args.candidate/'paired-response.csv',rs)
