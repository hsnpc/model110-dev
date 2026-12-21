#!/usr/bin/env python3
"""Show exactly which recorded sources changed including individual delayed points."""
import argparse
from collections import Counter
import csv
import gzip
from pathlib import Path

from replay import check, ref, rows, intervals


def changed_frames(root):
    base=ref('recorded')
    new=root/'recorded'
    candidate=new/'frames.csv.gz'
    if not candidate.is_file():
        candidate=base/'frames.csv.gz'
    keys=('id','family','band','path','mode','sample','t_s','expected_c')
    columns=('warped_c','control_mapped_c','paired')
    changes=[]
    with gzip.open(base/'frames.csv.gz','rt',newline='') as left, gzip.open(candidate,'rt',newline='') as right:
        for a,b in zip(csv.DictReader(left),csv.DictReader(right),strict=True):
            check(all(a[k]==b[k] for k in keys),a['id'])
            for c in ('source_spectral_c','source_reference_c','source_t_s','sr'):
                check(a[c]==b[c],a['id'])
            if a==b:
                continue
            entry={k:a[k] for k in keys}
            for tag,r in zip(('v014','v015'),(a,b)):
                for k in columns:
                    entry[tag+'_'+k]=r[k]
                entry[tag+'_relative_abs_error_c']=(
                    round(abs(float(r['warped_c'])-float(r['control_mapped_c'])-float(r['expected_c'])),5)
                    if r['paired']=='1' else '')
            entry['common_error_delta_c']=(
                round(entry['v015_relative_abs_error_c']-entry['v014_relative_abs_error_c'],5)
                if a['paired']==b['paired']=='1' else '')
            changes.append(entry)
    return changes


def responses(root,changes):
    fields=('id','family','band','mode','path')
    counts=Counter(tuple(r[k] for k in fields) for r in changes)
    points=[]
    for a,b in zip(rows(ref('recorded')/'response.csv'),rows(root/'recorded/response.csv'),strict=True):
        key=tuple(a[k] for k in fields)
        check(key==tuple(b[k] for k in fields),a['id'])
        n=counts.pop(key,0)
        if not n:
            check(a==b,key)
            continue
        line={k:a[k]for k in fields}
        line.update(final_c=a['final_c'],changed_frames=n)
        for field in ('three_frame_midpoint_delay_ms','scaled_settled','scaled_settle_delay_ms'):
            line[field+'_14']=a[field]
            line[field+'_15']=b[field]
        points.append(line)
    check(not counts,'missing response')
    return points


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    frames=changed_frames(args.folder)
    points=responses(args.folder,frames)
    for fn,values in [('changed-frames.csv',frames),('changed-responses.csv',points)]:
        path=args.folder/'recorded'/fn
        if args.check:
            check((rows(path)if path.is_file()else [])==[
                {k:str(v)for k,v in r.items()}for r in values],fn)
        elif values:
            intervals.write(path,values)
        print(fn,len(values))
