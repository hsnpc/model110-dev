"""Integrity and paired-status checks on saved v016 records. No audio or compiler required."""
import argparse
import csv
import gzip
import json
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def confirm(a):
    def data(name):
        return read(a/(name+'.csv'))
    contracts=[]
    for version in ('v015','v016'):
        path=a/f'contracts-{version}.csv.gz'
        with gzip.open(path,'rt') as f:
            c=list(csv.DictReader(f))
        assert len(c)==8282 and all(r['expected_exit']==r['observed_exit'] and r['expected_index']==r['observed_index']
                                      and abs(float(r['expected_target'])-float(r['observed_target']))<1.e-8 for r in c)
        assert Counter(r['observed_exit']for r in c)=={'0':4040,'217':1616,'221':2626}
        contracts.append(c)
    assert contracts[0]==contracts[1]
    assert len(data('bass-trace'))==980 and len(data('bass-replay'))==2591
    effects=data('bass-effect')
    assert sum(int(r['probed'])for r in effects)==2591
    for entry in effects:
        assert int(entry['exposed_near'])<=int(entry['exposed']) and int(entry['probed'])<=int(entry['exposed_near'])
    assert len(data('spectral'))==420
    print('Contracts, bass audit and spectral data checked')
    protected=[]
    for name,n in [('',2280),('guards-',400),('partners-',500),('recorded-',252),('shifted-',252)]:
        x,y=(data(name+v)for v in ('v015','v016'))
        assert len(x)==len(y)==n
        for r,s in zip(x,y):
            assert all(r[k]==s[k]for k in r if k in ('idx','file','family','profile','route','id','prior','goal','pcm_sha256','sr','aim','ref','shape','label'))
            assert len(r['track'])==len(s['track'])
            for z in (r,s):
                assert len(bytes.fromhex(z['output_sha256']))==32
                assert int(z['hit1000' if not name else 'hit'])==int('+++' in z['track'])
                if not name:
                    assert int(z['hit500'])==int(bool(z['third_ms']) and float(z['third_ms'])<500)
                    assert int(z['octave3'])==int('OOO' in z['track'])
                else:
                    assert int(z['suspect3'])==int('GGG' in z['track'])
        changes=sum(r['output_sha256']!=s['output_sha256']for r,s in zip(x,y))
        k='hit' if name else 'hit500'
        gains=sum(s[k]>r[k] for r,s in zip(x,y))
        losses=sum(s[k]<r[k] for r,s in zip(x,y))
        print(name or 'bounds',n,'digest changes',changes,'acquired',gains,'lost',losses)
        if not name:
            assert len(json.loads((a/'changed.json').read_text()))==changes
        else:
            for (scene,prof) in sorted(set((r['scene'],r['profile'])for r in x)):
                pairs=[(r,s)for r,s in zip(x,y)if r['scene']==scene and r['profile']==prof]
                def total(v,key):return sum(int(pair[v][key])for pair in pairs)
                count=dict(panel=name[:-1],scene=scene,profile=prof,n=len(pairs))
                for field in ('hit','suspect3','other3','ghost_frames','blank'):
                    count[field+'_15']=total(0,field)
                    count[field+'_16']=total(1,field)
                count.update(gains=sum(s[k]>r[k]for r,s in pairs),losses=sum(s[k]<r[k] for r,s in pairs),
                         earlier=sum(float(s['third_ms'])<float(r['third_ms']) for r,s in pairs if s['third_ms'] and r['third_ms']),
                         later=sum(float(s['third_ms'])>float(r['third_ms']) for r,s in pairs if s['third_ms'] and r['third_ms']),
                         changed=sum(r['output_sha256']!=s['output_sha256']for r,s in pairs))
                protected.append(count)
    return protected

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE.parents[2]/'validation/v016/bounds')
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    output=confirm(args.out)
    path=args.out/'paired.csv'
    if args.write:
        with path.open('w',newline='')as f:
            w=csv.DictWriter(f,fieldnames=list(output[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(output)
    assert read(path)==[{k:str(v)for k,v in r.items()}for r in output]
