"""Measure a strobe-only build against the legacy motion reference tables."""
from pathlib import Path
import csv
import gzip
import hashlib
import sys

work, out = map(Path, sys.argv[1:])
reference = Path(__file__).resolve().parents[3] / "validation/v009/motion"


def save(name, rows):
    with (out / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def read(folder):
    with (work / folder / "response.csv").open(newline='') as f:
        return list(csv.DictReader(f))


old, new = read("refrec"), read("candidaterec")
if len(old) != 738 or len(new) != len(old):
    raise ValueError("Incomplete recorded-source response panel")
changes = []
for x, y in zip(old, new):
    if x == y:
        continue
    if any(x[key] != y[key] for key in ('id', 'mode', 'path', 'scaled_settled')):
        raise ValueError("Unexpected identity or settlement change")
    changes.append(dict(source=x['id'], mode=x['mode'], path=x['path'],
                        old_cross_ms=x['three_frame_midpoint_delay_ms'],
                        P4_cross_ms=y['three_frame_midpoint_delay_ms'],
                        old_settle_ms=x['scaled_settle_delay_ms'],
                        P4_settle_ms=y['scaled_settle_delay_ms']))
save('motion-deltas.csv', changes)

streams = []
for label, folder in [('synthetic', 'candidatesyn'), ('beat-holdout', 'candidatehold'),
                      ('recorded', 'candidaterec')]:
    old = gzip.decompress((reference / (label + '009') / 'frames.csv.gz').read_bytes())
    new = gzip.decompress((work / folder / 'frames.csv.gz').read_bytes())
    if len(old.splitlines()) != len(new.splitlines()):
        raise ValueError("Motion stream length changed")
    streams.append(dict(panel=label, frames=len(new.splitlines()) - 1,
                        changed_rows=sum(a != b for a, b in zip(old.splitlines(), new.splitlines())),
                        reference_sha256=hashlib.sha256(old).hexdigest(),
                        P4_sha256=hashlib.sha256(new).hexdigest()))
save("motion-streams.csv", streams)
