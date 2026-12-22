"""Audit screen entrants and check losses carried over from the v015 comparison."""
from report17 import *


def main():
    old = [r for r in read(ref/'queue.csv') if r['version']=='16']
    new = [r for r in read(out/'screen17.csv') if supported(r)]
    all_rows = {trial(r): r for mat in matrix for r in native(mat)}
    assert len(old)==300
    old_keys = {trial(r) for r in old}
    new_keys = {trial(r) for r in new}
    changes=[]
    for key in sorted(old_keys | new_keys):
        before = [r for r in old if trial(r)==key]
        after = [r for r in new if trial(r)==key]
        def intervals(gaps):
            return ' '.join(f"{r['start_ms']}-{r['end_ms']}" for r in gaps)
        if intervals(before)==intervals(after):
            continue
        r = all_rows[key]
        change = {k:r[k] for k in ('id','note','family','rate','route','mode')}
        a,b=track(r,'16'),track(r,'17')
        change.update(action='enter' if not before else 'exit' if not after else 'change',
                      intervals16=intervals(before),intervals17=intervals(after),
                      hops16=sum(int(q['hops'])for q in before),hops17=sum(int(q['hops'])for q in after),
                      base=a,revised=b,new_blank=sum(x!='-'and y=='-'for x,y in zip(a,b)),
                      new_off=sum(x in '+-'and y not in '+-'for x,y in zip(a,b)))
        changes.append(change)
    write(out/'rescreen-changes.csv',changes)
    rows=[]
    for r in all_rows.values():
        if not primary(r):continue
        prior = [i for i,(x,y) in enumerate(zip(r['late15'],r['late16'],strict=True)) if x=='+' and y!='+']
        if not prior:continue
        q = {k:r[k] for k in ('id','note','family','rate','route','mode','late15','late16','late17')}
        q.update(lost=len(prior),restored=sum(r['late17'][i]=='+'for i in prior))
        rows.append(q)
    assert sum(r['lost']for r in rows)==41
    write(out/'prior-losses.csv',rows)
    print('screen',collections.Counter(r['action']for r in changes))
    print('prior restored',sum(q['restored']for q in rows))
if __name__=='__main__':main()
