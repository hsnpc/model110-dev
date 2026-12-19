"""Rapid candidate screen on previously improved and high-risk direct recordings."""
import argparse
import csv
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import random
import sys
from concurrent.futures import ThreadPoolExecutor

DEV=Path(__file__).resolve().parents[2]
base=DEV/'validation/v008/range'
sys.path.insert(0,str(DEV/'tests/range'))
from run import batch, read, sha

def key(row):return row['case'],row['mode']
def held(trace):
    return int(any(float(h)>0 and len(list(g))>=3 for h,g in itertools.groupby(t for t in trace)))
def measure(row,trace):
    # Check correct note and octave categories at identical frame positions.
    bad=[float(t[3]) if t[1] not in '+-' else 0.0 for t in trace]
    return dict(stable=int(row['stable']),clean=int(row['clean']),
                any_wrong=int(row['any_wrong']),octave=int(row['octave']),no_output=int(row['no_output']),
                wrong_frames=sum(t[1] not in '+-' for t in trace),
                missing_frames=sum(t[1]=='-' for t in trace),held3=held(bad),track=row['track'])
def main(a):
    clips={r['id']:r for r in read(base/'catalog.csv')}
    pairs=[r for r in read(base/'native/paired-runs.csv') if not clips[r['id']]['review']]
    # Protect every acquisition added by v0.0.8, all old held errors removed and
    # all cases with observable new v0.0.8 errors. Add a deterministic draw
    # across all families with both clean and unresolved outcomes.
    required={r['case'] for r in pairs if
              r['stable_8']!=r['stable_7'] or r['held3_8']!=r['held3_7'] or r['oct3_8']!=r['oct3_7']}
    by_family={}
    for r in pairs:
        fam=clips[r['id']]['family']
        by_family.setdefault((fam,r['clean_8']),set()).add(r['case'])
    random.seed(9)
    for cases in by_family.values():
        required.update(random.sample(sorted(cases),min(len(cases),8)))
    plan=[p for p in read(base/'native.csv') if p['case'] in required]
    print(len(plan),'input cases',flush=True)
    before={key(r):r for r in read(base/'native/trials.csv') if r['case'] in required}
    ref={}
    with gzip.open(base/'native/frames.csv.gz','rt') as f:
        for k,g in itertools.groupby(csv.DictReader(f),key):
            if k[0] in required:
                rows=[(r['ms'],r['status'],r['hz'],r['target_hz']) for r in g]
                ref[k]=measure(before[k],rows)
    exe=a.build/'jobs'
    info=json.loads((a.build/'build.json').read_text())
    assert sha(exe)==info['binary_sha256']
    a.out.mkdir(parents=True,exist_ok=True)
    output=[]
    with ThreadPoolExecutor(a.jobs) as pool:
        groups=[plan[i:i+5] for i in range(0,len(plan),5)]
        for li in pool.map(lambda g:batch(g,clips,a.audio,exe),groups):
            for row,tr in li:
                b=ref[key(row)]
                c=measure(row,tr)
                result=dict(case=row['case'],mode=row['mode'],id=row['id'],family=clips[row['id']]['family'])
                for name in b:
                    result[name+'_008']=b[name];result[name+'_009']=c[name]
                output.append(result)
    with (a.out/'quick.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
    summary=dict(archive=info['core_sha256'],cases=len(plan),mode_trials=len(output))
    for mode in ('standard','strong'):
        rows=[r for r in output if r['mode']==mode]
        result=dict(n=len(rows))
        for metric in ('stable','clean','any_wrong','octave','no_output','wrong_frames','missing_frames','held3'):
            result[metric]=[sum(r[metric+'_'+v] for r in rows) for v in ('008','009')]
            result[metric+'_added']=sum(r[metric+'_008']<r[metric+'_009'] for r in rows)
            result[metric+'_removed']=sum(r[metric+'_008']>r[metric+'_009'] for r in rows)
        summary[mode]=result
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('audio','build','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--jobs',type=int,choices=(1,2),default=1)
    main(p.parse_args())
