#!/usr/bin/env python3
"""Report coverage-aware paired changes on the frozen recorded-motion panel."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

GROUPS=('mode','path','family','band')
KEYS=('id','mode','path')
END={'fine':.55,'medium':.52,'late':.79,'wide':.52,'reverse':.80}

def load(p):
    with p.open() as f:return list(csv.DictReader(f))

def numeric(r,k):
    return float(r[k]) if r[k] is not None and r[k]!='' else np.nan

def finite(x):
    return [v for v in x if np.isfinite(v)]

def percentile(vals,q=50):
    vals=finite(vals)
    return round(float(np.percentile(vals,q)),4) if vals else ''

def write(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def groups(rows):
    out=defaultdict(list)
    for r in rows:
        out['all','all'].append(r)
        for g in GROUPS:
            out[g,r[g]].append(r)
        out['mode/path',r['mode']+'/'+r['path']].append(r)
    return out

def describe(rows):
    summary=[]
    for (group,label),r in sorted(groups(rows).items()):
        result=dict(group=group,label=label,trials=len(r))
        for key in ('post_frames','post_missing','post_wrong','post_octave','post_double_octave',
                    'post_pair_eligible','post_valid_pairs','late_frames','late_pairs',
                    'settled_1c','independent_ref_frames'):
            result[key]=sum(int(z[key]) for z in r)
        result.update(midpoint_reported=sum(bool(z['midpoint_delay_ms']) for z in r),
                      late_error_reported=sum(bool(z['late_error_median_c']) for z in r),
                      late_error_median_c=percentile([numeric(z,'late_error_median_c') for z in r]),
                      late_error_p90_c=percentile([numeric(z,'late_error_median_c') for z in r],90),
                      midpoint_p50_ms=percentile([numeric(z,'midpoint_delay_ms') for z in r]),
                      midpoint_p90_ms=percentile([numeric(z,'midpoint_delay_ms') for z in r],90))
        summary.append(result)
    return summary

def frame_rows(p):
    with gzip.open(p/'frames.csv.gz','rt') as f:return list(csv.DictReader(f))

def frame_integrity(old,new):
    a,b=frame_rows(old),frame_rows(new)
    assert len(a)==len(b)
    counts=Counter()
    by_clip=Counter()
    def status(row):
        if row['warped_c']=='':
            return True,False,False,False
        e=abs(float(row['warped_c'])-float(row['source_reference_c'])-float(row['expected_c']))
        return False,e>50,abs(e-1200)<=60,abs(e-2400)<=60
    for x,y in zip(a,b):
        assert tuple(x[k] for k in (*KEYS,'sample'))==tuple(y[k] for k in (*KEYS,'sample'))
        for label,u,v in zip(('missing','wrong','octave','double_octave'),status(x),status(y)):
            counts[label+'_changed']+=int(u!=v)
        counts['pair_validity_changed']+=int(x['paired']!=y['paired'])
        counts['control_pitch_changed']+=int(x['control_mapped_c']!=y['control_mapped_c'])
        counts['warped_pitch_changed']+=int(x['warped_c']!=y['warped_c'])
        if x['warped_c']!=y['warped_c']:
            by_clip[x['id']]+=1
    return dict(frames=len(a),**counts,warped_pitch_changes_by_clip=dict(by_clip))

def compare(old,new):
    a,b=load(old/'trials.csv'),load(new/'trials.csv')
    assert len(a)==len(b), 'Trial counts differ'
    inputs=('id','mode','path','sr','pcm_sha256','post_frames','late_frames',
            'start_s','first_target_c','final_c','independent_ref_frames')
    for r,s in zip(a,b):
        assert tuple(r[x] for x in inputs)==tuple(s[x] for x in inputs),(r['id'],r['path'])
    oldf,newf=frame_rows(old),frame_rows(new)
    assert len(oldf)==len(newf)
    paired=defaultdict(list)
    for r,s in zip(oldf,newf):
        attrs=(*KEYS,'sample','t_s','source_t_s','expected_c','source_spectral_c','source_reference_c')
        assert tuple(r[k] for k in attrs)==tuple(s[k] for k in attrs)
        if float(r['t_s'])<min(END[r['path']]+.12,.97):continue
        if r['paired']=='1' and s['paired']=='1':
            def err(z):return abs(float(z['warped_c'])-float(z['control_mapped_c'])-float(z['expected_c']))
            paired[tuple(r[k] for k in KEYS)].append((err(r),err(s)))
    rows=[]
    for r,s in zip(a,b):
        id_=tuple(r[k] for k in KEYS)
        values=paired[id_]
        e0,e1=np.median(values,axis=0) if len(values)>=3 else (np.nan,np.nan)
        d={'id':r['id'],'family':r['family'],'band':r['band'],'mode':r['mode'],'path':r['path'],
           'sr':r['sr'],'post_frames':r['post_frames'],'late_frames':r['late_frames']}
        for k in ('post_missing','post_wrong','post_octave','post_double_octave','post_valid_pairs',
                  'late_pairs','settled_1c','midpoint_delay_ms','late_error_median_c'):
            d[k+'_old']=r[k]
            d[k+'_new']=s[k]
        d.update(common_late_pairs=len(values),
                 common_median_error_old=round(e0,5) if np.isfinite(e0) else '',
                 common_median_error_new=round(e1,5) if np.isfinite(e1) else '',
                 common_median_change_c=round(e1-e0,5) if np.isfinite(e0) else '')
        rows.append(d)
    summary=[]
    for (group,label),rs in sorted(groups(rows).items()):
        d=dict(group=group,label=label,trials=len(rs))
        for k in ('post_missing','post_wrong','post_octave','post_double_octave','post_valid_pairs','late_pairs','settled_1c'):
            oldv,newv=sum(int(r[k+'_old']) for r in rs),sum(int(r[k+'_new']) for r in rs)
            d.update({k+'_old':oldv,k+'_new':newv,k+'_delta':newv-oldv})
        d['midpoint_gains']=sum(not r['midpoint_delay_ms_old'] and bool(r['midpoint_delay_ms_new']) for r in rs)
        d['midpoint_losses']=sum(bool(r['midpoint_delay_ms_old']) and not r['midpoint_delay_ms_new'] for r in rs)
        midpoint=[numeric(r,'midpoint_delay_ms_new')-numeric(r,'midpoint_delay_ms_old') for r in rs]
        d.update(midpoint_paired_trials=len(finite(midpoint)),
                 midpoint_delta_p50_ms=percentile(midpoint),
                 midpoint_delta_p90_ms=percentile(midpoint,90))
        e0=[numeric(r,'common_median_error_old') for r in rs]
        e1=[numeric(r,'common_median_error_new') for r in rs]
        ds=[numeric(r,'common_median_change_c') for r in rs]
        d.update(common_late_pairs=sum(r['common_late_pairs'] for r in rs),
                 common_late_trials=len(finite(ds)),
                 common_late_error_p50_old_c=percentile(e0),common_late_error_p50_new_c=percentile(e1),
                 common_late_error_delta_p50_c=percentile(ds),common_late_error_delta_p90_c=percentile(ds,90),
                 common_late_error_0p5c_gains=sum(x<-.5 for x in ds),
                 common_late_error_0p5c_losses=sum(x>.5 for x in ds))
        summary.append(d)
    return summary,rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('candidate',type=Path,nargs='?')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.candidate:
        out=args.out or args.candidate
        out.mkdir(exist_ok=True,parents=True)
        summary,rows=compare(args.baseline,args.candidate)
        write(out/'paired-summary.csv',summary)
        write(out/'paired-trials.csv',rows)
        (out/'frame-integrity.json').write_text(json.dumps(frame_integrity(args.baseline,args.candidate),indent=2)+'\n')
        write(args.candidate/'summary.csv',describe(load(args.candidate/'trials.csv')))
        print(json.dumps(next(r for r in summary if r['group']=='all'),indent=2))
    else:
        out=args.out or args.baseline
        out.mkdir(exist_ok=True,parents=True)
        summary=describe(load(args.baseline/'trials.csv'))
        write(out/'summary.csv',summary)
        print(json.dumps(next(r for r in summary if r['group']=='all'),indent=2))
