"""Validate candidate identities and both recorded-note schedules without any audio."""
from collections import Counter
import argparse
import csv
import gzip
import shutil
import tempfile

from plateau_score import score
from pathlib import Path

from freeze import manifest
from trials import GROUPS, PATHS, PROFILES, DEV, SIZES, read, sha


def rows(file):
    with gzip.open(file,'rt',encoding='utf-8') as f:
        return list(csv.DictReader(f))


def audit_freeze(out,core):
    data=read(out/'freeze.csv')
    assert len(data)==3 and {r['panel'] for r in data}=={'historical','baseline','confirm'}
    edits=read(out/'freeze-streams.csv') if (out/'freeze-streams.csv').exists() else []
    for row in data:
        name=row['panel']
        assert row['final_core']==core
        if name=='historical':
            streams=rows(out/name/'streams.csv.gz')
            field='dev4'
        else:
            streams=read(out/name/'streams.csv')
            field='raw4'
        assert int(row['streams'])==len(streams)
        assert int(row['callbacks'])==sum(int(r['frames']) for r in streams)
        changes=[r for r in edits if r['panel']==name]
        assert len(changes)==int(row['streams_changed'])
        old={tuple(r[k] for k in ('key','mode','path')):r for r in changes}
        assert len(old)==len(changes)
        for r in streams:
            r['raw']=r[field]
        assert manifest(streams)==row['final_digest']
        for r in streams:
            key=tuple(r[k] for k in ('key','mode','path'))
            if key in old:
                change=old.pop(key)
                assert r[field]==change['final']
                r['raw']=change['first']
        assert not old
        assert manifest(streams)==row['first_digest']
    print('Verified both dev4 candidate digests')


def audit_plateau(out,cores,used):
    here=out/'plateau'
    q=read(here/'plan.csv')
    assert len(q)==8
    assert len(used|{r['original'] for r in q})==len(used)+8
    assert len({r['family'] for r in q})==8
    assert sum(int(r['prior']) for r in q)==1
    assert [r['core'] for r in read(here/'builds.csv')]==cores
    assert sha((here/'plan.csv').read_bytes())=='d8948ae81f1c036e214f6212bb5c008886920b2bfee2d02b2e6c3cd62e4462e2'
    streams=read(here/'streams.csv')
    assert len(streams)==48
    assert len({s['pcm'] for s in streams})==16
    assert all(s['plan']==sha((here/'plan.csv').read_bytes()) for s in streams)
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        for file in ['builds.csv','plan.csv','streams.csv','callbacks.npz']:
            shutil.copyfile(here/file,tmp/file)
        score(tmp)
        for file in ['summary.csv','windows.csv','holds.csv','changes.csv']:
            assert (tmp/file).exists()==(here/file).exists()
            if (tmp/file).is_file():
                assert (tmp/file).read_bytes()==(here/file).read_bytes()
    print('Verified all 48 plateau captures and regenerated all three reference tables')


