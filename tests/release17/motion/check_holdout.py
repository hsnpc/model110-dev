"""Report complementary timing, endpoint occupancy and ring checks for the new sweeps."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path

import numpy as np

from review import read, save, LABELS
from holdout import rec, LEAD


def inspect(r, a):
    sr, base, beat = (float(r[k]) for k in ("rate","base_hz","rate_hz"))
    move = float(r["step_c"]) if r["path"] in ("dry","am") else 0.
    pair = r["path"]=="pair"
    start, stop = .54, .54 + float(r["duration_ms"])*.001
    t = a[:,0]/sr-LEAD
    guide = np.interp(t, [start,stop],[0,move])
    low = guide
    high = guide+1200*np.log2((base+beat)/base) if pair else guide
    output = rec.as_cents(a,base)
    valid = np.isfinite(output)
    err = np.maximum(0.,np.maximum(output-high,low-output))
    near = valid & (err<=50)
    late = t>=stop+.10
    tol = min(1.,abs(move)*.25) if move else 1.
    half = rec.first3((t>=start)&near&(output*np.sign(move)>=abs(move)*.5)) if move else None
    hit = rec.first3((t>=stop)&(err<=tol)) if move else None
    settled = late&(err<=tol)
    stats = dict(cross_ms=round(1000*(t[half]-(start+stop)/2),3) if half is not None else "",
                 hit3_ms=round(1000*(t[hit+2]-stop),3) if hit is not None else "",
                 endpoint=int(sum(settled)>=.75*sum(late)), samples=sum(late),
                 valid=sum(late&valid), blank=sum(late&~valid), wrong=sum(late&valid&~near),
                 on_target=sum(settled), over5=sum(late&(err>5)),
                 error_total=round(sum(err[valid&late]),6),
                 outside_ms=round(1000*np.median(np.diff(t))*sum(late&~settled),3),
                 reversed=sum(late&(output*np.sign(move)<-tol)),
                 overshoot=sum(late&((output-guide)*np.sign(move)>tol)))
    # A mixture has no unique target phase. Limit directional and residual
    # phase scoring to known single lines and consecutive, same-target samples.
    rings = []
    if not pair:
        sample = np.arange(round((stop+.60)*sr)+1)/sr
        f = base*np.exp2(np.interp(sample,[start,stop],[0,move])/1200)
        integral = np.r_[0.,np.cumsum((f[:-1]+f[1:])/(2*sr))]
        position = integral[np.clip(np.rint(t*sr).astype(int),0,len(integral)-1)]
        target = a[:,3]
        with np.errstate(divide="ignore",invalid="ignore"):
            ref_c = 1200*np.log2(target/base)
        for order in range(1,5):
            h = a[:,6*order:6*order+6]
            ok = (t>=start)&(target>0)&near&(h[:,0]==1)&(h[:,4]>=.48)&(h[:,1]>0)
            with np.errstate(divide="ignore",invalid="ignore"):
                ring = 1200*np.log2(h[:,1]/(base*order))
                can_sign = ok&(abs(guide-ref_c)>1.)
                opposite = can_sign&(abs(ring-ref_c)>.25)&((ring-ref_c)*(guide-ref_c)<0)
            qual = ok[:-1]&ok[1:]&(target[:-1]==target[1:])
            angle = np.diff(h[:,5])-2*np.pi*order*(np.diff(position)-target[:-1]*np.diff(t))
            residual = abs((angle+np.pi)%(2*np.pi)-np.pi)
            rings.append(dict(order=order,valid=sum(ok),directional=sum(can_sign),opposite=sum(opposite),
                              phase_pairs=sum(qual),large_residual=sum(qual&(residual>np.pi/2)),
                              abs_c_total=round(sum(abs(ring-guide)[ok]),6)))
    return stats,rings


def groups(records, category):
    grouped = defaultdict(list)
    for row in records:
        for level in (row[category],"all"):
            grouped[row["path"],level,row["version"]].append(row)
    for (path,level,version),part in sorted(grouped.items(),key=lambda x:str(x[0])):
        yield dict(path=path,level=level,version=version,trials=len(part)),part


def summarize(rows, rings, out):
    summary = []
    for row, part in groups(rows,"mode"):
        for k in ("cross_ms","hit3_ms"):
            values = [r[k] for r in part if r[k]!=""]
            row[k[:-3]]=len(values)
            row["median_"+k]=round(float(np.median(values)),3) if values else ""
        for k in ("samples","valid","blank","wrong","on_target","over5","endpoint","reversed","overshoot"):
            row[k]=sum(r[k] for r in part)
        row["outside_ms"]=round(np.mean([r["outside_ms"] for r in part]),3)
        row["mean_ae_c"]=round(sum(r["error_total"] for r in part)/row["valid"],5)
        summary.append(row)
    save(out/"sweep-summary.csv",summary)
    summary = []
    for row,part in groups(rings,"order"):
        for k in ("valid","directional","opposite","phase_pairs","large_residual"):
            row[k]=sum(r[k] for r in part)
        row["mean_ae_c"]=round(sum(r["abs_c_total"] for r in part)/row["valid"],5)
        summary.append(row)
    save(out/"ring-summary.csv",summary)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("v016","v017","out"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    data, results, rings = [], [], []
    identity={}
    for label,src in zip(LABELS,(a.v016,a.v017)):
        identity[label]=json.loads((src/"identity.json").read_text())
        assert identity[label]["source"]==rec.digest(Path(__file__).with_name("holdout.py"))
        by=defaultdict(list)
        with gzip.open(src/"probes.csv.gz","rt") as f:
            reader=csv.reader(f)
            next(reader)
            for r in reader:
                by[tuple(r[:3])].append([float(x) for x in r[3:]])
        inputs=read(src/"inputs.csv")
        assert len(inputs)==len(by)==432
        data.append(inputs)
        for recrow in inputs:
            key=tuple(recrow[k] for k in ("job","path","mode"))
            metrics,orders=inspect(recrow,np.asarray(by[key]))
            results.append(dict(version=label,**recrow,**metrics))
            rings.extend(dict(version=label,job=key[0],path=key[1],mode=key[2],**order) for order in orders)
    for x,y in zip(*data,strict=True):
        assert all(x[k]==y[k] for k in x if k!="stream_sha256")
    save(a.out/"sweep-trials.csv",results)
    save(a.out/"ring-trials.csv",rings)
    summarize(results,rings,a.out)
    (a.out/"sweep-identity.json").write_text(json.dumps(identity,indent=2)+"\n")


if __name__=="__main__":
    main()
