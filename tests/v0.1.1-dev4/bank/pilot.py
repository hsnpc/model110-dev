"""Compare only complete native and control groups from the first dev4 candidate."""
from argparse import ArgumentParser
from pathlib import Path
import json

from reference import read, write, REF, content_hash, ident


def check(first, final, dest):
    # These are host library digests, not Android application checksums.
    versions = tuple(json.loads((path/'results/probes/run.json').read_text())['core_sha256']
                     for path in [first, final])
    assert versions[0] == '3036192c579b5d1c937f98ab80d239fcb23feca6b6882a47d149b338b9277615'
    assert versions[1] == 'f275dd7ba0f23200d4359f5910fe57443f9ca604f47c857e8a754b3abfffcd33'
    left, right = first / 'results', final / 'results'
    scores = ['native.csv.gz','errors.csv.gz','spectral.csv.gz','late-blanks.csv','late-upper.csv']
    controls = [row['table'] for row in read(REF/'control-hashes.csv') if row['table'] != 'levels.csv']
    rows = []
    for filename in scores + controls:
        x, y = (content_hash(folder / filename) for folder in [left, right])
        rows.append(dict(table=filename, first=x, final=y, exact=int(x==y)))
    write(dest/'pilot-hashes.csv',rows)
    changes = 0
    n = 0
    for a, b in zip(read(left / 'native.csv.gz'), read(right / 'native.csv.gz'), strict=True):
        assert ident(a) == ident(b) and a['panel'] == 'native'
        n += 1
        changes += int(a['sha'] != b['sha'])
    assert n == 32470
    write(dest/'pilot-summary.csv', [dict(first=versions[0], final=versions[1], native=n,
                                        changed_native=changes, auxiliary=18453,
                                        unequal_tables=sum(r['exact']==0 for r in rows))])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for arg in ('first', 'final', 'dest'):
        parser.add_argument('--'+arg, type=Path, required=True)
    args = parser.parse_args()
    check(args.first, args.final, args.dest)
