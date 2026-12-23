"""Reproduce the original cancellation signal and its 48 deterministic variants."""
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import sys

import numpy as np

d = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(d / "tests/v0.1.1-dev6/curves"))
import cancellation as c

def variants():
    text = Path(c.stress.__file__).read_text()
    source = text[text.index("def signal("):text.index("def trial(")]
    for i in range(1, 49):
        rng = np.random.default_rng(846531+i)
        edits = [
            ("t=np.arange(int(sr*4.4))/sr", "t=np.arange(int(sr*4.4))/sr\n    f*="+str(np.exp2(rng.uniform(-100,100)/1200))),
            ("gap=r.uniform(.6,3.7)", "gap=r.uniform(.6,3.7)*"+str(rng.uniform(.72,1.28))),
            ("(1,.97,.54)", f"(1,{rng.uniform(.74,1.0)},.54)"),
            ("np.pi*j", "np.pi*j+"+str(rng.uniform(-.46,.46))+"*j"),
            ("turn=ramp(start,stop)*dist", f"dist={[0,-.5,.5,0,-3,3,-10,10][i%8]}\n    turn=ramp(start,stop)*dist"),
        ]
        code = source
        for match, replacement in edits:
            assert code.count(match) == 1
            code = code.replace(match, replacement)
        symbols = {"np": np}
        exec(code, symbols)
        yield i, symbols["signal"]

def main(base, final, output):
    c.source = dict(variants())
    # The legacy driver assigns its first, control-hash arm the label dev5.
    c.executables = {"dev5": base, "dev7": final}
    with ThreadPoolExecutor(int(os.getenv("JOBS", "2"))) as pool:
        pairs = list(pool.map(c.trial, [(i, m) for i in range(49) for m in c.stress.MODES]))
    archive = d / "validation/v0.1.1-dev6/curves/cancellation.csv"
    rows = []
    with archive.open() as f:
        for row, previous in zip(pairs, csv.DictReader(f), strict=True):
            q = {k.replace("dev5_", "dev6_"): v for k,v in row.items()}
            for k in ["index", "mode", "pcm", "control", "dev6_stream"]:
                assert str(q[k]) == previous[k]
            rows.append(q)
    c.save(output, rows)

if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
