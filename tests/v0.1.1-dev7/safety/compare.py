"""Paired MONO replay. Reuse the dev6 scorers on the same clocks and fresh raw traces."""
import csv
from pathlib import Path
import hashlib
import subprocess
import sys
from statistics import median
import tempfile

import numpy as np

D = Path(__file__).resolve().parents[3]
T = D / "tests/v0.1.1-dev6"
R = D / "validation/v0.1.1-dev6"
sys.path.insert(0, str(T / "safety"))
from guards import read, save, sha


def relabel(source, dest):
    # The two positional labels belong to the frozen dev6 scorer.
    with source.open(newline="") as inp, dest.open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        for row in csv.reader(inp):
            w.writerow([v.replace("dev6", "dev7").replace("dev5", "dev6") for v in row])


def check_streams(group, reference, rows, old_key, new_key, common):
    for a,b in zip(reference, rows, strict=True):
        assert all(a[k] == b[k] for k in common), (group, a, b)
    sig = [r[old_key] for r in reference]
    assert sig == [r[new_key] for r in rows]
    baseline.append(dict(panel=group, rows=len(rows), field=old_key,
                         ordered_sha256=hashlib.sha256("".join(x+"\n" for x in sig).encode()).hexdigest()))


def delta(panel, records, keys, metrics, group="all", stream="stream"):
    assert records
    for a,b in records:
        assert all(a[k]==b[k] for k in keys), (panel, a, b)
    changes=sum(a[stream]!=b[stream] for a,b in records) if stream else ""
    out = []
    for m in metrics:
        vals = [(float(a[m]), float(b[m])) for a,b in records if a[m] and b[m]]
        op = median if m in ("ms","arrival","hit","arrival_ms","hit1","hit5","midpoint_ms") else sum
        r = dict(panel=panel, group=group, metric=m, trials=len(records), changed_streams=changes,
                 paired=len(vals), dev6="", dev7="",
                 more=sum(b>a for a,b in vals), less=sum(b<a for a,b in vals),
                 gained=sum(not a[m] and bool(b[m]) for a,b in records),
                 lost=sum(bool(a[m]) and not b[m] for a,b in records))
        if vals:
            r["dev6"],r["dev7"] = [round(op(v),7) for v in zip(*vals)]
        out.append(r)
    scores.extend(out)
    print(panel, group, len(records), "changed", changes, [(r["metric"],r["dev6"],r["dev7"]) for r in out if any(r[k] for k in ["more","less","lost","gained"])])
    if group=="all" and changes:
        fields=keys+list(metrics)+( [stream] if stream else [] )
        changed=[dict(pair_row=i,**{k:a[k] for k in keys},
                      **{key+"_"+tag:r[key] for key in fields[len(keys):] for tag,r in [("dev6",a),("dev7",b)]})
                 for i,(a,b) in enumerate(records) if a[stream]!=b[stream]]
        save(report / (panel+"-changes.csv"), changed)


def paired(panel, temp):
    assert panel=="beats"
    check_streams(panel,read(R/"safety/beats/streams.csv"),read(left/"results/beats/manifest.csv"),
                  "dev6","stream_sha256",["index","mode","pcm_sha256"])
    subprocess.run([sys.executable, T/"safety/guards.py",left,right,temp,panel],check=True)
    if panel=="beats":
        for tool in ("minima", "beat_steps"):
            subprocess.run([sys.executable,T/"safety"/(tool+".py"),left/"results/beats",right/"results/beats",temp/"beats"],check=True)
    p = report / panel
    p.mkdir(exist_ok=True)
    for path in (temp/panel).glob("*.csv"):
        if path.name=="streams.csv":
            # Publish differences only. The complete baseline manifest is in the dev6 archive.
            r=read(path)
            baseline.append(dict(panel=panel+"-dev7",rows=len(r),field="native stream hashes",
                    ordered_sha256=hashlib.sha256("".join(q["dev6"]+"\n" for q in r).encode()).hexdigest()))
            diff=[dict(row) for row in r if row["dev5"]!=row["dev6"]]
            print(panel, "changed", len(diff), "of", len(r))
            if not diff:
                continue
            save(path,diff)
        relabel(path,p/path.name)


