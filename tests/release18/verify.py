"""Reconstruct aligned comparisons without Android builds, source audio or private recordings."""
from pathlib import Path
import csv
import gzip
import json
import shutil
import subprocess
import sys
import tempfile

import bank18 as b
import local
import rescreen
import precision_review
import summary

O=b.dev/'validation/v018'
OUT=O/'bank'
CORE=json.loads((O/'build/build.json').read_text())['core_sha256']

def same_rows(source, reference):
    assert b.read(source)==b.read(reference),source.name

def validate_field(tmp):
    path=O/'field'
    tmp.mkdir()
    rows=b.read(path/'streams.csv')
    assert len(rows)==81 and sum(int(r['hops']) for r in rows)==405906
    assert {r['core'] for r in rows}=={CORE}
    for name in ('changes.npz','streams.csv'):
        shutil.copyfile(path/name,tmp/name)
    subprocess.run([sys.executable,b.here/'field.py','--verify','--out',tmp],check=True,stdout=subprocess.DEVNULL)
    for f in path.glob('*.csv'):
        if f.name!='lines.csv':
            same_rows(tmp/f.name,f)
    protections=b.read(path/'protections.csv')
    assert len(protections)==51 and all(int(r['met']) for r in protections)
    assert len(b.read(path/'lines.csv'))==18
    assert sum(int(r['held_18']) for r in b.read(path/'endpoints.csv'))==190
    print('Field hashes and endpoint tables reconcile.')

def validate_bank(tmp):
    tmp.mkdir()
    catalog=b.catalog
    assert len(catalog)==len({c['clip_sha256'] for c in catalog.values()})==3247
    assert len({c['family'] for c in catalog.values()})==8
    assert len({c['instrument'] for c in catalog.values()})==71
    changes=b.read(OUT/'changed.csv')
    frames=b.read(OUT/'frames.csv')
    delta={b.key(r):r['after'] for r in changes}
    assert len(delta)==len(changes)
    def paired():
        for r in b.archived():
            raw=b.whole(r)
            y=delta.get(b.key(r),raw)
            j=len(r['early'])
            k=j+len(r['late'])
            yield r,dict(r,early=y[:j],late=y[j:k],end=y[k:])
    b.compare(paired(),tmp,False)
    same_rows(tmp/'changed.csv',OUT/'changed.csv')
    same_rows(tmp/'summary.csv',OUT/'summary.csv')
    ref={r['group']:r for r in b.read(OUT/'reference.csv')}
    for r in b.read(OUT/'summary.csv'):
        assert all(r[k]==v for k,v in ref[r['group']].items())
    assert len(frames)==sum(x!=y for r in changes for x,y in zip(b.whole(r),r['after'],strict=True))
    with gzip.open(OUT/'stream-hashes.csv.gz','rt') as handle:
        hashes={b.key(r):r['sha256'] for r in csv.DictReader(handle)}
    assert len(hashes)==69390
    old={}
    for f in b.ref.glob('*-17.csv'):
        for r in b.read(f):
            old[(r['id'],*f.stem[:-3].split('-'),'0')]=r['sha']
    assert len(old)==32470
    recaptured=b.read(OUT/'recapture.csv')
    assert {k:(v,hashes[k]) for k,v in old.items() if v!=hashes[k]}=={
        (*rescreen.key(r),'0'):(r['old'],r['new']) for r in recaptured}
    measured=b.read(OUT/'measured.csv')
    assert len(measured)==sum(int(r['pitch_changes']) for r in recaptured)
    b.save(tmp/'measured-summary.csv',local.summarize(measured))
    same_rows(tmp/'measured-summary.csv',OUT/'measured-summary.csv')
    shutil.copyfile(OUT/'measured.csv',tmp/'measured.csv')
    shutil.copyfile(OUT/'frames.csv',tmp/'frames.csv')
    precision_review.review(tmp)
    summary.timings(tmp)
    for name in ['families','arrival','common','common-clips','quiet-motion']:
        same_rows(tmp/(name+'.csv'),OUT/(name+'.csv'))
    # Hashes check all shared v018 raw streams. Historical shifted trials retain marks only.
    dense=b.read(OUT/'dense.csv')
    extra={b.key(r):r for r in dense}
    assert len(dense)==len(extra)==2160 and len({r['id'] for r in dense})==24
    assert len(set(extra)&set(hashes))==648 and len(set(extra)|set(hashes))==70902
    for r in dense:
        k=b.key(r)
        assert int(r['archived'])==(k in hashes)
        if k in hashes:assert hashes[k]==r['hash18']
        if k in old:assert old[k]==r['hash17']
    for x,y in paired():
        k=b.key(x)
        if k in extra:
            for label,r in [('17',x),('18',y)]:
                assert b.whole(r)==extra[k]['start'+label]+extra[k]['late'+label]
    for r in b.read(OUT/'dense-summary.csv'):
        if r['group'] not in ('all','additional'):continue
        data=[x for x in dense if r['group']=='all' or x['archived']=='0']
        def s(x,v):
            return x['start'+v]+x['late'+v] if r['period']=='whole' else x[r['period']+v]
        for v in ['17','18']:
            for metric in b.tally(''):
                assert sum(b.tally(s(x,v))[metric] for x in data)==int(r[metric+v])
        assert sum('+++' in s(x,'17') and '+++' not in s(x,'18') for x in data)==int(r['lost'])
    gap=b.read(OUT/'gap.csv')
    assert len(gap)==7339
    assert sum(r['both']=='1' for r in gap)==3862
    assert sum(r['both']=='1' and r['old']=='+' for r in gap)==583
    upright=b.read(OUT/'upright.csv')
    assert len(upright)==90
    for mode in ['standard','strong']:
        sel=[r for r in upright if (r['mode'],r['rate'],r['route'])==(mode,'48000','direct')]
        for v in ['17','18']:
            assert sum(r['late'+v].count('+') for r in sel)==189
    late=rescreen.statistics(b.read(rescreen.PRE/'late-detail.csv'),b.read(OUT/'late18.csv'))
    b.save(tmp/'late-summary.csv',late)
    same_rows(tmp/'late-summary.csv',OUT/'late-summary.csv')
    assert late[2]['runs_17']==60 and late[2]['clips_17']==24
    print('Native classifications, amended positions, matched local checks and dense alignments reconcile.')

def main():
    assert __debug__ and len(CORE)==64
    assert CORE==json.loads((O/'motion/v018/identity.json').read_text())['core']
    assert CORE==b.read(O/'experiments/selection.csv')[-1]['archive']
    assert {r['archive'] for r in b.read(O/'experiments/callback-summary.csv') if r['build']=='full'}=={CORE}
    with tempfile.TemporaryDirectory() as root:
        validate_bank(Path(root)/'bank')
        validate_field(Path(root)/'field')
    print('Confirmed v0.0.18 core',CORE)

if __name__=='__main__':
    main()
