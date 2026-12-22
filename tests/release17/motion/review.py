"""Audit v017 responses against the v016 release archive on the same PCM inputs."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "release16/motion"))
import eligibility
from score16 import DEV, EXTRA, SIZES, read, replay_check, save, summarize

BASE = DEV / "validation/v016/motion/v016"
LABELS = ("v016","v017")


def pair(panel, out):
    """Check paired inputs independent of any changed output, including failed trials."""
    rows, runs = [], []
    columns = ("id","mode","path","sr","pcm_sha256") if panel in ("recorded","composite") else (
               "job","mode","path","midi","rate","pcm_sha256")
    for a,b in zip(*(read(root/f"{panel}-trials.csv") for root in (BASE,out)), strict=True):
        assert all(a[k]==b[k] for k in columns)
        runs.append((a,b))
        if a != b:
            rows.append({**{k:a[k] for k in columns},
                         **{k+"_"+v:r[k] for v,r in zip(LABELS,(a,b)) for k in a if k not in columns}})
    if rows:
        save(out/f"{panel}-changed.csv",rows)
    summary = dict(trials=len(runs), changed_rows=len(rows))
    if panel=="recorded":
        runs = list(zip(*(read(root/"recorded-response.csv") for root in (BASE,out)),strict=True))
        assert all(a[k]==b[k] for a,b in runs for k in ("id","mode","path","final_c"))
        fields = ("three_frame_midpoint_delay_ms","scaled_settle_delay_ms")
    else:
        summary.update(changed_streams=sum(a["stream_sha256"]!=b["stream_sha256"] for a,b in runs))
        fields = ("cross_ms","settle_ms") if panel=="composite" else ("cross_ms",)
    for key in fields:
        dt = [round(float(b[key])-float(a[key]),5) for a,b in runs if a[key] and b[key]]
        summary[key] = dict(both=len(dt), gain=sum(bool(b[key]) and not a[key] for a,b in runs),
                            loss=sum(bool(a[key]) and not b[key] for a,b in runs),
                            earlier=sum(x<0 for x in dt), later=sum(x>0 for x in dt))
    return summary


def hops(file, cols, key):
    by = defaultdict(list)
    with gzip.open(file, "rt") as data:
        for row in csv.DictReader(data):
            by[tuple(row[k] for k in key)].append([float(row[k] or "nan") for k in cols])
    return {k:np.array(v).T for k,v in by.items()}


def open_pairs(root):
    raw = hops(root/"duets-hops.csv.gz",("ms","movable_hz","fixed_hz","measured_hz"),("job","mode"))
    rows = [r for r in read(root/"duets-trials.csv") if r["path"]=="open"]
    assert len(rows)==108
    results = []
    for r in rows:
        t,a,b,c = raw[r["job"],r["mode"]]
        last = t>=2300
        with np.errstate(divide="ignore"):
            moving = abs(1200*np.log2(c/a))<=1
            fixed = abs(1200*np.log2(c/b))<=1
        assert eligibility.run((t>=1450)&moving)==bool(int(r["upper_late"]))
        results.append(dict(job=r["job"],mode=r["mode"],ratio=r["quiet_ratio"],
                            prelock=r["held_upper"], interval=r["inside_late"],hit3=r["upper_late"],
                            last_n=int(last.sum()),moving=int(sum(moving&last)),fixed=int(sum(fixed&last)),
                            held=int(sum(moving&last)>=.75*sum(last))))
    return results


def coverage(out):
    """Keep all trials, and also count on an unchanged common observation mask."""
    paths = [BASE,out]
    catalog = {r["id"]:float(r["ref_delta_c"]) for r in read(DEV/"validation/range/catalog.csv")}
    snapshots = [hops(root/"composite-hops.csv.gz",
        ("ts_cue_s","guide_c","dry_c","fixed_c","measured_c","am"), ("id","profile","path"))
        for root in paths]
    rows = []
    for row in read(out/"composite-trials.csv"):
        path = row["path"]
        if path=="dry":
            continue
        key = row["id"],row["mode"],path
        pair = [data[key] for data in snapshots]
        np.testing.assert_array_equal(pair[0][:2],pair[1][:2])
        t,guide,_,_,_,am = pair[0]
        ref = catalog[row["id"]]
        amp = float(row["change_c"])
        tol = min(1.,abs(amp)/4) if amp else 1.
        start,end = eligibility.START_STOP.get(path,(.3,.3))
        active = (t>=end+.1) if amp else ((t>=.30)&(am<=.2))
        masks, errors = [],[]
        for _,_,dry,fixed,measured,_ in pair:
            source = fixed if amp else dry
            valid = (abs(source-ref)<=50)&(abs(measured-ref-guide)<=50)
            masks.append(valid)
            errors.append(measured-source-guide)
        common = masks[0]&masks[1]&active
        for label,mask,error in zip(LABELS,masks,errors):
            # Account for lack of a paired usable estimate in the full denominator.
            match = mask & (abs(error)<=tol) & active
            half = mask & (t>=start) & ((error+guide)*np.sign(amp)>=abs(amp)*.5)
            rows.append(dict(version=label,id=key[0],mode=key[1],path=path,
                samples=sum(active),valid=sum(mask&active),match=sum(match),
                common=sum(common),common_match=sum(common&match),
                error_total_c=round(float(sum(abs(error[common]))),5),
                over5=sum(common&(abs(error)>5)), common_eligible=int(eligibility.run(common)),
                common_hit3=int(eligibility.run(common&match)),
                common_half3=int(bool(amp) and eligibility.run(half&masks[0]&masks[1])),
                reverse=sum(common&((error+guide)*np.sign(amp)<-tol)),
                overshoot=sum(common&(error*np.sign(amp)>tol))))
    save(out/"paired-detail.csv",rows)
    groups = defaultdict(list)
    for r in rows:
        groups[r["path"],r["version"]].append(r)
        if r["path"]!="fixed":
            groups["moving",r["version"]].append(r)
    total = []
    for (path,v),part in sorted(groups.items()):
        result = dict(path=path,version=v,trials=len(part))
        for k in list(part[0])[4:]:
            result[k]=sum(r[k] for r in part)
        result["mean_ae_c"]=round(result["error_total_c"]/result["common"],5)
        result["error_total_c"]=round(result["error_total_c"],5)
        total.append(result)
    save(out/"paired-summary.csv",total)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scratch",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    args = p.parse_args()
    out = args.out
    out.mkdir(parents=True,exist_ok=True)
    old = json.loads((BASE/"summary.json").read_text())
    # The legacy collector names its writable comparison slot 'v016'.
    # Actual release identity is always the SHA-256 of the replayed archive.
    m = replay_check(args.scratch,out,"v016")
    for panel in ("recorded","synthetic","beat-holdout","overlap"):
        m[panel]["same_as_v016"]=m[panel]["sha256"]==old[panel]["sha256"]
    m["recorded"]["paired"]=pair("recorded",out)
    for panel in EXTRA:
        current = read(out/f"{panel}-trials.csv")
        assert len(current)==SIZES[panel]
        table = summarize(panel,current)
        save(out/f"{panel}-summary.csv",table)
        m[panel]["summary"] = [r for r in table if r["group"]=="all"]
        m[panel]["paired"]=pair(panel,out)
    detail,summary = eligibility.table(out)
    assert len(detail)==576
    save(out/"composite-opportunity.csv",summary)
    save(out/"composite-decision.csv",detail)
    both = []
    for v,root in zip(LABELS,(BASE,out)):
        rows = open_pairs(root)
        both.extend(dict(version=v,**r) for r in rows)
        m["duets"]["held_"+v]=sum(r["held"] for r in rows)
    save(out/"open-endpoints.csv",both)
    coverage(out)
    (out/"summary.json").write_text(json.dumps(m,indent=2)+"\n")


if __name__=="__main__":
    main()