def audit(out):
    old=DEV/'validation/v0.1.1-dev3/holdout'
    prior=out/'historical'
    baseline=read(old/'dev3-build.csv')[0]
    sig=read(prior/'builds.csv')
    assert sig[0]['core']==baseline['core']
    assert sig[0]['generator']==sig[1]['generator']==baseline['generator']
    assert (old/'dev3-summary.csv').read_bytes()==(prior/'dev3-summary.csv').read_bytes()
    oldkeys=read(old/'dev3-streams.csv')
    hist=rows(prior/'streams.csv.gz')
    assert len(hist)==2646
    for expected,new in zip(oldkeys,hist,strict=True):
        assert expected.pop('raw_sha')==new.pop('dev3')
        assert len(new.pop('dev4'))==64 and new==expected
    diffs=rows(prior/'frames.csv.gz')
    assert len(diffs)==len(hist)
    for row in read(prior/'comparison.csv'):
        if row['family']!='ALL':
            continue
        subset=[r for r in diffs if (r['panel'],r['path'])==(row['panel'],row['path'])]
        assert len(subset)==int(row['trials'])
        for field in ('frames','changed','target','power','lost','gained','new_coarse','old_coarse'):
            assert sum(int(s[field]) for s in subset)==int(row[field])
    used=set()
    excerpts=set()
    for name in GROUPS:
        panel=out/name
        plan=read(panel/'plan.csv')
        materials=read(panel/'builds.csv')
        assert [r['core'] for r in materials]==[r['core'] for r in sig]
        assert all(r['generator']==sha((Path(__file__).parent/'trials.py').read_bytes()) for r in materials)
        assert all(r['plan']==sha((panel/'plan.csv').read_bytes()) for r in materials)
        assert {x['panel'] for x in plan}=={name} and len(plan)==32
        assert all(int(v['key'])==i for i,v in enumerate(plan))
        assert len({v['family'] for v in plan})==8
        assert set(Counter(v['family'] for v in plan).values())=={4}
        assert Counter(float(v['amp']) for v in plan)=={v*s:2 for s in (-1,1) for v in SIZES}
        assert Counter(int(v['rate']) for v in plan)=={44100:16,48000:16}
        assert set(int(v['align']) for v in plan)==set(range(9))
        for row in plan:
            assert row['original'] not in used
            assert row['clip_sha'] not in excerpts
            used.add(row['original'])
            excerpts.add(row['clip_sha'])
        streams=read(panel/'streams.csv')
        assert len(streams)==384
        assert {(r['key'],r['mode'],r['path']) for r in streams}=={
            (row['key'],mode,path) for row in plan for mode in PROFILES for path in PATHS}
        for row in plan:
            for path in PATHS:
                assert len({q['pcm'] for q in streams if q['key']==row['key'] and q['path']==path})==1
        trials=rows(panel/'paired.csv.gz')
        assert len(trials)==1008
        early=rows(panel/'release.csv.gz')
        assert len(early)==384
        for group in read(panel/'release-summary.csv'):
            sub=[t for t in early if all(t[k]==group[k] for k in ('path','guide'))]
            assert len(sub)==int(group['trials'])
            for field in ('shared','gain_half','lose_half','earlier','later'):
                assert sum(int(s[field]) for s in sub)==int(group[field])
            for suffix in ('_dev3','_dev4'):
                for field in ('early','pairs','half','adjacent','opposing5','step5'):
                    assert sum(int(s[field+suffix]) for s in sub)==int(group[field+suffix])
                if int(group['shared']):
                    mae=sum(float(s['mae_sum'+suffix]) for s in sub)/int(group['shared'])
                    assert abs(mae-float(group['shared_mae'+suffix]))<1e-10
        edits=read(panel/'changes.csv') if (panel/'changes.csv').is_file() else []
        assert len(edits)==sum(int(t['pitch']) for t in streams)
        for group in read(panel/'summary.csv'):
            if group['axis']!='all':
                continue
            sub=[t for t in trials if all(t[k]==group[k] for k in ('path','follow','guide'))]
            assert len(sub)==int(group['trials'])
            for suffix in ['_dev3','_dev4']:
                for key in ['n','missing','paired','arrival','departed','eligible','hold1','hold5','strict']:
                    assert sum(int(t[key+suffix]) for t in sub)==int(group[key+suffix])
                assert int(group['departed'+suffix])<=int(group['eligible'+suffix])<=int(group['arrival'+suffix])
        print(name,len(streams),'streams',len(edits),'changed pitch observations')
    if (out/'freeze.csv').is_file():
        audit_freeze(out,sig[1]['core'])
        if (out/'plateau/streams.csv').is_file():
            cores=[sig[0]['core'],read(out/'freeze.csv')[0]['first_core'],sig[1]['core']]
            audit_plateau(out,cores,used)
    print('Verified',len(used),'new source slots and',len(hist),'historical input digests')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    audit(p.parse_args().out)
