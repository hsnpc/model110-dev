"""Audit directly resolvable two-line evidence and paired differences from the published experiment."""
import csv
import gzip
import math
from collections import defaultdict
from pathlib import Path
import argparse


def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def table(path, rows):
    with path.open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def store(root):
    lines=[]
    for obs in ('base','stretch'):
        catalog={r['name']:r for r in load(root/obs/'trials.csv')}
        grouped=defaultdict(list)
        with gzip.open(root/obs/'frames.csv.gz','rt')as f:
            for r in csv.DictReader(f):
                grouped[r['name']].append(r)
        for name,t in catalog.items():
            if t['scene']!='open':
                continue
            row=dict(observer=obs,name=name,source=t['source'],group=t['group'])
            for period in ('initial','endpoint'):
                if period=='initial':
                    view=[z for z in grouped[name] if float(z['ms'])<float(t['start_ms'])]
                else:
                    view=grouped[name][-13:]
                n=sum(float(z['votes'])>=2 for z in view)
                usable=0
                scores=[]
                for hop in view:
                    yes=False
                    if hop['move_hz'] and hop['fixed_hz']:
                        a,b=sorted((float(hop['move_hz']),float(hop['fixed_hz'])))
                        if 1200*math.log2(b/a)>4:
                            usable+=1
                            if float(hop['votes'])>=2:
                                lo,hi=float(hop['lower_hz']),float(hop['upper_hz'])
                                yes=max(abs(1200*math.log2(lo/a)),abs(1200*math.log2(hi/b)))<=2
                    scores.append(yes)
                row[period+'_n']=len(view)
                row[period+'_pair']=n
                row[period+'_eligible']=usable
                row[period+'_match']=sum(scores)
                row[period+'_three']=int(any(all(scores[i:i+3]) for i in range(len(scores)-2)))
            row['pursuit_held']=t['endpoint']
            lines.append(row)
    table(root/'line-evidence.csv',lines)
    for obs in ('base','stretch'):
        for source in ('legacy','stress','holdout','recorded'):
            data=[r for r in lines if r['source']==source and r['observer']==obs]
            print(obs,source,len(data),*[sum(r[k]>=n for r in data)for k,n in
                  [('initial_pair',3),('initial_eligible',3),('initial_three',1),('endpoint_eligible',10),('endpoint_three',1)]])
    if not (root/'v017/trials.csv').exists():
        return
    by_version=[{(r['name'],r['mode']):r for r in load(root/v/'trials.csv') if r['version']=='native'} for v in ('v016','v017')]
    assert by_version[0].keys()==by_version[1].keys()
    summary=[]
    for key in sorted(set((r['source'],r['scene'],r['mode'])for r in by_version[0].values())):
        keys=[k for k,r in by_version[0].items() if (r['source'],r['scene'],r['mode'])==key]
        rows=[[v[k]for k in keys] for v in by_version]
        report=dict(source=key[0],scene=key[1],mode=key[2],n=len(keys),
                    changed_streams=sum(u['stream_sha256']!=v['stream_sha256']for u,v in zip(*rows)))
        for name in ['held_correct','blank','outside5','last_wrong','last_correct']:
            vals=[[int(r[name]or 0)for r in panel]for panel in rows]
            report[name+'_16']=sum(vals[0])
            report[name+'_17']=sum(vals[1])
            report[name+'_higher']=sum(a<b for a,b in zip(*vals))
            report[name+'_lower']=sum(a>b for a,b in zip(*vals))
        summary.append(report)
    table(root/'native-comparison.csv',summary)
    snapshots=[]
    for tag in ['v016','v017']:
        with gzip.open(root/tag/'frames.csv.gz','rt') as f:
            snapshots.append(list(csv.DictReader(f)))
    different=[]
    count=len(snapshots[0])
    for a,b in zip(*snapshots,strict=True):
        assert all(a[k]==b[k]for k in ('name','mode','ms'))
        if a['native_hz']==b['native_hz']:
            continue
        old,new=float(a['native_hz']),float(b['native_hz'])
        delta=1200*math.log2(new/old)if old and new else None
        different.append(dict(name=a['name'],mode=a['mode'],ms=a['ms'],hz_16=old,hz_17=new,
                              cents=''if delta is None else round(delta,6)))
    with (root/'native-pitch-changes.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames='name mode ms hz_16 hz_17 cents'.split())
        wr.writeheader()
        wr.writerows(different)
    print(len(different),'changed readings of',count)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    store(cli.parse_args().root)
