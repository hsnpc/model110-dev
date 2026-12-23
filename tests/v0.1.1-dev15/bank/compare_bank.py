"""Compare a full dev15 capture against the digest-verified dev13 and dev14 archives."""
from pathlib import Path
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

from reference import REF, read, write, ident, rings, content_hash, check_base, MAPPING
import compare
import instruments
import direction
import movements
import restoration
import span
import alignments
import excursions
import margins
import offsets
import bass_grid
import edges
from recapture import TAGS, PAST


def relabel(src, dest, names):
    for name in names:
        head, body=(src/name).read_bytes().split(b'\n',1)
        head=head.replace(b'dev1',b'dev9').replace(b'dev2',b'dev15')
        (dest/name).write_bytes(head+b'\n'+body)


def controls(root):
    src=root/'results'
    dest=root/'compact'
    compare.BASE=root/'base'
    compare.controls(src)
    relabel(src,dest,['controls.csv','control-groups.csv','control-changes.csv'])
    assert sum({r['test']:int(r['trials'])for r in read(dest/'controls.csv')}.values())==24693
    versions=[]
    for records in zip(*(read(f/'controls.csv')for f in [*PAST.values(),dest]),strict=True):
        row={k:records[0][k] for k in ['test','trials','metric']}
        for tag,part in zip(TAGS,records):
            assert all(row[k]==part[k]for k in ['test','trials','metric'])
            row[tag]=part[tag]
            row[tag+'_changed_sequences']=part['changed_sequences']
        versions.append(row)
    write(dest/'control-versions.csv',versions)
    columns=['table','row','column','dev9','dev15']
    diffs=[]
    hashes=[]
    for item in read(REF/'control-hashes.csv'):
        name=item['table']
        left,right=root/'base'/MAPPING[name],src/name
        new=content_hash(right)
        assert content_hash(left)==item['dev9']
        same=item['dev9']==new
        changes=0
        if not same:
            for i,(a,b) in enumerate(zip(read(left),read(right),strict=True)):
                if a==b:continue
                changes+=1
                assert list(a)==list(b)
                for k,x in a.items():
                    if x!=b[k]:
                        diffs.append(dict(table=name,row=i,column=k,dev9=x,dev15=b[k]))
        hashes.append(dict(table=name,dev9=item['dev9'],dev15=new,exact=int(same),changed_rows=changes))
    assert len(hashes)==16
    write(dest/'control-hashes.csv',hashes)
    write(dest/'control-differences.csv',diffs,columns)
    candidates={}
    for tag,base in zip(TAGS,[*PAST.values(),dest]):
        for r in read(base/'control-differences.csv'):
            key=tuple(r[k] for k in columns[:3])
            row=candidates.setdefault(key,dict(zip(columns,key))|dict.fromkeys(TAGS,r['dev9']))
            row[tag]=r[tag]
    write(dest/'control-edits.csv',list(candidates.values()),columns[:3]+TAGS)
    print('Controls',len(diffs),'field changes vs common reference',flush=True)


