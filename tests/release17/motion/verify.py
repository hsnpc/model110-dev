"""Recompute paired totals and check cross-panel identities from saved shipping tables."""
import argparse
from collections import Counter
import json
from pathlib import Path

from review import BASE, EXTRA, LABELS, SIZES, read, summarize


def check(out):
    release=json.loads((out/"summary.json").read_text())
    base=json.loads((BASE/"summary.json").read_text())
    ids={"v016":base["legacy_core"],"v017":release["legacy_core"]}
    for key in ("branch","disjoint","sweep"):
        meta=json.loads((out/f"{key}-identity.json").read_text())
        for version in LABELS:
            assert meta[version]["core"]==ids[version]
    assert ids["v016"] != ids["v017"]
    for panel in EXTRA:
        rows=read(out/f"{panel}-trials.csv")
        assert len(rows)==SIZES[panel] and release[panel]["core"]==ids["v017"]
        table=summarize(panel,rows)
        assert table and [x for x in table if x["group"]=="all"]==release[panel]["summary"]
        assert [{k:str(v) for k,v in x.items()} for x in table]==read(out/f"{panel}-summary.csv")
    for panel in ("synthetic","beat-holdout","recorded","overlap"):
        assert release[panel]["same_as_v016"]==(release[panel]["sha256"]==base[panel]["sha256"])
    for panel,n in (("sweep",432),("disjoint",216)):
        rows=read(out/f"{panel}-trials.csv")
        old,new=rows[:n],rows[n:]
        assert len(old)==len(new)==n
        for x,y in zip(old,new,strict=True):
            assert x["version"]=="v016" and y["version"]=="v017"
            assert x["pcm_sha256"]==y["pcm_sha256"] and x["mode"]==y["mode"]
            assert x["path"]==y["path"]
        if panel=="disjoint":
            assert len({r["upstream"] for r in old})==24
            assert len({r["family"] for r in old})==8
    assert len(read(out/"ring-trials.csv"))==2592
    controls=read(out/"open-endpoints.csv")
    for version in LABELS:
        rows=[r for r in controls if r["version"]==version]
        assert len(rows)==108 and sum(int(r["held"]) for r in rows)==release["duets"]["held_"+version]
    changed=read(out/"branch-streams.csv")
    assert len(changed)==release["composite"]["paired"]["changed_streams"]
    assert sum(int(r["changed_hops"]) for r in changed)==len(read(out/"branch-hops.csv"))
    rows=read(out/"composite-trials.csv")
    delta=Counter()
    for x,y in zip(read(BASE/"composite-trials.csv"),rows,strict=True):
        assert x["pcm_sha256"]==y["pcm_sha256"] and x["mode"]==y["mode"]
        for key in ("cross_ms","settle_ms"):
            if bool(x[key])!=bool(y[key]):
                delta[key,"gain" if y[key] else "loss"]+=1
    for key in ("cross_ms","settle_ms"):
        for event in ("gain","loss"):
            assert release["composite"]["paired"][key][event]==delta[key,event]
    assert len(read(out/"recorded-response.csv"))==738
    assert len(read(out/"paired-detail.csv"))==1440
    control=read(out/"common-control-trials.csv")
    assert len(control)==1152
    for r in read(out/"common-control-summary.csv"):
        if r["group"]!="all":
            continue
        members=[x for x in control if x["version"]==r["version"]]
        assert len(members)==576
        for k in ("end3_valid","last3","tail3_valid","tail3","jumps5","backward5"):
            assert int(r[k])==sum(int(x[k]) for x in members)
    if (out/"candidate-check.csv").exists():
        stages=read(out/"candidate-check.csv")
        assert len(stages)==9 and all(r["final_core"]==ids["v017"] for r in stages)
        assert all(int(r["same"])==(r["first_sha256"]==r["final_sha256"]) for r in stages)
    print(ids["v017"],"verified")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    check(p.parse_args().out)
