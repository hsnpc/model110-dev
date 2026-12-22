"""Repeat the ±5-cent AM test on a second set of upstream-disjoint sources."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from review import BASE, DEV, LABELS, read, save, summarize
import composite as c


def choose(audio):
    by_id={r["id"]:r["sha256"] for r in read(audio/"sources.csv")}
    used={by_id[r["id"]] for f in (BASE/"composite-trials.csv",
        DEV/"tests/motion9/recorded/manifest.csv") for r in read(f)}
    for row in read(DEV/"tests/release17/fades/panel.csv"):
        used.update((row["a_sha"],row["b_sha"]))
    for row in read(DEV/"validation/v017/duets/base/roster.csv"):
        used.update(by_id[row[k]] for k in ("fixed","moving"))
    source=read(audio/"catalog.csv")
    for i,family in enumerate(sorted({r["family"] for r in source})):
        taken=[]
        for j in range(3):
            pool=(r for r in source if r["family"]==family and by_id[r["id"]] not in used
                  and not r["review"] and float(r["available_ms"])>=1190
                  and 50<=int(r["midi"])<=104 and abs(float(r["ref_delta_c"]))<=25)
            def rank(r):
                return (sum(r["instrument"]==s["instrument"] for s in taken),
                        sum(r["band"]==s["band"] for s in taken),
                        c.sha256(("hold17/"+r["id"]).encode()).digest())
            row=min(pool,key=rank)
            taken.append(row)
            used.add(by_id[row["id"]])
            yield row,by_id[row["id"]],c.REFS[(i*3+j)%6],c.OFFSETS[(i+j*2)%6],c.RATES[(i//2+j)%2],(1 if (i+j)%2 else -1)


def replay(args, exe):
    rows=[]
    for i,(row,upstream,ref,off,sr,sign) in enumerate(choose(args.audio)):
        nominal,clock,am,render=c.render_source(args.audio,row,off,ref,sr)
        controls={}
        for name,start,stop,amp in (("dry",.3,.3,0),("fixed",.3,.3,0),("late",.68,.80,5*sign)):
            curve=np.interp(clock,[start,stop],[0,amp])
            pcm,mapped=render(curve,name!="dry")
            for mode,digest,trace,a in c.traces(exe,pcm,sr,ref):
                t=a[:,0]/sr-c.LEAD
                measured=c.rec.as_cents(a,nominal)
                if amp:
                    np.testing.assert_array_equal(a[t<start],controls["fixed",mode][t<start])
                else:
                    controls[name,mode]=a
                at=np.interp(t,clock,mapped)
                def guide(label):
                    return c.near_at(t,c.rec.as_cents(controls.get((label,mode),a),nominal),at)
                metrics=c.score(t,measured,guide("fixed"),guide("dry"),np.interp(t,clock,curve),
                                np.interp(t,clock,am),float(row["ref_delta_c"]),start,stop,amp)
                rows.append(dict(id=row["id"],upstream=upstream,mode=mode,reference=ref,
                                 off_c=off,sr=sr,family=row["family"],band=row["band"],
                                 instrument=row["instrument"],path=name,change_c=amp,
                                 pcm_sha256=digest,stream_sha256=trace,**metrics))
        if i%4==3:
            print(i+1,"of 24",flush=True)
    assert len(rows)==216
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("audio","out"):
        p.add_argument("--"+k,type=Path,required=True)
    for label in LABELS:
        p.add_argument("--"+label,nargs=2,type=Path,required=True,metavar=("APP","CORE"))
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    inputs=[]
    table=[]
    meta={}
    for v in LABELS:
        with tempfile.TemporaryDirectory() as tmp:
            app,core=getattr(args,v)
            exe=c.driver(app,core,Path(tmp))
            data=replay(args,exe)
            meta[v]=dict(core=c.rec.digest(core),probe=c.rec.digest(exe),
                         source=c.rec.digest(Path(__file__)),numpy=np.__version__)
            inputs.append(data)
            table.extend(dict(version=v,**r) for r in summarize("composite",data))
    for x,y in zip(*inputs,strict=True):
        assert all(x[k]==y[k] for k in ("id","mode","path","pcm_sha256","change_c"))
    save(args.out/"disjoint-trials.csv",[dict(version=v,**r) for v,rows in zip(LABELS,inputs) for r in rows])
    save(args.out/"disjoint-summary.csv",table)
    (args.out/"disjoint-identity.json").write_text(json.dumps(meta,indent=2)+"\n")


if __name__=="__main__":
    main()
