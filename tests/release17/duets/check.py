"""Check the included offline observer evidence without Android builds or external recordings."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path


def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def verified(rows,key):
    index={tuple(row[k]for k in key):row for row in rows}
    assert len(index)==len(rows)
    return index


def frames(path):
    with gzip.open(path,'rt') as f:
        yield from csv.DictReader(f)


def run(root):
    dev=Path(__file__).resolve().parents[3]
    observed={}
    for layer in ('base','stretch'):
        folder=root/layer
        spec=json.loads((folder/'run.json').read_text())
        assert spec['rows']==652 and spec['paired_checks']==376 and spec['prefix_checks']==41
        assert spec['stretch']==(layer=='stretch')
        for name,value in spec['inputs'].items():
            assert hashlib.sha256((dev/name).read_bytes()).hexdigest()==value,name
        roster=load(folder/'roster.csv')
        assert len(roster)==48 and len({r[k]for r in roster for k in ('fixed','moving')})==96
        assert set(Counter(r['family']for r in roster).values())=={6}
        obs=verified(load(folder/'trials.csv'),('name',))
        observed[layer]=obs
        assert len(obs)==len({r['pcm_sha256']for r in obs.values()})==652
        assert Counter(r['source']for r in obs.values())==dict(legacy=108,recorded=96,single=64,stress=192,holdout=192)
        count=Counter()
        active=Counter()
        for f in frames(folder/'frames.csv.gz'):
            k=(f['name'],)
            count[k]+=1
            if float(f['pursuit_hz'])>0:
                assert float(f['votes'])>=2
                active[k]+=1
                assert f['pursuit_hz']in (f['lower_hz'],f['upper_hz'])
        for key,r in obs.items():
            assert count[key]==int(r['n']) and active[key]==int(r['moving'])
            assert int(r['last_n'])==13
            if r['scene']in ('open','cross'):
                assert int(r['endpoint'])==int(int(r['last_right'])>=10)
            else:
                assert r['endpoint']==''
        for r in load(folder/'summary.csv'):
            s=[z for z in obs.values()if z['source']==r['source'] and z['scene']==r['scene'] and
               (r['group']=='all'or r['group']==z['group'])]
            assert len(s)==int(r['n'])
            assert sum(z['endpoint']=='1'for z in s)==int(r['held_correct'])
            assert sum(z['any_motion']=='1'for z in s)==int(r['motion'])
        print(layer,len(obs),'observer cases')
    for k,r in observed['base'].items():
        assert r['pcm_sha256']==observed['stretch'][k]['pcm_sha256']
    sets={}
    for version in ('v016','v017'):
        d=root/version
        if not d.is_dir():
            continue
        spec=json.loads((d/'identity.json').read_text())
        assert hashlib.sha256(Path(__file__).with_name('native.py').read_bytes()).hexdigest()==spec['script']
        data=verified(load(d/'trials.csv'),('name','mode','version'))
        sets[version]=data
        assert len(data)==3*544
        count=Counter((r['name'],r['mode']) for r in frames(d/'frames.csv.gz'))
        assert len(count)==544
        for (name,mode,kind),r in data.items():
            assert count[name,mode]==int(r['frames'])==int(observed['base'][(name,)]['n'])
            assert r['stream_sha256']==data[name,mode,'native']['stream_sha256']
            if kind!='native':
                assert int(r['replacements'])==int(observed[kind][(name,)]['moving'])
        print(version, len(count),'native cases')
    if len(sets)==2:
        assert sets['v016'].keys()==sets['v017'].keys()
        diff=[]
        for k,r in sets['v016'].items():
            new=sets['v017'][k]
            if k[-1]=='native'and new['stream_sha256']!=r['stream_sha256']:
                diff.append((k,r,new))
        print(len(diff),'changed native streams')
        for col in ('held_correct','blank','outside5'):
            delta=[int(new[col]or 0)-int(r[col]or 0)for k,r,new in diff]
            print(col, sum(x>0 for x in delta), 'increased',sum(x<0 for x in delta),'decreased')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    run(p.parse_args().root)
