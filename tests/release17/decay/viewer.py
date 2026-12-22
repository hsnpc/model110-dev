"""Build the self-contained gap comparison from this release's actual matched rows."""
import csv
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])

def rows(name):
    with (folder / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

events = rows("gaps.csv")
hops = rows("crosscheck.csv")
assert len(events) == 300 and len(hops) == 7339
pos = 0
for g in events:
    n = int(g["hops"])
    h = hops[pos:pos+n]
    assert all(all(t[k] == g[k] for k in ("id", "start_ms", "rate", "mode", "route")) for t in h)
    assert g["new"] == "".join(t["state"] for t in h)
    assert int(g["match"]) == g["new"].count("+")
    g["strict"] = "".join(t["both"] for t in h)
    g["times"] = [round(float(t["ms"]), 1) for t in h]
    pos += n
assert pos == len(hops)
data = json.dumps(events, separators=(",", ":"), ensure_ascii=True).replace("<", r"\u003c")
page = (Path(__file__).with_name("viewer.template")).read_text()
assert page.count("%%EVENTS%%") == 1
(folder / "index.html").write_text(page.replace("%%EVENTS%%", data), encoding="utf-8")
