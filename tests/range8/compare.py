#!/usr/bin/env python3
"""Paired v0.0.7 and v0.0.8 range checks using native target identities."""
import argparse
from collections import defaultdict
import csv
import gzip
import itertools
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'range'))
import compare_browser as browser

BASE = HERE.parents[1] / 'validation/v007/range'

def write(path, records):
    with path.open('w', encoding='utf-8', newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)

def key(row):
    return row['case'], row['mode']

def longest(values):
    return max((len(list(seq)) for value, seq in itertools.groupby(values) if value), default=0)

def measured(path):
    rows = browser.trials(path)
    seen = set()
    with gzip.open(path / 'frames.csv.gz','rt') as stream:
        for k, frames in itertools.groupby(csv.DictReader(stream),key):
            box = list(frames)
            r = rows[k]
            assert k not in seen and ''.join(f['status'] for f in box) == r['track']
            seen.add(k)
            wrong = [f['status'] not in '+-' for f in box]
            late = [float(f['ms'])>=200 for f in box]
            held = [float(f['target_hz']) if w else 0. for w,f in zip(wrong,box)]
            r.update(bad3=int(longest(wrong)>=3), held3=int(longest(held)>=3),
                     late_bad3=int(longest(w and l for w,l in zip(wrong,late))>=3),
                     late_held3=int(longest(t if l else 0. for t,l in zip(held,late))>=3),
                     oct3=int(longest(f['status'] if f['status'] in 'dDuU' else '' for f in box)>=3),
                     wrong_frames=sum(wrong), octave_frames=sum(c in 'dDuU' for c in r['track']),
                     late_bad_frames=sum(l and w for w,l in zip(wrong,late)),
                     frame_ms=[f['ms'] for f in box])
            assert r['late_held3']<=r['held3']<=r['bad3']
    assert seen==rows.keys()
    return rows

def groups(part, clips, b):
    yield 'raw','all','all'
    if part=='native':
        c=clips[b['id']]
        if not c['review']:
            yield 'screened','all','all'
            for name in ('family','instrument','band','source'):
                yield 'screened',name,c[name]
            yield 'screened','family_band',c['family']+'/'+c['band']
    elif part=='probes':
        yield 'raw','condition',b['suite']
        if b['suite'] not in ('random','tail'):
            yield 'raw',b['suite'],b['a4']+'/'+b['shift']
    else:
        yield 'raw','lock',b['lock']

def compute(out,part,clips):
    old=measured(BASE/part)
    new=measured(out/'range'/part)
    assert old.keys()==new.keys()
    grouped=defaultdict(list)
    field_names='stable no_output wrong_only any_wrong octave clean late_full bad3 held3 late_bad3 late_held3 oct3'.split()
    for k,b in old.items():
        a=new[k]
        assert b['frame_ms']==a['frame_ms']
        assert all(b[f]==a[f] for f in browser.INPUT_FIELDS)
        for group in groups(part,clips,b):
            grouped[(*group,b['mode'])].append((b,a))
    stats=[]
    for (scope,category,name,mode),pairs in sorted(grouped.items()):
        row=dict(scope=scope,category=category,group=name,mode=mode,n=len(pairs))
        for f in field_names:
            d=[(int(b[f]),int(a[f])) for b,a in pairs]
            row[f+'_7']=sum(x for x,y in d)
            row[f+'_8']=sum(y for x,y in d)
            row[f+'_added']=sum(x<y for x,y in d)
            row[f+'_removed']=sum(x>y for x,y in d)
        for f in ('wrong_frames','octave_frames','late_bad_frames'):
            row[f+'_7']=sum(b[f] for b,a in pairs)
            row[f+'_8']=sum(a[f] for b,a in pairs)
        dt=[float(a['first_hit_ms'])-float(b['first_hit_ms']) for b,a in pairs if b['stable']==a['stable']=='1']
        row.update(both=len(dt),delta_p50_ms=round(statistics.median(dt),3) if dt else '',
                   faster40=sum(x<=-40 for x in dt),slower40=sum(x>=40 for x in dt),
                   clean_recovery=sum(b['clean']=='0' and a['clean']=='1' for b,a in pairs),
                   held_to_silent=sum(b['held3'] and a['no_output']=='1' for b,a in pairs),
                   held_to_clean=sum(b['held3'] and a['clean']=='1' for b,a in pairs))
        if category=='all':
            print(part,scope,mode,len(pairs),' '.join(f"{f} {row[f+'_7']} -> {row[f+'_8']}" for f in
                  ('stable','clean','no_output','any_wrong','octave','bad3','held3','late_held3')))
        stats.append(row)
    write(out/(part+'-changes.csv'),stats)
    details=[]
    for k,b in old.items():
        a=new[k]
        row={f:b[f] for f in ('case','mode','id','suite','note','instrument')}
        for f in ('stable','clean','no_output','bad3','held3','late_bad3','late_held3','oct3','track'):
            row[f+'_7']=b[f]
            row[f+'_8']=a[f]
        details.append(row)
    write(out/'range'/part/'paired-runs.csv',details)
    if part=='controlled':
        return []
    cases=list(browser.paired(BASE/part,out/'range'/part,clips))
    for case in cases:
        for mode in browser.MODES:
            for target,source in zip(case[mode], (old,new)):
                target['held']=source[case['case'],mode]['held3']
    return cases

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path, required=True)
    p.add_argument('parts',nargs='*',default=['native','probes','controlled'])
    a=p.parse_args()
    clips=browser.catalog(BASE/'catalog.csv')
    assert clips==browser.catalog(a.out/'range/catalog.csv')
    cases=[]
    for part in a.parts:
        cases.extend(compute(a.out,part,clips))
    if set(a.parts)>={'native','probes'}:
        assert len(cases)==8499 and len({r['case'] for r in cases})==8499
        payload=json.dumps([clips,cases],separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
        tpl=HERE.joinpath('compare.html').read_text(encoding='utf-8')
        marker='/*DATA*/[{},[]]'
        assert tpl.count(marker)==1
        (a.out/'index.html').write_text(tpl.replace(marker,payload),encoding='utf-8')

if __name__=='__main__':
    main()