def expanded():
    src=read(R/"beats/expanded6.csv")
    assert src==read(left/"expanded.csv")
    for folder in [left,right]:
        baseline.append(dict(panel="expanded-"+folder.name,rows=len(src),field="CSV SHA-256",
                             ordered_sha256=sha(folder/"expanded.csv")))
    pairs=list(zip(src,read(right/"expanded.csv"),strict=True))
    keys=list(src[0])[:17]+["frames","positions","missing","pairs","labels","rings"]
    metrics="missing over1 over5 over50 loss pairs step1 step5 variation held1".split()
    assert sum(a["window"]=="full" for a,b in pairs)==1152
    for section in ("full","trough","after","late"):
        z=[(a,b) for a,b in pairs if a["window"]==section]
        delta("expanded-"+section,z,keys,metrics,stream="sha")
        for shape in sorted({a["shape"] for a,b in z}):
            delta("expanded-"+section, [(a,b) for a,b in z if a["shape"]==shape],keys,metrics,shape,stream="sha")


def numeric(panel):
    dest=right/"curves"/(panel+".csv")
    ref=R/"curves"/(panel+"6.csv")
    if panel in ("stress","blind"):
        keys="scene i mode rate ref hz delta stop pcm control frames blank voiced"
        metrics="blank voiced opposite step5 errors over5 hit1 hit5 hold1_500 hold1_1000 hold1_2000 hold5_500 hold5_1000 hold5_2000"
    if panel=="limit":
        keys="seed mode ms pad delay action group pcm other n missing"
        metrics="arrived hit lost n missing hold100 hold500 hold1000 hold2000 miss100 miss2000 over5_100 over5_2000 sum100 sum2000"
    if panel in ("valley","drift"):
        dest=right/(panel+".csv")
        ref=R/"safety"/(panel+"-dev6.csv")
        if panel=="valley":
            keys="seed mode prior_exit_ms rate ref hz dip_ms scale turn pcm other frames scheduled pairs missing"
            metrics="missing outside5 outside1 dip_n dip_missing dip_outside5 step5 step_abs hold1 hold5 primary_abs primary_end1"
        else:
            keys="seed mode rate amount exit_ms pcm other missing motion_pairs end_pairs"
            metrics="missing pre_over1 over1 pre_abs motion_abs late_abs late_hits late_n midpoint_ms relative_motion relative_end one_cent quarter_cent"
    if panel=="sweep":
        dest=right/"curves/dev7.csv"
        ref=R/"curves/dev6.csv"
        keys="scene seed mode reference hz key sr amount rate depth stop pcm control frames n missing post muted_late"
        metrics="n missing abs_c center_c step5 conflict conflict1 step_error outside5 outside50 post post_outside muted_late"
    rec=list(zip(read(ref), read(dest),strict=True))
    keys=keys.split()
    metrics=metrics.split()
    delta(panel,rec,keys,metrics)
    if panel=="limit":
        turns=[(a,b) for a,b in rec if a["action"] in ["-0.25","0.25","-2","2","-20","20"]]
        assert len(turns)==384
        delta(panel,turns,keys,metrics,"turns")
    if panel in ("stress","blind","sweep"):
        for scene in sorted({a["scene"] for a,b in rec}):
            delta(panel,[(a,b) for a,b in rec if a["scene"]==scene],keys,metrics,scene)


