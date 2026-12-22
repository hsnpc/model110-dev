"""Check whether the comparator, endpoint persistence or delayed corrections explain AM gains."""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from review import BASE, DEV, LABELS, eligibility, hops, read, save


def analyse(out):
    catalog={r["id"]:float(r["ref_delta_c"]) for r in read(DEV/"validation/range/catalog.csv")}
    data=[hops(root/"composite-hops.csv.gz",("ts_cue_s","guide_c","fixed_c","measured_c"),
               ("id","profile","path")) for root in (BASE,out)]
    detail=[]
    for r in read(out/"composite-trials.csv"):
        if r["path"] not in eligibility.START_STOP:
            continue
        key=r["id"],r["mode"],r["path"]
        (t,c,control,x),(_,_,current,y)=(d[key] for d in data)
        amp=float(r["change_c"])
        sign=np.sign(amp)
        tol=min(1.,.25*abs(amp))
        ref=catalog[key[0]]
        start,end=eligibility.START_STOP[key[-1]]
        active=t>=start
        late=t>=end+.1
        valid=(abs(control-ref)<=50)&(abs(x-c-ref)<=50)&(abs(y-c-ref)<=50)
        paired=valid&active
        neighbors=paired[1:]&paired[:-1]
        for v,a in zip(LABELS,(x,y)):
            difference=a-control
            ok=abs(difference-c)<=tol
            score=late&valid&ok
            endpoint=valid[-3:]&ok[-3:]
            last=np.flatnonzero(late&valid)
            tail3=len(last)>=3 and last[-1]-last[-3]==2 and last[-1]>=len(t)-2
            residual=a-control-c
            detail.append(dict(version=v,id=key[0],mode=key[1],path=key[2],family=r["family"],
                               control_changes=int(not np.array_equal(control,current,equal_nan=True)),
                               cross=int(eligibility.run(paired&(sign*difference>=abs(amp)*.5))),
                               settle=int(eligibility.run(score)),last3=int(all(endpoint)),
                               end3_valid=int(all(valid[-3:])),hit_end=int(score[-1]),
                               tail3_valid=int(tail3),tail3=int(tail3 and all(ok[last[-3:]])),all_n=int(sum(late)),valid_n=int(sum(late&valid)),
                               good_n=int(sum(score)),pairs=int(sum(neighbors)),
                               jumps5=int(sum(neighbors&(abs(np.diff(residual))>5))),
                               backward5=int(sum(neighbors&(sign*np.diff(difference)<-5)))))
    assert len(detail)==1152
    save(out/"common-control-trials.csv",detail)
    groups=defaultdict(list)
    for r in detail:
        for group,label in (("all","all"),("path",r["path"]),("mode",r["mode"])):
            groups[group,label,r["version"]].append(r)
    summary=[]
    for (group,label,v),rows in sorted(groups.items()):
        summary.append(dict(group=group,level=label,version=v,n=len(rows),
                            **{k:sum(r[k] for r in rows) for k in list(rows[0])[5:]}))
    save(out/"common-control-summary.csv",summary)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    analyse(p.parse_args().out)
