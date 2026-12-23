"""Extend multi-hop windows to shifted ocarina and muted trumpet tests."""
from collections import defaultdict
from pathlib import Path
import sys

from reference import read, write
from recapture import TAGS, PAST
from span import LIMITS, WINDOWS, windows


def panels(root,baseline):
    builds=dict(PAST)
    if not baseline:
        builds['dev15']=root/'compact'
    for tag,archive in builds.items():
        runs=defaultdict(dict)
        for x in read(archive/'ocarina-frames.csv.gz'):
            assert int(x['tracked']) and x[tag+'_excursion']
            key=('ocarina','plk_oca_073_002',x['rate'],x['route'],x['mode'],x['align'],x['pad'])
            runs[key][int(x['sample'])]=float(x[tag+'_hz'])
        # Restore every valid center in the dev9 panel from the archived event deltas.
        for x in read(root/'muted/dev9/detail.csv'):
            key=('muted',x['id'],x['rate'],'direct',x['mode'],x['align'],x['pad'])
            runs[key][int(x['sample'])]=float(x['hz'])
        for x in read(archive/'muted-changes.csv'):
            key=('muted',x['id'],x['rate'],'direct',x['mode'],x['align'],x['pad'])
            sample=int(x['sample'])
            assert float(x['dev9_hz'])==runs[key][sample]
            runs[key][sample]=float(x[tag+'_hz'])
        assert len(runs)==1188
        yield tag,runs


def measure(root,baseline):
    counts=defaultdict(lambda: [0]*6)
    values={}
    tags=TAGS[:2] if baseline else TAGS
    for tag,panels_by_run in panels(root,baseline):
        for key,series in panels_by_run.items():
            study,clip,rate,route,mode,align,pad=key
            hop=1050 if rate=='44100'else 1144
            prior=None
            parts=[b'input']
            for sample,hz in sorted(series.items()):
                if prior is not None and sample!=prior+hop:
                    parts.append(b'0,0,0,0')
                parts.append(f'{sample},1,{hz:.17g},1'.encode())
                prior=sample
            for end,sizes in windows(b'\n'.join(parts)):
                for (kind,length),size in zip(WINDOWS,sizes,strict=True):
                    if size is None:continue
                    for axis,value in [('all','all'),('mode',mode),('rate',rate),('route',route),('id',clip)]:
                        stats=counts[study,axis,value,kind,length,tag]
                        stats[0]+=1
                        for j,t in enumerate(LIMITS,1):
                            stats[j]+=size>t
                    values.setdefault((key,int(end),kind,length),{})[tag]=size
    output=root if baseline else root/'compact'
    records=[]
    for study,axis,value,kind,length in sorted({key[:-1]for key in counts}):
        stats=[counts[study,axis,value,kind,length,tag]for tag in tags]
        assert len({r[0]for r in stats})==1
        for i,limit in enumerate(LIMITS,1):
            row=dict(study=study,axis=axis,value=value,kind=kind,hops=length,limit=limit,valid=stats[0][0])
            records.append(row|dict(zip(tags,[r[i]for r in stats])))
    write(output/('alignments-baseline.csv' if baseline else 'alignments.csv'),records)
    assert all(len(v)==len(tags)for v in values.values())
    if baseline:return
    feed=root/'alignments-baseline.csv'
    if not feed.exists():
        feed=PAST['dev14'].parents[1]/'v0.1.1-dev15/bank/alignments-baseline.csv'
    for r,q in zip(read(feed),records,strict=True):
        assert all(r[k]==str(q[k])for k in r)
    (output/feed.name).write_bytes(feed.read_bytes())
    names=['study','id','rate','route','mode','align','pad']
    rows=[]
    for (key,end,kind,length),sizes in values.items():
        if any(min(sizes.values())<=t<max(sizes.values())for t in LIMITS):
            rows.append(dict(zip(names,key))|dict(end_sample=end,kind=kind,hops=length)|sizes)
    write(output/'alignment-deltas.csv',rows,names+['end_sample','kind','hops',*tags])
    print('Alignment changes',len(rows),'of',len(values),'full valid windows',flush=True)


def report(root):
    measure(root,False)


if __name__=='__main__':
    measure(Path(sys.argv[1]),'--baseline' in sys.argv)