def short_frames(folder):
    def key(r):
        return tuple(r[k] for k in ("id","mode","path","t_s"))

    original=read(D/"validation/v0.1.1-dev3/short/frames.csv.gz")
    base={key(r):r for r in original}
    assert len(base)==len(original)
    # Restore the published dev6 values by applying all cumulative differences.
    # No per-frame differences were reported for dev4 to dev5.
    earlier=D/"validation/v0.1.1-dev4/guards/short"
    patches=[(earlier/"changed.csv","dev3","dev4","warped_c"),
             (earlier/"dry-changes.csv","fixed","own","control_mapped_c"),
             (R/"safety/short/warped_c.csv","dev5","dev6","warped_c")]
    for file,before,after,col in patches:
        for record in read(file):
            row=base[key(record)]
            assert row[col]==record[before]
            row[col]=record[after]
    latest=read(right/"results/short/frames.csv.gz")
    if (left/"results/short/frames.csv.gz").exists():
        assert original==read(left/"results/short/frames.csv.gz")
    for a,b in zip(original,latest,strict=True):
        assert all(a[k]==b[k] for k in a if k not in ("warped_c","control_mapped_c"))
    summary=[]
    for col in ("warped_c","control_mapped_c"):
        def digest(rows):
            return hashlib.sha256("".join(r[col]+"\n" for r in rows).encode()).hexdigest()
        diff=[dict(id=a["id"],mode=a["mode"],path=a["path"],t_s=a["t_s"],dev6=a[col],dev7=b[col])
              for a,b in zip(original,latest) if a[col]!=b[col]]
        save(folder/(col+".csv"),diff)
        summary.append(dict(field=col,frames=len(original),changed=len(diff),
                            dev6=digest(original),dev7=digest(latest)))
    save(folder/"channels.csv",summary)
    # A few early changes can disappear in endpoint metrics. The complete
    # published callback sequence is available at five decimal places.
    dry=read(D/"validation/v0.1.1-dev3/short/frames.csv.gz")
    differences=[]
    groups={}
    for a,b,f in zip(original,latest,dry,strict=True):
        if a["paired"]!="1":
            continue
        assert a["warped_c"] and b["warped_c"]
        for guide,label in [(f["control_mapped_c"],"fixed"),
                            (a["control_mapped_c"],"own"),(a["source_spectral_c"],"spectrum")]:
            if not guide:
                continue
            value=float(guide)+float(a["expected_c"])
            before=abs(float(a["warped_c"])-value)
            after=abs(float(b["warped_c"])-value)
            groups.setdefault(label,[]).append((before,after))
            if before!=after:
                differences.append(dict(id=a["id"],mode=a["mode"],path=a["path"],t_s=a["t_s"],
                    guide=label,expected=round(value,5),before=round(before,5),after=round(after,5)))
    save(folder/"error-changes.csv",differences)
    results=[]
    for guide,data in groups.items():
        x,y=np.array(data).T
        z=dict(guide=guide,n=len(x),closer=sum(y<x),farther=sum(y>x))
        for tag,values in [("dev6",x),("dev7",y)]:
            z[tag+"_mae"]=round(np.mean(values),7)
            z[tag+"_over1"]=sum(values>1)
            z[tag+"_over5"]=sum(values>5)
        results.append(z)
    save(folder/"error-summary.csv",results)