def version_inputs(root):
    out=root/'results'
    dest=root/'compact'
    core=rings.sha((root/'native/core.a').read_bytes())
    assert core==json.loads((out/'probes/run.json').read_text())['core_sha256']
    assert core==json.loads((out/'acoustic/v018.json').read_text())['core']
    assert core==rings.sha((root/'tailbin/core.a').read_bytes())
    assert content_hash(out/'inputs.csv.gz')==content_hash(REF/'inputs.csv.gz')
    check_base(root/'base/bank')
    receipts=[]
    for r in read(REF/'paired-hashes.csv'):
        sha=content_hash(out/r['table'])
        receipts.append(dict(table=r['table'],dev9=r['dev9'],dev15=sha,exact=int(sha==r['dev9'])))
    assert len(receipts)==9
    write(dest/'paired-hashes.csv',receipts)
    for name in ('inputs.csv.gz','probes/run.json','acoustic/v018.json','summary.csv','decay.csv',
                 'bass-summary.csv','level-summary.csv','error-summary.csv'):
        (dest/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(out/name,dest/name)
    compare.BASE=root/'base'
    compare.bank(out)
    compare.precision(out)
    relabel(out,dest,['changed-streams.csv','changed-labels.csv','changed-arrivals.csv',
                      'bank-pairs.csv','guide-changes.csv','guide-summary.csv'])
    assert {ident(r)for r in read(dest/'changed.csv')}=={ident(r)for r in read(dest/'changed-streams.csv')}
    offsets.score(root,dest,core)


def recognition(root):
    dest=root/'compact'
    instruments.compare(root/'base/bank',root/'results',dest)
    fields='lock empty bad_run oct_run by_150 by_250 by_500 continuous_note late_wrong_run late_octave_run late_blank_run'.split()
    rows=[]
    for items in zip(*(read(f/'instrument-pairs.csv')for f in [*PAST.values(),dest]),strict=True):
        row={k:items[0][k] for k in ('axis','family','value','clips','starts','frames','fixed_followup')}
        for tag,r in zip(TAGS,items,strict=True):
            assert all(row[k]==r[k]for k in ('axis','family','value','clips','starts','frames','fixed_followup'))
            row.update({tag+'_'+k:r[tag+'_'+k] for k in fields})
        rows.append(row)
    assert sum(r['axis']=='instrument'for r in rows)==71
    write(dest/'three-versions.csv',rows)


def ticks(dest):
    lookup={}
    for tag,base in zip(TAGS,[*PAST.values(),dest]):
        for r in read(base/'all-starts-changes.csv'):
            key=ident(r)+(r['tick'],)
            stats=lookup.setdefault(key,{k:r[k] for k in (*rings.KEY,'tick','sample','family','instrument','note')}|
                               {'baseline':float(r['dev9_c'])}|dict.fromkeys(TAGS,float(r['dev9_c'])))
            assert stats['baseline']==float(r['dev9_c']) and stats['sample']==r['sample']
            stats[tag]=float(r[tag+'_c'])
    updates=[r for r in lookup.values()if r['dev14']!=r['dev15']]
    write(dest/'ticks.csv',list(lookup.values()))
    totals=[]
    for tol in (1,5):
        row=dict(tolerance=tol,changed=len(updates))
        for tag,base in zip(TAGS,[*PAST.values(),dest]):
            a=next(r for r in read(base/'all-starts.csv') if r['axis']=='total')
            b=next(r for r in read(base/'all-starts-timing.csv') if r['axis']=='total' and int(r['tolerance'])==tol)
            for k in ['ticks','missing']:
                assert row.setdefault(k,int(a[k]))==int(a[k])
            for k in ['segments','followup']:
                assert row.setdefault(k,int(b[k]))==int(b[k])
            row[tag+'_within']=int(a[tag+'_within_'+str(tol)])
            for k in ['arrived','departure','continuous']:
                row[tag+'_'+k]=int(b[tag+'_'+k])
        pairs=[(abs(q['dev14']),abs(q['dev15']))for q in updates]
        row.update(closer=sum(x>y for x,y in pairs),farther=sum(y>x for x,y in pairs),
                   gained=sum(x>tol>=y for x,y in pairs),lost=sum(y>tol>=x for x,y in pairs))
        assert row['dev15_within']-row['dev14_within']==row['gained']-row['lost']
        totals.append(row)
    write(dest/'tick-summary.csv',totals)


def bass(root):
    core=rings.sha((root/'native/core.a').read_bytes())
    bass_grid.scan(root,root/'lab/cache'/core,False)
    dest=root/'compact'
    merged=[]
    for items in zip(*(read(f/'bass-grid.csv')for f in [*PAST.values(),dest]),strict=True):
        keys='axis value windows guide starts supported_starts probes missing tracked'.split()
        row={k:items[0][k]for k in keys}
        for tag,r in zip(TAGS,items):
            assert all(row[k]==r[k]for k in keys)
            row.update({k:v for k,v in r.items()if k.startswith(tag+'_')})
        merged.append(row)
    write(dest/'low-notes.csv',merged)


def run(root):
    jobs=int(os.environ.get('JOBS','4'))
    dest=root/'compact'
    with ProcessPoolExecutor(jobs) as pool:
        work=[pool.submit(f,root)for f in (version_inputs,margins.summarize,direction.run,recognition,controls,bass,edges.compare,span.report,alignments.report)]
        for task in work:
            task.result()
    excursions.report(dest)
    ticks(dest)
    movements.summarize(dest)
    restoration.report(dest)
    import receipt
    receipt.report()


if __name__=='__main__':
    run(Path(sys.argv[1]))
