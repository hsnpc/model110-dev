"""Compare two complete replay directories, including decoded historical traces."""
import argparse
import hashlib
import json
from pathlib import Path

from review import EXTRA, read, save


def compare(old, new):
    summaries=[json.loads((root/"summary.json").read_text()) for root in (old,new)]
    records=[]
    for panel in ("synthetic","beat-holdout","overlap","recorded",*EXTRA,"sweep","disjoint"):
        digests=[]
        counts=[]
        for root,summary in zip((old,new),summaries):
            if panel in EXTRA or panel in ("sweep","disjoint"):
                rows=read(root/f"{panel}-trials.csv")
                values=[r["pcm_sha256"]+","+r["stream_sha256"] for r in rows if r.get("version","v017")=="v017"]
                counts.append(len(values))
                digests.append(hashlib.sha256("\n".join(values).encode()).hexdigest())
                unit="streams"
            else:
                counts.append(summary[panel]["frames"])
                digests.append(summary[panel]["sha256"])
                unit="frames"
        assert counts[0]==counts[1]
        records.append(dict(panel=panel,unit=unit,n=counts[0],first_core=summaries[0]["legacy_core"],
                    final_core=summaries[1]["legacy_core"],first_sha256=digests[0],final_sha256=digests[1],
                    same=int(digests[0]==digests[1])))
    save(new/"candidate-check.csv",records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old",type=Path)
    p.add_argument("new",type=Path)
    args=p.parse_args()
    compare(args.old,args.new)