def archive_panel(panel, temp):
    """Pair fresh dev7 scores with the published dev6 row for each identical input."""
    from guards import compare
    p=report / panel
    p.mkdir(exist_ok=True)
    records=[]
    diffs=[]
    if panel=="reversals":
        attempts=[]
        signals=[]
        for sub in ["", "transfer", "confirm", "confirm/transfer"]:
            folder = right/"reversals/comparison"/sub
            signals.extend(dict(set=sub or "base", **r) for r in read(folder/"streams.csv"))
            for row in read(folder/"trials.csv"):
                if row["label"] in ("dev1","spectral1"):
                    continue
                if sub.startswith("confirm"):
                    row["panel"]="confirm-"+row["panel"]
                attempts.append(row)
        filters=["panel","family","mode","align","direction","amp","band","split"]
        assert len(signals)==6354 and len(attempts)==3*4956
    elif panel=="short":
        attempts=read(right/"results/fixed-short/paired.csv")
        filters=["family","band","path","mode","amp"]
        assert len(attempts)==738
        short_frames(p)
    elif panel=="continuity":
        controls=[]
        for z in read(R/"safety/continuity/controls.csv"):
            curr=sha(right/"results/continuity"/z["file"])
            controls.append(dict(file=z["file"],rows=z["rows"],dev6=z["dev6"],dev7=curr))
            assert curr==z["dev6"]
        save(p/"controls.csv", controls)
        reference=read(R/"safety/continuity/modulation.csv")
        latest=read(right/"results/continuity/modulation-summary.csv")
        detail=[]
        for a,b in zip(reference, latest, strict=True):
            keys=list(a)[:5]
            assert all(a[k]==b[k] for k in keys)
            x={k:a[k] for k in keys}
            for m in ("mae","over5","jump5"):
                x["dev6_"+m]=a["dev6_"+m]
                x["dev7_"+m]=b["dev2_"+m]
            detail.append(x)
        save(p/"modulation.csv",detail)
        signals=read(right/"results/continuity/candidate.csv")
        assert len(signals)==612
    if panel!="short":
        streams=read(R/"safety"/panel/"streams.csv")
        version="dev2" if panel=="reversals" else "stream"
        changes=[]
        for a,b in zip(streams,signals,strict=True):
            assert all(a[k]==b[k] for k in a if k not in ("dev5","dev6"))
            if a["dev6"]!=b[version]:
                changes.append(dict(**{k:v for k,v in a.items() if k!="dev5"},dev7=b[version]))
        print(panel, "changed streams", len(changes), "of", len(streams))
        if changes:
            save(p/"streams.csv", changes)
        for version_key,group,source in [("dev6","dev6",streams),(version,"dev7",signals)]:
            values=[r[version_key] for r in source]
            baseline.append(dict(panel=panel+"-"+group,rows=len(values),field="native stream hashes",
                    ordered_sha256=hashlib.sha256("".join(x+"\n" for x in values).encode()).hexdigest()))
    if panel=="continuity":
        z=[]
        for a in read(R/"safety/continuity/summary.csv"):
            valid=[b[a["metric"]] for b in signals if (a["by"]=="all" or b[a["by"]]==a["value"]) and b[a["metric"]]]
            op=median if a["metric"]=="first_ms" else sum
            z.append(dict(by=a["by"],value=a["value"],metric=a["metric"],n=int(a["n"]),
                          measured_dev7=len(valid),dev6=a["dev6"],dev7=round(op(map(float,valid)),6)))
        save(p/"summary.csv",z)
        return
    archived=read(R/"safety"/panel/"paired.csv")
    keys=[k for k in archived[0] if not k.endswith(("_dev5","_dev6"))]
    metrics=[k[:-5] for k in archived[0] if k.endswith("_dev6")]
    for a,b in zip(archived, attempts, strict=True):
        assert all(a[k]==b[k] for k in keys)
        x={k:a[k] for k in keys}
        y=x.copy()
        x.update({k:a[k+"_dev6"] for k in metrics})
        y.update({k:b[k+("_2" if panel=="short" else "")] for k in metrics})
        if x!=y:
            diffs.append(dict(**{k:a[k] for k in keys},**{k+"_"+v:r[k] for k in metrics for v,r in (("dev6",x),("dev7",y))}))
        if panel=="short" or a["label"]=="fixed":
            records.append((x,y))
    print(panel, "paired",len(records),"changed",len(diffs),"including alternate guides")
    if diffs:
        save(p/"changes.csv",diffs)
    if panel=="reversals":
        # Report both common-eligibility comparisons and unrestricted totals.
        versions=("dev5","dev6","dev7")
        trio=[]
        for a,b in zip(archived, attempts, strict=True):
            if a["label"]=="fixed":
                trio.append([{k:a[k+"_"+v] for k in metrics} for v in versions[:2]]+[b])
        rows=[]
        for category in ("all","family","mode","direction","split"):
            levels=["all"] if category=="all" else sorted({x[2][category] for x in trio})
            for level in levels:
                selected=[z for z in trio if category=="all" or z[2][category]==level]
                for metric in metrics:
                    op=median if metric in ("ms","settle_ms") else sum
                    same=[z for z in selected if all(s[metric] for s in z)]
                    row=dict(by=category,value=level,metric=metric,trials=len(selected),common=len(same))
                    for i,v in enumerate(versions):
                        own=[float(z[i][metric]) for z in selected if z[i][metric]]
                        row[v+"_n"]=len(own)
                        row[v]=round(op(own),6) if own else ""
                        row[v+"_common"]=round(op(float(z[i][metric]) for z in same),6) if same else ""
                    rows.append(row)
        save(p/"dev5-dev6-dev7.csv",rows)
    compare(temp/"summary.csv",records,metrics,filters)
    relabel(temp/"summary.csv",p/"summary.csv")


