"""Pair all trials by generator key and mode. Compare identically timed frames."""
from pathlib import Path
import csv, argparse, json, hashlib
import numpy as np

def load(path):
    with path.open() as f:
        rows=list(csv.DictReader(f))
    records={(r['key'],r['mode']):r for r in rows}
    assert len(records)==len(rows)==64
    return records

def total(group):
    errors=[abs(float(x)) for r in group for tag,x in zip(r['track'],r['error_c'].split(),strict=True) if tag=='R']
    cols=['frames','root_frames','third_frames','other_wrong','missing','high_entries','high_returns',
          'dip_frames','dip_high','dip_missing','dip_wrong','over5','over10','settled_over10','within5','within10']
    return dict(cases=len(group),**{k:sum(int(r[k]) for r in group) for k in cols},
                any_high=sum('H' in r['track'] for r in group),
                high_run3=sum('HHH' in r['track'] for r in group),
                any_wrong=sum('H' in r['track'] or 'X' in r['track'] for r in group),
                p95_c=round(float(np.percentile(errors,95)),4),max_c=max(errors))

def compare(old,new):
    assert old.keys()==new.keys()
    for key,x in old.items():
        assert x['sha256']==new[key]['sha256']
    out={}
    for name,turn in [('stationary','0'),('turn','1')]:
        paired=[(x,new[k]) for k,x in old.items() if x['turn']==turn]
        diff=[x['key']+'-'+x['mode'] for x,y in paired if x!=y]
        transitions={}
        changes=[]
        for x,y in paired:
            for a,b,ea,eb in zip(x['track'],y['track'],x['error_c'].split(),y['error_c'].split(),strict=True):
                if a!=b:transitions[a+'>'+b]=transitions.get(a+'>'+b,0)+1
                if a==b=='R':changes.append(abs(float(ea)-float(eb)))
        out[name]=dict(v009=total([x for x,y in paired]),candidate=total([y for x,y in paired]),
                       different=diff,frame_changes=transitions,shared_root_max_delta_c=max(changes))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('old',type=Path)
    p.add_argument('new',type=Path)
    a=p.parse_args()
    data=compare(load(a.old),load(a.new))
    data['csv_sha256']=[hashlib.sha256(path.read_bytes()).hexdigest() for path in (a.old,a.new)]
    print(json.dumps(data,indent=2))
