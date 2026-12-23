"""Verify the second-to-third partial ratio check in an isolated temporary build."""
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import sys
import tempfile

from cancel import c, variants


def run(app, work, report):
    with (work/"dev7/cancel.csv").open() as f:
        baseline=list(csv.DictReader(f))
    assert len(baseline)==147
    c.source=dict(variants())
    with tempfile.TemporaryDirectory() as scratch:
        root=Path(scratch)
        # The legacy single-arm scorer names its first driver dev5.
        c.executables={"dev5":c.unprotected(app,work/"dev7/native/core.a",root)}
        digest=c.sha((root/"variant.a").read_bytes())
        with ThreadPoolExecutor(int(os.getenv("JOBS","2"))) as pool:
            rows=list(pool.map(c.trial,[(int(r["index"]),r["mode"]) for r in baseline]))
    diff=[]
    for a,b in zip(baseline,rows,strict=True):
        assert a["control"]==b["control"] and a["pcm"]==b["pcm"]
        if a["dev7_stream"]!=b["dev5_stream"]:
            r={k:a[k] for k in ("index","mode","pcm","amount")}
            r["temporary_core"]=digest
            for k in ("stream","voiced","errors","over5","step5","opposite","hold1","hold5"):
                r[k+"_dev7"]=a["dev7_"+k]
                r[k+"_disabled"]=b["dev5_"+k]
            diff.append(r)
    print("Cancellation check disabled in temporary core", len(diff), "changed of", len(rows))
    if diff:
        c.save(report/"cancel-disabled.csv",diff)

if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
