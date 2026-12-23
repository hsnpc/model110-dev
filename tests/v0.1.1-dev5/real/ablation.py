"""Recheck stream identity across four host archives on one capture manifest."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import json


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def compare(root, paths):
    labels = ('dev4','expiry','partials','dev5')
    builds = dict(zip(labels,paths,strict=True))
    data = {k:rows(p/'long/inputs.csv') for k,p in builds.items()}
    output = []
    for key,folder in builds.items():
        n = {'streams':0,'controls':0,'recorded':0,'generated':0}
        for ref,trial in zip(data['dev4'],data[key],strict=True):
            assert all(ref[c]==trial[c] for c in ref if c!='stream_sha256')
            if ref['stream_sha256']!=trial['stream_sha256']:
                n['streams'] += 1
                category = ('controls' if ref['path'] in ('fixed','dry') else
                            'generated' if ref['family']=='Generated' else 'recorded')
                n[category] += 1
        identity = json.loads((folder/'long/identity.json').read_text())
        assert len(data[key])==2772 and len(data[key])==identity['cases']
        different = sum(r['stream_sha256']!=a['stream_sha256']
                        for r,a in zip(data[key],data['partials'],strict=True))
        digest = sha256((folder/'long/inputs.csv').read_bytes()).hexdigest()
        output.append(dict(stage=key,core=identity['core'],manifest=digest,
                           total=len(data[key]),**n,different_from_partials=different))
    with root.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=output[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('paths',type=Path,nargs=4,metavar='CAPTURE')
    args = parser.parse_args()
    compare(args.out,args.paths)
