"""Recalculate legacy recorded-audio and late-window comparisons against v0.0.8."""
import argparse
import csv
from pathlib import Path
import sys
import importlib.util

DEV=Path(__file__).resolve().parents[2]
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod
legacy=load(DEV/'tests/range8/legacy.py','recordings')
decay=load(DEV/'tests/release/decay.py','late_window')
def rename(field):
    return field[:-2]+'_008' if field.endswith('_7') else field[:-2]+'_009' if field.endswith('_8') else field

def report(a):
    root=a.out/'real'
    legacy.BASE=DEV/'validation/v008/real'
    records=[{rename(k):v for k,v in r.items()} for part in ('trials','alignment','handoff') for r in legacy.grouped(root,part)]
    decay.write(root/'changes.csv',records)
    # Reuse the exact original input screen and v0.0.8 observations.
    reference=legacy.BASE
    excluded={r['id'] for r in decay.read(reference/'review.csv')}
    clips={r['id'] for r in decay.read(DEV/'validation/real/clips.csv') if float(r['available_ms'])>=1000}-excluded
    old,new=decay.results(reference,clips),decay.results(root,clips)
    assert old.keys()==new.keys() and len(old)==8*len(clips)
    from collections import defaultdict
    groups=defaultdict(list);rows=[]
    for k in sorted(old):
        assert [r[0] for r in old[k]]==[r[0] for r in new[k]]
        row=dict(zip(('stage','rate','mode','id'),k),frames=len(old[k]))
        for tag,data in [('v008',old),('v009',new)]:
            seq=[r[1] for r in data[k]]
            assert set(seq)<=set(decay.CODES)
            row.update({tag+'_correct':seq.count('correct'),tag+'_missing':seq.count('missing'),
                        tag+'_wrong':len(seq)-seq.count('correct')-seq.count('missing'),
                        tag+'_octave':sum(v in decay.CODES[2:6] for v in seq),
                        tag+'_all_correct':int(len(seq)==seq.count('correct'))})
            row[tag+'_any_wrong']=int(bool(row[tag+'_wrong']))
            row[tag+'_any_octave']=int(bool(row[tag+'_octave']))
        rows.append(row);groups[k[:3]].append(row)
    totals=[]
    for k,group in groups.items():
        rec=dict(stage=k[0],rate=k[1],mode=k[2],clips=len(group))
        for f in list(group[0])[4:]:
            rec[f]=sum(r[f] for r in group)
        totals.append(rec)
    decay.write(root/'decay-trials.csv',rows)
    decay.write(root/'decay.csv',totals)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    report(p.parse_args())