def extra(panel):
    if panel=="confirm":
        def transform(rows):
            return [{k[:-5] if k.endswith("_dev6") else k:v for k,v in r.items() if not k.endswith("_dev5")} for r in rows]
        a,b=map(transform,[read(R/"curves/confirm.csv"),read(right/"curves/confirm.csv")])
        assert len(a)==len(b)==729
        pairs=list(zip(a,b,strict=True))
        delta(panel,pairs,"seed sr ref hz rate depth angle start stop delta mode pcm frames n end_n missing".split(),
              "arrival hold1 hold5 early_abs late_abs".split())
    if panel=="cancel":
        data=read(right/"cancel.csv")
        def rows(tag):
            return [{k[5:] if k.startswith(tag+"_") else k:v for k,v in r.items()
                     if not k.startswith("dev") or k.startswith(tag+"_")} for r in data]
        pairs=list(zip(rows("dev6"),rows("dev7"),strict=True))
        for group,q in [("all",pairs),("original",pairs[:3]),("neighbors",pairs[3:])]:
            delta(panel,q,"index mode pcm hz ref rate amount control".split(),"voiced errors over5 step5 opposite hold1 hold5".split(),group)
    if panel=="neighbor":
        raw=read(right/"neighbor.csv")
        assert len(raw)==192
        def get(tag):
            return [{("stream" if k==tag else k.replace("_"+tag,"")):v for k,v in r.items()
                     if "dev" not in k or tag in k} for r in raw]
        pairs=list(zip(get("dev5"), get("dev6"),strict=True))
        for a,r in zip(read(R/"safety/neighbor.csv"),raw,strict=True):
            assert r["dev5"]==a["dev6"] and r["pcm"]==a["pcm"]
        delta(panel,pairs,["pcm","mode","trough_adjacent","window_adjacent"],
              "trough_step1 trough_step5 window_step1 window_step5 trough_outside1 trough_outside5 window_outside1 window_outside5".split())
    if panel=="extended":
        raw=read(right/"long-note.csv")
        assert len(raw)==112
        for x,y in zip(read(R/"curves/long-note.csv"),raw,strict=True):
            assert x["pcm"]==y["pcm"] and x["stream_dev6"]==y["stream_dev5"]
        relabel(right/"long-note-summary.csv",report/"long-note-summary.csv")
        relabel(right/"long-note.csv",report/"long-note.csv")
    if panel=="step":
        for a,b in zip([r for r in read(R/"curves/step.csv") if r["engine"]=="dev6"],
                       [r for r in read(right/"step.csv") if r["engine"]=="dev5"],strict=True):
            assert a["pcm"]==b["pcm"] and a["stream"]==b["stream"]
        relabel(right/"step-summary.csv",report/"step-summary.csv")
    if panel=="slow":
        out=[]
        for file,name in ((R/"curves/slow/summary.csv","dev6"), (right/"slow/summary.csv","dev7")):
            out.extend(r for r in read(file) if r["engine"]==name)
        assert len(out)==2
        save(report/"slow-summary.csv",out)


if __name__=="__main__":
    work,report=map(Path,sys.argv[1:3])
    report.mkdir(parents=True,exist_ok=True)
    left=work/"dev6"
    right=work/"dev7"
    baseline=[]
    scores=[]
    for folder in [left,right]:
        assert sha(folder/"native/core.a")== (folder/"native.sha256").read_text().split()[0]
        (report/(folder.name+"-native.sha256")).write_bytes((folder/"native.sha256").read_bytes())
    for line in (left/"native.sha256").read_text().splitlines():
        assert line in (R/"build/native.sha256").read_text().splitlines()
    panels=sys.argv[3:] or "beats expanded reversals continuity limit cancel stress blind short confirm valley drift neighbor step sweep slow extended".split()
    with tempfile.TemporaryDirectory() as tmp:
        for name in panels:
            if name=="beats":
                paired(name, Path(tmp))
            elif name in ("reversals","continuity","short"):
                archive_panel(name, Path(tmp))
            elif name=="expanded":
                expanded()
            elif name in ("limit","stress","blind","drift","valley","sweep"):
                numeric(name)
            else:
                assert name in ("confirm","cancel","neighbor","step","slow","extended")
                extra(name)
    if baseline:
        save(report/"identity.csv",baseline)
    if scores:
        save(report/"summary.csv",scores)
