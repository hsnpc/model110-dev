"""Pair candidate and v0.0.8 range replay results with unchanged input identity."""
import argparse
import csv
import json
from pathlib import Path
import sys

DEV=Path(__file__).resolve().parents[2]
V8=DEV/'validation/v008/range'
sys.path.insert(0,str(DEV/'tests/range8'))
sys.path.insert(0,str(DEV/'tests/range'))
# Explicit import avoids same-named comparison scripts.
import importlib.util
spec=importlib.util.spec_from_file_location('range_compare',DEV/'tests/range8/compare.py')
compare=importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)
from verify_run import check
from collections import Counter, defaultdict
import statistics
 

def outcome(track):
    wrong=bool(set(track)-set('+-'))
    if '+++' in track:return 'acquired_with_error' if wrong else 'clean'
    if '+' in track:return 'brief_with_error' if wrong else 'brief'
    return 'wrong_only' if wrong else 'silent'

def rename_version(field):
    if field.endswith('_7'):return field[:-2]+'_008'
    if field.endswith('_8'):return field[:-2]+'_009'
    return field

def rename_file(path):
    with path.open() as f:
        reader=csv.DictReader(f)
        fields=[rename_version(k) for k in reader.fieldnames]
        data=[{rename_version(k):v for k,v in r.items()} for r in reader]
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader();writer.writerows(data)

def additional_metrics(part,before,after,clips):
    old=compare.browser.trials(before)
    new=compare.browser.trials(after)
    assert old.keys()==new.keys()
    groups=defaultdict(list)
    for k,b in old.items():
        c=new[k]
        groups[('raw','all','all',b['mode'])].append((b,c))
        if part=='native' and not clips[b['id']]['review']:
            groups[('screened','all','all',b['mode'])].append((b,c))
            for label in ('family','instrument','band'):
                name=clips[b['id']][label]
                groups[('screened',label,name,b['mode'])].append((b,c))
    out=[]
    for (scope,category,name,mode),rows in sorted(groups.items()):
        row=dict(scope=scope,category=category,group=name,mode=mode,n=len(rows))
        for version,index in (('008',0),('009',1)):
            traces=[r[index]['track'] for r in rows]
            row['missing_frames_'+version]=sum(x.count('-') for x in traces)
            row['correct_frames_'+version]=sum(x.count('+') for x in traces)
            timings=[float(r[index]['first_hit_ms']) for r in rows if r[index]['first_hit_ms']]
            row['first_correct_p50_'+version]=round(statistics.median(timings),3) if timings else ''
            row['first_correct_p95_'+version]=round(statistics.quantiles(timings,n=20,method='inclusive')[-1],3) if len(timings)>=2 else ''
        row['exact_status_same']=sum(b['track']==c['track'] for b,c in rows)
        row['new_missing_frame']=sum(c['track'].count('-')>b['track'].count('-') for b,c in rows)
        row['reduced_missing_frames']=sum(c['track'].count('-')<b['track'].count('-') for b,c in rows)
        out.append(row)
    return out

def main(a):
    compare.BASE=V8
    clips=compare.browser.catalog(V8/'catalog.csv')
    assert clips==compare.browser.catalog(a.out/'range/catalog.csv')
    integrity=check(a.out/'range',a.audio)
    (a.out/'range/integrity.json').write_text(json.dumps(integrity,indent=2)+'\n')
    counts=Counter()
    for part in a.parts:
        compare.compute(a.out,part,clips)
        compare.write(a.out/(part+'-continuity.csv'),additional_metrics(part,V8/part,a.out/'range'/part,clips))
        summary=a.out/(part+'-changes.csv')
        rename_file(summary)
        pairs=a.out/'range'/part/'paired-runs.csv'
        rename_file(pairs)
        with pairs.open() as f:
            for r in csv.DictReader(f):
                if part=='native' and clips[r['id']]['review']: continue
                before,after=outcome(r['track_008']),outcome(r['track_009'])
                counts[part,r['mode'],before,after]+=1
    compare.write(a.out/'range/outcomes.csv',[
        dict(part=k[0],mode=k[1],before=k[2],after=k[3],trials=v)
        for k,v in sorted(counts.items())])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--audio',type=Path)
    p.add_argument('parts',nargs='*',default=['native','probes','controlled'])
    main(p.parse_args())
