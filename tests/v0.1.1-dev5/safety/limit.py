"""Sensitivity of beat step counts to an output-only partial conflict limit."""
import csv,sys
from pathlib import Path

def rows(p):
    with p.open() as f:return list(csv.DictReader(f))

def sensitivity(path):
    changes=rows(path/'deviations.csv')
    pairs=rows(path/'steps.csv')
    summary=[]
    for cap in (0,.50,.55,.60,.625,.65,.675,.70,.75,.80,.85,.90):
        delta={(r['index'],int(r['frame'])):max(-cap,min(cap,float(r['delta']))) for r in changes}
        for kind in ('all','fixed','moving'):
            group=[r for r in pairs if kind=='all' or (kind=='fixed')==(r['path']=='fixed')]
            def val(r,j):return delta.get((r['index'],int(r['frame'])+j),0)
            before=[abs(float(r['dev4'])-float(r['center'])) for r in group]
            after=[abs(float(r['dev4'])+val(r,0)-val(r,-1)-float(r['center'])) for r in group]
            summary.append(dict(limit=cap,group=kind,steps=len(before),sum_abs_dev4=sum(before),sum_abs_limited=sum(after),
                    peak=max(after),over1_dev4=sum(x>1 for x in before),over1_limited=sum(x>1 for x in after),
                    added1=sum(y>1>=x for x,y in zip(before,after)),removed1=sum(x>1>=y for x,y in zip(before,after)),
                    added5=sum(y>5>=x for x,y in zip(before,after)),removed5=sum(x>5>=y for x,y in zip(before,after))))
    with (path/'sensitivity.csv').open('w') as f:
        w=csv.DictWriter(f,summary[0],lineterminator='\n')
        w.writeheader()
        w.writerows(summary)
if __name__=='__main__':sensitivity(Path(sys.argv[1]))
