"""Verify archived streams and trace identity without rebuilding or using private audio."""
import argparse,csv,gzip,hashlib,json
from itertools import groupby
from pathlib import Path
from review import read

HERE=Path(__file__).resolve().parent

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def audit(out,app,expected):
    build=json.loads((out/'build.json').read_text())
    assert build['probe_sha256']==digest(HERE/'probes.py')
    if app:
        for f,h in build['input_sha256'].items():
            assert digest(app/'app/src/main/cpp'/f)==h,f
    runs=read(out/'streams.csv')
    assert len(runs)==expected==build['identical_streams']
    assert sum(int(r['hops']) for r in runs)==build['matched_frames']
    assert len(build['probes'])==102 and len(build['public_columns'])==82
    with gzip.open(out/'frames.csv.gz','rt') as h:
        rows=csv.DictReader(h)
        assert rows.fieldnames==['trial','after_ms']+build['public_columns'][:50]+build['probes']
        for r,(trial,stream) in zip(runs,groupby(rows,lambda z:z['trial']),strict=True):
            assert trial==r['trial']
            sequence=0
            public=hashlib.sha256()
            before=0
            for f in stream:
                sequence+=1
                assert sequence==int(f['sequence']) and int(f['sample'])>before
                before=int(f['sample'])
                assert not f['analysis_sample'] or f['analysis_sample']==f['sample']
                # Inactive poly slots are default-constructed and checked as part of parity.
                assert f['strings']=='0' and f['mode']=='0'
                raw=','.join(f[k] for k in build['public_columns'][:50])+',0'*32+'\n'
                public.update(raw.encode())
            assert sequence==int(r['hops'])
            assert public.hexdigest()==r['matched_output_sha256'],trial
    print('Verified',build['matched_frames'],'serialized frames across',len(runs),'streams')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--app',type=Path)
    p.add_argument('--streams',type=int,default=906)
    a=p.parse_args()
    audit(a.out,a.app,a.streams)
