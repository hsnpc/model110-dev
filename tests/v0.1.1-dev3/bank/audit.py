"""Pair the full dev3 replay with the verified dev2 baseline and inspect changed frequencies."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

from baseline import CORE, OLD, REF, batches, content_hash, ident, read, write
import compare
import natural
import boundary
import preview
import rings


def relabel(old, new):
    # Historical pairing routines use dev1/dev2 for left/right. Rename fields
    # before exporting the new comparisons. No data values are substituted.
    raw = old.read_bytes()
    header, data = raw.split(b'\n',1)
    header = header.replace(b'dev2',b'dev3').replace(b'dev1',b'dev2')
    new.write_bytes(header+b'\n'+data)


def auxiliary(out, dest):
    # All dev2 controls are exactly the archived dev1 tables. Recheck them here.
    hashes, differences = [], []
    for row in read(REF/'control-hashes.csv'):
        source = OLD/row['baseline']
        target = out/row['candidate']
        assert content_hash(source) == row['dev2']
        current = content_hash(target)
        changed = 0
        if current != row['dev2']:
            for i,(before,after) in enumerate(zip(read(source),read(target),strict=True)):
                assert list(before)==list(after)
                if before!=after:
                    changed += 1
                for name in before:
                    if before[name]!=after[name]:
                        differences.append(dict(table=row['candidate'],row=i,column=name,
                                                dev2=before[name],dev3=after[name]))
        hashes.append(dict(table=row['candidate'],dev2=row['dev2'],dev3=current,
                           exact=int(current==row['dev2']),changed_rows=changed))
    write(dest/'control-hashes.csv',hashes)
    write(dest/'control-differences.csv',differences,'table row column dev2 dev3'.split())
    compare.BASE = OLD
    compare.controls(out)
    for name in ('control-groups.csv','control-changes.csv','controls.csv'):
        relabel(out/name,dest/name)
    totals = {r['test']:int(r['trials']) for r in read(out/'controls.csv')}
    assert sum(totals.values()) == 24693
    return sum(totals.values())


def stream_pairs(a, out, dest, core):
    cache = a.root/'lab/cache'/core
    observed = {}
    picked = set(preview.panel())
    changed = {ident(r):r for r in read(out/'changed-streams.csv')}
    jobs = []
    count = 0
    for filename, rows in batches(out/'runs.csv.gz'):
        file = cache/filename
        assert not file.is_symlink() and file.stat().st_nlink==1
        raw = gzip.decompress(file.read_bytes()).strip().split(b'\n\n')
        for r,block in zip(rows,raw,strict=True):
            key = ident(r)
            assert hashlib.sha256(block).hexdigest()==r['sha']
            count += 1
            if key in picked or key in changed:
                observed[key]=np.loadtxt(block.splitlines(),delimiter=',',skiprows=1,ndmin=2)
            if key in changed:
                assert changed[key]['dev2']==r['sha']
                jobs.append((dict(r,sha=changed[key]['dev1']),r['sha']))
    assert count==69390 and len(jobs)==len(changed)
    assert picked <= set(observed)
    assert rings.sha(a.base_core.read_bytes()) == CORE
    pcm = a.root/'lab/pcm'
    players=[rings.player(a.base_app,a.base_core,a.root/'reference'),
             rings.player(a.app,a.root/'native/core.a',a.root/'candidate')]
    statuses = []
    frequencies = []
    with ThreadPoolExecutor(a.jobs) as pool:
        specs = [(r,h,pcm,players) for r,h in jobs]
        for status, edits in pool.map(rings.check,specs):
            assert status['rings1']==status['rings2']
            status.update(dev3=status.pop('dev2'),dev2=status.pop('dev1'),
                          rings_dev2=status.pop('rings1'),rings_dev3=status.pop('rings2'))
            statuses.append(status)
            for r in edits:
                r.update(dev3_hz=r.pop('dev2_hz'),dev2_hz=r.pop('dev1_hz'))
                frequencies.append(r)
    write(dest/'rings.csv',statuses,list(rings.KEY)+
          'family band note dev2 dev3 hops rings_dev2 rings_dev3 ring_changed changes'.split())
    write(dest/'changed.csv',frequencies,list(rings.KEY)+
          'family band note sample ms dev2_hz dev3_hz target_hz delta_cents'.split())
    natural.review(pcm,observed,frequencies,dest)
    boundary.inspect(pcm,dest)
    total_hops=sum(r['hops'] for r in statuses)
    print(len(frequencies),'pitch changes in',len(statuses),'streams with',total_hops,'ring frames',flush=True)
    return count


def family_report(dest):
    # Leave unaffected families visible and keep source counts separate from repeated starts.
    def by_family(table):
        return {r['value']:r for r in read(table) if r['axis']=='family' and r['panel']=='all'}
    left = by_family(REF/'summary.csv')
    right = by_family(dest/'summary.csv')
    assert set(left)==set(right) and len(left)==8
    matched = [r for r in read(dest/'bank-pairs.csv') if r['axis']=='family']
    decay = {(r['kind'],r['value']):int(r['supported'])
             for r in read(dest/'decay.csv') if r['axis']=='family'}
    edits = list(read(dest/'local.csv')) if (dest/'local.csv').exists() else []
    report=[]
    for name in sorted(right):
        a,b = left[name],right[name]
        group=[r for r in matched if r['value']==name]
        local=[r for r in edits if r['family']==name]
        assert all(a[k]==b[k] for k in ('clips','upstream','trials','frames'))
        assert sum(int(r['runs']) for r in group)==int(b['trials'])
        item=dict(family=name,clips=b['clips'],upstream=b['upstream'],trials=b['trials'],frames=b['frames'])
        for k in ('lock','empty','bad_run','oct_run','blank','off'):
            item['dev2_'+k],item['dev3_'+k]=a[k],b[k]
        for k in ('changed_streams','changed_labels','changed_ticks','changed_onsets'):
            item[k]=sum(int(r[k]) for r in group)
        item.update(gaps=decay.get(('blank',name),0),upper_runs=decay.get(('upper',name),0),
                    pitch_edits=len(local),changed_clips=len({r['id'] for r in local}))
        for prefix in ('','window_'):
            supported=[{k:float(r[prefix+k]) for k in ('e2_c','e3_c')}
                       | {'id':r['id']} for r in local if r[prefix+'e2_c']!='']
            stats=natural.statistics(supported,'e2_c','e3_c')
            for k in ('supported','closer','farther','dev2_mae_c','dev3_mae_c','gained_5c','lost_5c'):
                item[prefix+k]=stats[k]
        report.append(item)
    write(dest/'families.csv',report)


def audit(a):
    out = a.root/'results'
    base = a.root/'base'
    dest = a.root/'compact'
    dest.mkdir(exist_ok=True)
    core = rings.sha((a.root/'native/core.a').read_bytes())
    assert core == json.loads((out/'probes/run.json').read_text())['core_sha256']
    assert core == json.loads((out/'acoustic/v018.json').read_text())['core']
    assert core == rings.sha((a.root/'tailbin/core.a').read_bytes())
    assert content_hash(out/'inputs.csv.gz') == content_hash(REF/'inputs.csv.gz')
    receipt=[]
    for row in read(REF/'paired-hashes.csv'):
        table = row['table']
        assert row['dev2']==content_hash(base/'bank'/table)
        val = content_hash(out/table)
        receipt.append(dict(table=table,dev2=row['dev2'],dev3=val,exact=int(row['dev2']==val)))
    write(dest/'paired-hashes.csv',receipt)
    for name in ('inputs.csv.gz','probes/run.json','acoustic/v018.json','paired-change.csv',
                 'summary.csv','decay.csv','bass-summary.csv','level-summary.csv','error-summary.csv'):
        (dest/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(out/name,dest/name)
    compare.BASE = base
    compare.bank(out)
    compare.precision(out)
    for name in ('changed-streams.csv','changed-labels.csv','changed-arrivals.csv',
                 'bank-pairs.csv','guide-changes.csv','guide-summary.csv'):
        relabel(out/name,dest/name)
    aux = auxiliary(out,dest)
    primary = stream_pairs(a,out,dest,core)
    family_report(dest)
    print('Verified direct replays',primary,aux,'core',core,flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for arg in ('root','app','base-app','base-core'):
        p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    audit(p.parse_args())
