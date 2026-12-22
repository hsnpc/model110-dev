"""Independent synthetic controls for the post-minimum motion path."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "release16/motion"))
from composite import driver, traces, rec

LEAD = .35
STEPS = (.5, 1, 3, 5, 10, 20)


def stimuli():
    """Leave the phase, rate, timbre and pitch off the original simulation grid."""
    rng = np.random.default_rng(7301295)
    for j, amp in enumerate(STEPS):
        for side in (-1, 1):
            for k, place in enumerate(("dip", "flank", "crest")):
                i = j * 6 + 3 * (side == 1) + k
                sr = (48000, 44100)[(i+j) % 2]
                ref = float(rng.uniform(390, 490))
                pitch = ref * 2**((int(rng.integers(48, 93)) - 69)/12 + rng.uniform(-.04, .04))
                rate = (.25, 1.1, 2.2, 2.8, 4.1, 6)[(j + k + (side == 1)*3) % 6]
                length = (.08, .12, .24, .36, .60, .80)[(j + k*3 + (side == 1)*2) % 6]
                end = .54 + length
                t = np.arange(int((end + .60)*sr))/sr
                phase = 2*np.pi*rate*(t-end) + k*np.pi/2
                depth = rng.uniform(.008, .045)
                env = 1 - np.clip((t-.20)*7, 0, 1)*(1-depth)*(.5+.5*np.cos(phase))
                step = np.interp(t, (.54, end), (0., amp * side))
                origin = rng.uniform(-np.pi, np.pi, 8)
                level = np.arange(1,9)**(-rng.uniform(.9, 1.5))
                decay = rng.uniform(.45, 1.1) * np.arange(1,9)**.22
                def tone(f):
                    p = np.r_[0., np.cumsum(np.pi*(f[1:] + f[:-1])/sr)]
                    return sum(level[h-1]*np.exp(-decay[h-1]*t)*np.sin(h*p+origin[h-1])
                               for h in range(1,9) if h*max(f[0], f[-1]) < sr*.40)
                fixed = tone(np.full_like(t, pitch))
                moved = tone(pitch * np.exp2(step/1200))
                pair = (fixed + .94*tone(np.full_like(t, pitch+rate))) / 1.94
                for path, wave in (("static",fixed*env), ("pair",pair), ("dry",moved), ("am",moved*env)):
                    y = wave*.18*(1-np.exp(-t/.008))
                    assert max(abs(y)) < 1
                    pcm = np.pad(y,(round(LEAD*sr),0)).astype('<f4')
                    yield dict(job=i,path=path,reference=ref,rate=sr,base_hz=pitch,
                               rate_hz=rate,location=place,step_c=side*amp,
                               duration_ms=round(length*1000)), pcm


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("app", "core", "out"):
        parser.add_argument("--"+k, required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp, gzip.open(args.out/"probes.csv.gz", "wt") as out:
        exe = driver(args.app, args.core, Path(tmp))
        cols = ["sample","voiced","hz","target","rms","clarity"]
        cols += [f"h{i}_{k}" for i in range(1,5) for k in ("voiced","hz","cent","amplitude","confidence","phase")]
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["job","path","mode"]+cols)
        for row, pcm in stimuli():
            for mode, digest, stream, a in traces(exe, pcm, row["rate"], row["reference"]):
                rows.append(dict(**row,mode=mode,pcm_sha256=digest,stream_sha256=stream))
                for frame in a:
                    writer.writerow([row["job"],row["path"],mode,*frame])
            if len(rows)%48==0:
                print(len(rows),"of 432",flush=True)
        assert len(rows)==432
        rec.csv_write(args.out/"inputs.csv",rows)
        (args.out/"identity.json").write_text(json.dumps(dict(
            core=rec.digest(args.core), source=rec.digest(Path(__file__)),
            probe=rec.digest(exe), numpy=np.__version__),indent=2)+"\n")


if __name__ == "__main__":
    main()
