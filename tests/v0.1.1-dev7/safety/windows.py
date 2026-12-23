"""Partition the historical reversal clocks without changing their support rules."""
from collections import defaultdict
import csv
from pathlib import Path
import sys
import numpy as np

from changed import c, read, save, D

def main(work, report):
    here = report/"reversals"
    patches = defaultdict(list)
    if (here/"frames.csv").exists():
        for r in read(here/"frames.csv"):
            k=tuple(r[x] for x in ("panel","id","mode","align","path","sign"))
            patches[k].append((int(r["frame"]), float(r["dev6"]), float(r["dev7"])))
    # Unchanged complete output digests make the dev7 native trajectory a
    # direct representation of dev6. Replace each difference with its exact
    # dev6 replay value. Require a fresh dual replay for every changed hash.
    if (here/"streams.csv").exists():
        expected={tuple(r[x] for x in ("set","id","mode","align","path","sign"))
                  for r in read(here/"streams.csv")}
        assert set(patches)==expected
    bins=defaultdict(list)
    trial_count=0
    for sub in ("","transfer","confirm","confirm/transfer"):
        folder=work/"dev7/reversals/new"/sub
        source=work/"dev7/reversals/old"/sub
        selected=defaultdict(list)
        for r in read(folder/"streams.csv"):
            if r["sign"]!="0":
                selected[r["id"]].append(r)
        for m in read(folder/"plan.csv"):
            name=m["id"]
            with np.load(folder/(name+".npz")) as observed,np.load(source/(name+".npz")) as ref:
                for r in selected[name]:
                    trial_count+=1
                    panel=sub or "base"
                    key=tuple(r[x] for x in ("id","mode","align","path","sign"))
                    i,mode,align,path,sign=key
                    t,b,move,where,spec=observed["_".join(key[1:])]
                    a=b.copy()
                    for frame,left,right in patches.get((panel,)+key, []):
                        assert abs(b[frame]-right)<1e-9
                        a[frame]=left
                    dry=ref[mode+"_"+align+("_notch_0" if path=="dip" else "_control_0")]
                    fixed=np.interp(where,dry[0],np.where(abs(dry[1])<=50,dry[1],np.nan),left=np.nan,right=np.nan)
                    stop=c.CURVES[path][0][-1]
                    knots=c.CURVES[path][0]
                    spans=[("approach",(t>=knots[0])&(t<knots[-2])),
                           ("final-leg",(t>=knots[-2])&(t<stop)),
                           ("0-50", (t>=stop)&(t<stop+.05)), ("50-100",(t>=stop+.05)&(t<stop+.1)),
                           ("100-250",(t>=stop+.1)&(t<stop+.25)), ("250+",t>=stop+.25)]
                    for ref_name,guide in [("fixed",fixed),("spectrum",spec)]:
                        left=np.abs(a-guide-move)
                        right=np.abs(b-guide-move)
                        v=np.isfinite(guide)&(abs(guide)<=50)
                        va=v&np.isfinite(a)&(abs(a-move)<=50)
                        vb=v&np.isfinite(b)&(abs(b-move)<=50)
                        data=np.column_stack((va,vb,left,right))
                        for span,watch in spans:
                            cut=data[watch]
                            for category,value in [("all","all"),("family",m["family"]),("mode",mode)]:
                                bins[ref_name,span,category,value].append(cut)
    assert trial_count==4956
    results=[]
    for (key,span,category,value),lines in sorted(bins.items()):
        va,vb,x,y=np.concatenate(lines).T
        both=(va==1)&(vb==1)
        a=x[both]
        b=y[both]
        assert len(a)>0
        results.append(dict(guide=key,span_ms=span,by=category,value=value,scheduled=len(va),
              used_dev6=int(va.sum()),used_dev7=int(vb.sum()),over5_dev6=sum(x[va==1]>5),
              over5_dev7=sum(y[vb==1]>5),paired=len(a),added5=sum((a<=5)&(b>5)),removed5=sum((a>5)&(b<=5)),
              mean_dev6=a.mean(),mean_dev7=b.mean(),closer=sum(b<a),farther=sum(b>a)))
    for label in ["dev6","dev7"]:
        early=[r for r in results if r["guide"]=="fixed" and r["by"]=="all" and r["span_ms"] in ("0-50","50-100")]
        for metric,field in [("early_bad","over5"),("early_pairs","used")]:
            check=next(r for r in read(here/"summary.csv") if r["by"]=="all" and r["metric"]==metric)
            assert sum(r[field+"_"+label] for r in early)==int(float(check[label]))
    save(here/"windows.csv",results)
    for r in results:
        if r["by"]=="all":
            print(r["guide"],r["span_ms"],r["paired"],r["over5_dev6"],r["over5_dev7"],r["closer"],r["farther"])


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
