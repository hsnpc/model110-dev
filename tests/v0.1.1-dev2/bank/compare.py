"""Compare the new native host replay with the frozen dev1 archive by exact key."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

DEV = Path(__file__).resolve().parents[3]
BASE = DEV/'validation/v0.1.1-dev1'
sys.path.insert(0, str(DEV/'tests/release18'))
import bank18 as suite


def read(f):
    with (gzip.open(f,'rt') if f.suffix=='.gz' else f.open()) as fd:
        yield from csv.DictReader(fd)


def content_hash(f):
    raw = f.read_bytes()
    return hashlib.sha256(gzip.decompress(raw) if f.suffix=='.gz' else raw).hexdigest()


def write(f, rows, fields=None):
    if fields is None:
        fields = list(rows[0])
    with f.open('w',newline='') as fd:
        w=csv.DictWriter(fd,fields,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def ident(r):
    return tuple(r[k] for k in ('panel','id','rate','route','mode','pad'))


def bank(output):
    deltas = defaultdict(Counter)
    mismatches=[]
    labels=[]
    hashes=[]
    old=read(BASE/'bank/runs.csv.gz')
    new=read(output/'runs.csv.gz')
    for a,b in zip(old,new,strict=True):
        assert ident(a)==ident(b)
        assert a['upstream']==b['upstream']
        x,y = suite.whole(a),suite.whole(b)
        assert len(x)==len(y)
        changed=a['sha']!=b['sha']
        if changed:
            hashes.append({**dict(zip(('panel','id','rate','route','mode','pad'),ident(a))),
                           'dev1':a['sha'],'dev2':b['sha']})
        if x!=y:
            assert changed
            labels.append(dict(hashes[-1],old=x,new=y))
        if a['first_ms']!=b['first_ms']:
            mismatches.append(dict(hashes[-1],before=a['first_ms'],after=b['first_ms']))
        shift=[(m,n) for m,n in zip(x,y,strict=True) if m!=n]
        p=a['panel']
        summary=[('all','total','all'),(p,'total','all')]
        for tag in ('family','band','mode','route','rate','source'):
            summary.append((p,tag,a[tag]))
        for tag in summary:
            c=deltas[tag]
            c['runs']+=1
            c['frames']+=len(x)
            c['changed_streams']+=changed
            c['changed_labels']+=(x!=y)
            c['changed_onsets']+=(a['first_ms']!=b['first_ms'])
            c['changed_ticks']+=len(shift)
            c['lost_good']+=sum(m=='+' for m,n in shift)
            c['gained_good']+=sum(n=='+' for m,n in shift)
            c['new_blank']+=sum(n=='-' for m,n in shift)
            c['new_wrong']+=sum(n not in '+-' and m in '+-' for m,n in shift)
    assert deltas['all','total','all']['runs']==69390
    write(output/'bank-pairs.csv',[dict(panel=p,axis=axis,value=value,**values)
                                   for (p,axis,value),values in sorted(deltas.items())])
    columns=['panel','id','rate','route','mode','pad','dev1','dev2']
    write(output/'changed-streams.csv',hashes,columns)
    write(output/'changed-labels.csv',labels,columns+['old','new'])
    write(output/'changed-arrivals.csv',mismatches,columns+['before','after'])
    print('bank',dict(deltas['all','total','all']),flush=True)
    return hashes


def precision(output):
    ticks=[]
    summaries=[]
    for table in ('errors.csv.gz','bass-errors.csv.gz'):
        groups=defaultdict(list)
        a=read(BASE/'bank'/table)
        b=read(output/table)
        for old,new in zip(a,b,strict=True):
            assert all(old[k]==new[k] for k in old if k not in ('hz','error'))
            if old['error']==new['error']:
                continue
            assert old['error'] and new['error']
            pair=(float(old['error']),float(new['error']))
            c=suite.catalog[old['id']]
            ticks.append(dict(id=old['id'],tick=old['tick'],ms=old['ms'],rate=old['rate'],route=old['route'],
                              mode=old['mode'],family=c['family'],note=c['note'],band=c['band'],
                              source=old.get('kind','spectral'),dev1_c=pair[0],dev2_c=pair[1]))
            for tag,value in [('total','all'), ('family',c['family']), ('band',c['band']), ('mode',old['mode'])]:
                groups[tag,value].append(pair)
        for (axis,value),pairs in sorted(groups.items()):
            a,b=np.abs(np.array(pairs)).T
            row=dict(table=table,axis=axis,value=value,ticks=len(pairs),
                     lower_error=int((b<a).sum()),higher_error=int((b>a).sum()),
                     dev1_mae=round(float(np.mean(a)),5),dev2_mae=round(float(np.mean(b)),5))
            for n in [1,5]:
                row['gained_'+str(n)]=int(((a>n)&(b<=n)).sum())
                row['lost_'+str(n)]=int(((a<=n)&(b>n)).sum())
            summaries.append(row)
    write(output/'guide-changes.csv',ticks,'id tick ms rate route mode family note band source dev1_c dev2_c'.split())
    write(output/'guide-summary.csv',summaries,
          'table axis value ticks lower_error higher_error dev1_mae dev2_mae gained_1 lost_1 gained_5 lost_5'.split())
    print('precision',[r for r in summaries if r['axis']=='total'],flush=True)


def controls(output):
    pairs=[]
    diffs=[]
    groups=[]
    def assess(group, before, after, keys, track='track', metrics=''):
        a=list(read(before))
        b=list(read(after))
        assert len(a) == len(b)
        changes=0
        keys=keys.split()
        for i,(r,t) in enumerate(zip(a,b,strict=True)):
            assert all(r[k]==t[k] for k in keys),(group,i)
            for k in ('pcm','pcm_sha256'):
                if k in r:
                    assert r[k]==t[k],(group,i,k)
            if r[track]!=t[track]:
                changes+=1
                diffs.append(dict(test=group,row=i,key=' '.join(r[k] for k in keys),old=r[track],new=t[track]))
        for k in metrics.split():
            z=[(int(u[k]),int(v[k])) for u,v in zip(a,b,strict=True)]
            pairs.append(dict(test=group,trials=len(a),changed_sequences=changes,metric=k,
                              dev1=sum(i for i,j in z),dev2=sum(j for i,j in z),
                              up=sum(j>i for i,j in z),down=sum(j<i for i,j in z)))
        axes = {
            'range': ('suite','mode','rate','reference','detuning'),
            'acoustic': ('panel','profile','route','shape','ref','family'),
            'levels': ('family','band','mode','db'),
            'runs': ('group','mode'),
        }.get(group,())
        for axis in axes:
            buckets=defaultdict(list)
            for old,new in zip(a,b,strict=True):
                if axis=='reference':
                    ref=float(old['a4'])
                    value='low' if ref==390 else 'high' if ref==490 else '440' if ref==440 else 'other'
                elif axis=='detuning':
                    distance=abs(float(old['shift']))
                    value='zero' if distance==0 else 'semitone' if distance%100==0 else 'fractional'
                else:
                    value=old[axis]
                    assert value==new[axis]
                buckets[value].append((old,new))
            for value,subset in sorted(buckets.items()):
                edited=sum(x[track]!=y[track] for x,y in subset)
                for metric in metrics.split():
                    data=[(int(x[metric]),int(y[metric])) for x,y in subset]
                    groups.append(dict(test=group,axis=axis,value=value,trials=len(subset),
                                       changed_sequences=edited,metric=metric,
                                       dev1=sum(i for i,j in data),dev2=sum(j for i,j in data),
                                       up=sum(j>i for i,j in data),down=sum(j<i for i,j in data)))
        if not metrics:
            pairs.append(dict(test=group,trials=len(a),changed_sequences=changes,metric='',
                              dev1='',dev2='',up='',down=''))

    probes=BASE/'controls/probes'
    assert json.loads((probes/'run.json').read_text())['plan']==json.loads((output/'probes/run.json').read_text())['plan']
    assess('range',probes/'trials.csv',output/'probes/trials.csv','case mode id rate a4 shift lock ratio_c gain_scale',
           metrics='stable no_output any_wrong octave clean')
    ab=BASE/'controls/acoustic/v018.csv'
    ac=output/'acoustic/v018.csv'
    assess('acoustic',ab,ac,'file profile route shape',metrics='hit500 hit1000 blank_only off3 octave3')
    for k in ('runs','extensions','duet','overlap'):
        keys,track,metrics={
            'runs':('index id rate mode route start_ms order','trace','correct blank upper persistent'),
            'extensions':('index id rate mode route ms','after',''),
            'duet':('a b mode rate order gain bend sha','trace','hit correct'),
            'overlap':('base order scene rate mode','trace','hit correct blank')
        }[k]
        assess(k,BASE/f'tails/v0100-{k}.csv',output/f'tails/dev2-{k}.csv',keys,track,metrics)
    field={
        'neighbors':('id mode rate shift_c','acquired sustained_octave sustained_other'),
        'balanced':('id mode rate shift_c','acquired sustained_octave sustained_other'),
        'phase':('id mode rate',''),
        'energy':('id mode rate',''),
        'synthetic':('root_hz order mode rate scenario','false_octave missed_upper'),
        'descending':('root mode rate recipe','acquired sustained_third'),
        'pairs':('case mode rate','hit')
    }
    for k,(keys,metrics) in field.items():
        assess(k,BASE/f'controls/field/{k}/v018.csv',output/f'field/{k}/v018.csv',keys,metrics=metrics)
    assess('extra',BASE/'bank/extra.csv',output/'extra.csv','id mode rate route pad')
    if (output/'levels.csv').exists():
        assess('levels',BASE/'bank/levels.csv',output/'levels.csv','id mode db',metrics='lock empty wrong octave')
    write(output/'controls.csv',pairs)
    write(output/'control-groups.csv',groups)
    write(output/'control-changes.csv',diffs,['test','row','key','old','new'])
    print('changed control sequences',Counter(r['test'] for r in diffs),flush=True)


def report(a):
    core = suite.sha(a.build/'core.a')
    assert core==json.loads((a.out/'probes/run.json').read_text())['core_sha256']
    assert core==json.loads((a.out/'acoustic/v018.json').read_text())['core']
    results=bank(a.out)
    precision(a.out)
    controls(a.out)
    if (a.out/'rings.csv').exists():
        traces=list(read(a.out/'rings.csv'))
        assert len(traces)==len(results)
        for r,s in zip(traces,results,strict=True):
            assert all(r[k]==v for k,v in s.items())
            assert r['rings1']==r['rings2']
        print('changed streams and native ring frames',len(results),sum(int(r['hops']) for r in traces))
    receipt=[]
    for table in ['runs.csv.gz','summary.csv','late-upper.csv','late-blanks.csv','decay.csv','errors.csv.gz',
                  'bass-errors.csv.gz','spectral.csv.gz','bass-guides.csv']:
        old=content_hash(BASE/'bank'/table)
        new=content_hash(a.out/table)
        receipt.append(dict(table=table,dev1=old,dev2=new,exact=int(old==new)))
    write(a.out/'paired-hashes.csv',receipt)
    print('core',core,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('out','build','work'):
        p.add_argument('--'+arg,type=Path,required=True)
    report(p.parse_args())
