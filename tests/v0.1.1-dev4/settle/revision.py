"""Verify directly captured movement panels across dev3 and the two dev4 candidates."""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

PREFIX = Path('observed/controls')
PANELS = {
    'long': (Path('long/inputs.csv'), 'stream_sha256', 2772),
    'travel': (Path('observed/travel/hashes.csv'), 'stream', 2688),
    'shapes': (PREFIX/'shapes/trials.csv', 'stream_sha256', 360),
    'sweep': (PREFIX/'sweep/sweep-trials.csv', 'stream_sha256', 432),
    'synthetic': (PREFIX/'synthetic/frames.csv.gz', None, 546),
    'beat-holdout': (PREFIX/'beat-holdout/frames.csv.gz', None, 60),
}
TAGS = ('dev3','pilot','dev4')
CORE = ('4456567feed8b0bd756331dacf8eb5ea291bdb487023e0e98d3740812b958f93',
        '3036192c579b5d1c937f98ab80d239fcb23feca6b6882a47d149b338b9277615',
        'f275dd7ba0f23200d4359f5910fe57443f9ca604f47c857e8a754b3abfffcd33')


def capture(path, column):
    raw = path.read_bytes()
    if column:
        index = {}
        for row in csv.DictReader(raw.decode().splitlines()):
            key = tuple(row.get(k,'') for k in ('id','job','mode','path','route','seed','scene','pcm','pcm_sha256'))
            assert key not in index
            index[key] = row[column]
    else:
        raw = gzip.decompress(raw)
        lines = raw.splitlines()
        index = defaultdict(hashlib.sha256)
        for record in lines[1:]:
            name = record.split(b',',1)[0]
            index[name].update(record+b'\n')
        index = {k:v.hexdigest() for k,v in index.items()}
    return hashlib.sha256(raw).hexdigest(), index


def summary(panel, versions, count):
    hashes = {label+'_sha256':r[0] for label,r in zip(TAGS,versions,strict=True)}
    datasets = [r[1] for r in versions]
    assert len(datasets[0])==count and all(s.keys()==datasets[0].keys() for s in datasets)

    def compare(i,j):
        return sum(datasets[i][k]!=datasets[j][k] for k in datasets[0])

    return dict(panel=panel,streams=count,dev3_to_pilot=compare(0,1),dev3_to_dev4=compare(0,2),
                pilot_to_dev4=compare(1,2),**hashes)


def main(args):
    dirs = [args.dev3,args.pilot,args.dev4]
    rows = []
    for panel,(path,field,n) in PANELS.items():
        files = [root/path for root in dirs]
        for file,sha in zip(files,CORE,strict=True):
            if field:
                assert json.loads(file.with_name('identity.json').read_text())['core']==sha
            else:
                assert json.loads(file.with_name('run.json').read_text())['core_sha256']==sha
                assert file.with_name('plan.csv').read_bytes()==files[0].with_name('plan.csv').read_bytes()
        versions = [capture(file,field) for file in files]
        rows.append(summary(panel,versions,n))
    if args.bass:
        rows.append(summary('bass',[capture(file,'stream') for file in args.bass],216))
    args.out.parent.mkdir(exist_ok=True,parents=True)
    with args.out.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(*list(r.values())[:5])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('dev3','pilot','dev4','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--bass',nargs=3,type=Path)
    main(p.parse_args())
