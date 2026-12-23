"""Compare dev13 frequency, labels, onset and all four harmonic tracks with dev9."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import gzip
import json
import math
import shutil

import numpy as np
from reference import CORE, OLD, REF, baseline, batches, check_base, content_hash, ident, read, write
import compare
import natural
import boundary
from statistics import median
import rings
from displacements import score
from peaks import partials


def relabel(root, dest, names):
    # Legacy pairing tools write dev1 and dev2 for the two input columns.
    for name in names:
        header, body = (root/name).read_bytes().split(b'\n',1)
        header=header.replace(b'dev1',b'dev9').replace(b'dev2',b'dev13')
        (dest/name).write_bytes(header+b'\n'+body)


def controls(out, dest):
    mapping={r['candidate']:r['baseline'] for r in read(baseline.REF/'control-hashes.csv')}
    hashes, diffs, range_changes = [], [], []
    for r in read(REF/'control-hashes.csv'):
        table=r['table']
        left=out.parent/'base'/mapping[table]
        right=out/table
        assert content_hash(left)==r['dev9']
        sha=content_hash(right)
        changes=0
        if sha!=r['dev9']:
            for i,(a,b) in enumerate(zip(read(left),read(right),strict=True)):
                assert list(a)==list(b)
                changes+=int(a!=b)
                if table=='probes/frames.csv.gz' and a!=b:
                    assert all(a[k]==b[k] for k in a if k!='hz')
                    x,y=float(a['hz']),float(b['hz'])
                    assert x>0 and y>0
                    range_changes.append({k:a[k] for k in a if k!='hz'}|
                        dict(row=i,dev9_hz=x,dev13_hz=y,change_c=1200*math.log2(y/x)))
                for name in a:
                    if a[name]!=b[name]:
                        diffs.append(dict(table=table,row=i,column=name,dev9=a[name],dev13=b[name]))
        hashes.append(dict(table=table,dev9=r['dev9'],dev13=sha,exact=int(r['dev9']==sha),changed_rows=changes))
    write(dest/'control-hashes.csv',hashes)
    write(dest/'control-differences.csv',diffs,'table row column dev9 dev13'.split())
    if range_changes:
        write(dest/'range-edits.csv',range_changes)
    compare.BASE = out.parent/'base'
    compare.controls(out)
    relabel(out,dest,['control-groups.csv','control-changes.csv','controls.csv'])
    n=sum({r['test']:int(r['trials']) for r in read(out/'controls.csv')}.values())
    assert n==24693


def pitch_guides(folder, dest, edits, observed):
    @lru_cache(maxsize=10)
    def signal(clip):
        return np.fromfile(folder/(clip+'-48000-direct'),dtype='<f4')[24000:].astype(float)

    @lru_cache(maxsize=4096)
    def guides(clip, t):
        nominal=440*2**((int(compare.suite.catalog[clip]['midi'])-69)/12)
        long=score.reference(clip,round(t,4),nominal,signal(clip))['guide']
        short=partials(signal(clip),t,nominal)
        root=short.get(1)
        count=sum(abs(natural.cents(v,root))<=5 for v in short.values()) if root else 0
        return long, root if count>=2 else None, count

    at=defaultdict(dict)
    rows=[]
    edges=[]
    for e in edits:
        at[ident(e)][int(e['sample'])]=e
        clip=e['id']
        t=1000*((int(e['sample'])-int(e['pad']))/int(e['rate'])-.5)
        hop=1000*(1050/44100 if e['rate']=='44100' else 1144/48000)
        detail=e.copy()
        for prefix,dt in [('',0),('center_',1.5*hop)]:
            long,short,count=guides(clip,t-dt)
            detail[prefix+'orders']=count
            for src,f in [('long',long),('short',short)]:
                detail[prefix+src+'_hz']=f or ''
                for version in ('dev9','dev13'):
                    detail[prefix+src+'_'+version]=natural.cents(e[version+'_hz'],f) if f else ''
        rows.append(detail)
        # Only for clip boundaries. Check consistency of three or more upper
        # orders across each pair of shorter analysis widths.
        if t<80 or t>float(compare.suite.catalog[clip]['available_ms'])-80:
            center=round(48*t)
            nominal=440*2**((int(compare.suite.catalog[clip]['midi'])-69)/12)
            spectra={n:boundary.spectrum(signal(clip),center,n,nominal) for n in (12,16,18)}
            for a,b in [(12,16),(16,18)]:
                l,r=spectra[a],spectra[b]
                vals={i:math.sqrt(l[i]*r[i]) for i in l.keys() & r.keys()
                      if abs(natural.cents(l[i],r[i]))<=5}
                if not vals:
                    continue
                f=median(vals.values())
                paired=[v for v in vals.values() if abs(natural.cents(v,f))<=5]
                ref=median(paired) if len(paired)>=3 else None
                edges.append(dict(**e,left_ms=a,right_ms=b,
                               **{f'order{k}':vals.get(k,'') for k in range(2,6)},
                               count=len(paired),guide_hz=ref or '',
                               dev9_c=natural.cents(e['dev9_hz'],ref) if ref else '',
                               dev13_c=natural.cents(e['dev13_hz'],ref) if ref else ''))
    if edges:
        write(dest/'edges.csv',edges)

    summary=[]
    if rows:
        write(dest/'local.csv',rows)
    groups=defaultdict(list)
    for e in rows:
        groups['all','all'].append(e)
        for key in ('family','id','mode','rate','route','band'):
            groups[key,e[key]].append(e)
    for (axis,value),items in groups.items():
        for prefix in ['long','short','center_long','center_short']:
            group=[r for r in items if r[prefix+'_hz']]
            stats=natural.statistics(group,prefix+'_dev9',prefix+'_dev13')
            summary.append(dict(axis=axis,value=value,guide=prefix,changed=len(items),
                        **{k.replace('dev3','dev13').replace('dev2','dev9'):v for k,v in stats.items()}))
    if summary:
        write(dest/'local-summary.csv',summary)
        print('Guide checks',summary[:4])
    events=[]
    for key,items in at.items():
        data=observed[key]
        x,y=data[:,2].copy(),data[:,2]
        for i,n in enumerate(data[:,0].astype(int)):
            if n in items:
                assert items[n]['dev13_hz']==y[i]
                x[i]=items[n]['dev9_hz']
        for seq in natural.contiguous(np.flatnonzero(x!=y)):
            lo,hi=seq[0]-1,seq[-1]+1
            valid=lo>=0 and hi<len(data) and min(y[lo:hi+1])>0 and len(np.unique(data[lo:hi+1,3]))==1
            def excursion(f):
                if not valid:
                    return ''
                a,b=sorted((f[lo],f[hi]))
                return max(natural.cents(max(f[lo:hi+1]),b),natural.cents(a,min(f[lo:hi+1])))
            events.append(dict(zip(rings.KEY,key))|dict(first=int(data[lo+1,0]),last=int(data[hi-1,0]),
                        frames=len(seq),supported=int(valid),dev9_c=excursion(x),dev13_c=excursion(y)))
    if events:
        write(dest/'excursions.csv',events)


def inspect(a,out,dest,core):
    cache=a.root/'lab/cache'/core
    changes={ident(r):r for r in read(out/'changed-streams.csv')}
    jobs=[]
    observed={}
    count=0
    pcm=a.root/'lab/pcm'
    assert rings.sha(a.base_core.read_bytes())==CORE
    players=[rings.player(a.base_app,a.base_core,a.root/'reference'),
             rings.player(a.app,a.root/'native/core.a',a.root/'candidate')]
    for name,rows in batches(out/'runs.csv.gz'):
        f=cache/name
        assert not f.is_symlink() and f.stat().st_nlink==1
        chunks=gzip.decompress(f.read_bytes()).strip().split(b'\n\n')
        for r,raw in zip(rows,chunks,strict=True):
            assert rings.sha(raw)==r['sha']
            count+=1
            k=ident(r)
            if k in changes:
                assert changes[k]['dev2']==r['sha']
                jobs.append((dict(r,sha=changes[k]['dev1']),r['sha'],pcm,players))
                observed[k]=np.loadtxt(raw.splitlines(),delimiter=',',skiprows=1,ndmin=2)
    assert count==69390 and len(jobs)==len(changes)
    checks,edits=[],[]
    with ThreadPoolExecutor(a.jobs) as pool:
        for status,deltas in pool.map(rings.check,jobs):
            status.update(dev9=status.pop('dev1'),dev13=status.pop('dev2'),
                          rings_dev9=status.pop('rings1'),rings_dev13=status.pop('rings2'))
            checks.append(status)
            for e in deltas:
                e.update(dev9_hz=e.pop('dev1_hz'),dev13_hz=e.pop('dev2_hz'))
                edits.append(e)
    write(dest/'rings.csv',checks,list(rings.KEY)+'family band note dev9 dev13 hops rings_dev9 rings_dev13 ring_changed changes'.split())
    write(dest/'changed.csv',edits,list(rings.KEY)+'family band note sample ms dev9_hz dev13_hz target_hz delta_cents'.split())
    print('Pitch changes',len(edits),'streams',len(checks),'ring callbacks',sum(r['hops'] for r in checks),flush=True)
    pitch_guides(pcm,dest,edits,observed)
    groups=[]
    left={r['value']:r for r in read(REF/'summary.csv') if r['panel']=='all' and r['axis']=='family'}
    pairs=list(read(dest/'bank-pairs.csv'))
    for r in read(dest/'summary.csv'):
        if r['panel']!='all' or r['axis']!='family':
            continue
        family=r['value']
        v=left[family]
        part=[p for p in pairs if p['axis']=='family' and p['value']==family]
        item=dict(family=family,trials=r['trials'],clips=r['clips'],upstream=r['upstream'],frames=r['frames'])
        for k in ('lock','empty','bad_run','oct_run','blank','off'):
            item['dev9_'+k],item['dev13_'+k]=v[k],r[k]
        for k in ('changed_streams','changed_labels','changed_ticks','changed_onsets'):
            item[k]=sum(int(p[k]) for p in part)
        item['pitch_edits']=sum(e['family']==family for e in edits)
        groups.append(item)
    assert len(groups)==8 and sum(int(r['trials']) for r in groups)==69390
    write(dest/'families.csv',groups)


def audit(a):
    out=a.root/'results'
    dest=a.root/'compact'
    dest.mkdir(exist_ok=True)
    core=rings.sha((a.root/'native/core.a').read_bytes())
    assert core==json.loads((out/'probes/run.json').read_text())['core_sha256']
    assert core==json.loads((out/'acoustic/v018.json').read_text())['core']
    assert core==rings.sha((a.root/'tailbin/core.a').read_bytes())
    assert content_hash(out/'inputs.csv.gz')==content_hash(REF/'inputs.csv.gz')
    check_base(a.root/'base/bank')
    receipt=[]
    for r in read(REF/'paired-hashes.csv'):
        v=content_hash(out/r['table'])
        receipt.append(dict(table=r['table'],dev9=r['dev9'],dev13=v,exact=int(v==r['dev9'])))
    write(dest/'paired-hashes.csv',receipt)
    for name in ('inputs.csv.gz','probes/run.json','acoustic/v018.json','paired-change.csv',
                 'summary.csv','decay.csv','bass-summary.csv','level-summary.csv','error-summary.csv'):
        (dest/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(out/name,dest/name)
    compare.BASE=a.root/'base'
    compare.bank(out)
    compare.precision(out)
    relabel(out,dest,['changed-streams.csv','changed-arrivals.csv','changed-labels.csv',
                      'bank-pairs.csv','guide-changes.csv','guide-summary.csv'])
    controls(out,dest)
    inspect(a,out,dest,core)
    import limits
    limits.assess(a.root,dest,a.jobs)
    import low_partials
    low_partials.compare(a.root,dest)
    low_partials.compare(a.root,dest,all_registers=True)
    import piano_fit
    piano_fit.compare(a.root,dest)
    import instability
    instability.changes(a.root,dest,core)
    import changed_clips
    changed_clips.by_clip(dest)
    import stability
    stability.measure(a.root,dest,core)
    if next(read(dest/'changed.csv'), None):
        import crossings
        crossings.compare(a.root,dest)
    import returns
    returns.compare(a.root,dest,core)
    import offsets
    offsets.score(a.root,dest,core)
    import instruments
    instruments.compare(a.root/"base/bank",out,dest)
    print('Verified 69,390 primary and 24,693 auxiliary trials. Native core',core,flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for arg in ['root','app','base-app','base-core']:
        p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    audit(p.parse_args())
