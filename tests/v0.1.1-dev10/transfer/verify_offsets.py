"""Validate the post-hoc trial counts, controls and public stream digests."""
import sys
from pathlib import Path
from hashlib import sha256
from collections import Counter
from compact import data

def validate(out,core9,core10):
    identities={b['build']:b['core']for b in data(out/'builds.csv')}
    assert identities=={k:sha256(fn.read_bytes()).hexdigest() for k,fn in [('dev9',core9),('dev10',core10)]}
    streams=data(out/'streams.csv.gz')
    changes=data(out/'edits.csv.gz') if (out/'edits.csv.gz').exists() else []
    def key(r):
        return tuple(r[k] for k in ('id','path','mode','align27'))
    index={key(r):r for r in streams}
    assert len(index)==len(streams)==648
    assert sum(int(r['original'])for r in streams)==24
    hist=Counter(key(r)for r in changes)
    assert not set(hist)-set(index)
    for k,r in index.items():
        assert hist[k]==int(r['changed'])
        assert (r['dev9']!=r['dev10'])==bool(hist[k])
    trials=data(out/'trials.csv.gz')
    matching=data(out/'own-trials.csv.gz')
    assert len(trials)==2268 and len(matching)==972
    def verify_summary(rows):
        count=Counter((key(r),r['guide'],r['build'])for r in rows)
        assert len(count)==len(rows)and min(count.values())==1
    verify_summary(trials)
    verify_summary(matching)
    flags={(key(r),r['build']):r for r in trials if r['guide']=='dry9'}
    assert len(flags)==len(matching)
    for r in matching:
        f=flags[key(r),r['build']]
        dry=index[r['id'],'dry',r['mode'],r['align27']]
        if r['build']=='dev9' or dry['dev9']==dry['dev10']:
            assert all(r[k]==f[k]for k in r if k!='guide')
    for r in data(out/'own-summary.csv'):
        rows=[s for s in matching if all(s[k]==r[k]for k in ('id','path','build')) and
              (s['original']=='1')==(r['group']=='original')]
        assert len(rows)==int(r['trials'])
        for k in ('arrived','eligible_after','departed','terminal3','hold1','above5','over5_run','shared'):
            assert sum(int(z[k])for z in rows)==int(r[k])
    print('Matched post-hoc alignment pairs',len(streams),'changed streams',len(hist),'changed callbacks',len(changes))

if __name__=='__main__':validate(*map(Path,sys.argv[1:]))
