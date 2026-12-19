"""Count physical strikes and tuning turns across nine correlated offsets."""
import argparse
import csv
import io
from collections import defaultdict
from pathlib import Path
from statistics import median


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def alignments(root):
    results = []
    delta = []
    for source,task,field,n in [('strikes','strike','strict',70),('motions','turn','timely',25)]:
        data = read(root/'field/primary'/(source+'.csv'))
        groups = defaultdict(lambda: defaultdict(list))
        for r in data:
            if task=='strike' and (int(r['repeat']) or not int(r['certain'])):
                continue
            key = r['idx'] if task=='strike' else r['turn']
            groups[r['mode']][key].append(r)
        assert len(groups)==4
        for mode,events in groups.items():
            assert len(events)==n
            counts = []
            by_offset = defaultdict(lambda:[0,0])
            for key,rows in events.items():
                assert sorted(int(r['pad']) for r in rows)==list(range(0,2049,256))
                pair = [[int(r[field+'_'+v]) for v in ('13','14')] for r in rows]
                a,b = map(sum,zip(*pair))
                counts.append((a,b))
                for r,values in zip(rows,pair):
                    by_offset[int(r['pad'])][0]+=values[0]
                    by_offset[int(r['pad'])][1]+=values[1]
                added = sum(y>x for x,y in pair)
                lost = sum(x>y for x,y in pair)
                if added or lost:
                    delta.append(dict(task=task,mode=mode,event=key,note=rows[0].get('note',''),
                                      second=rows[0]['onset_s' if task=='strike' else 'begin_s'],
                                      hits_13=a,hits_14=b,gains=added,losses=lost))
            summary = dict(task=task,mode=mode,events=n,improved=sum(b>a for a,b in counts),
                           worsened=sum(b<a for a,b in counts),equal=sum(a==b for a,b in counts))
            for i,v in enumerate(('13','14')):
                total = [ab[i] for ab in counts]
                padded = [ab[i] for ab in by_offset.values()]
                assert sum(total)==sum(padded)
                summary.update({k+'_'+v:x for k,x in dict(hits=sum(total),none=total.count(0),
                                some=sum(0<x<9 for x in total),all=total.count(9),worst=min(padded),
                                median=median(padded),best=max(padded)).items()})
            results.append(summary)
    return {'consistency.csv':results,'changed-events.csv':delta}


def run(root,write):
    for name,rows in alignments(root).items():
        buf = io.StringIO()
        w = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        path = root/name
        if write:
            path.write_text(buf.getvalue())
        else:
            assert path.read_text()==buf.getvalue(),name
        print('Verified',name,len(rows))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--write',action='store_true')
    args = p.parse_args()
    run(args.root,args.write)
