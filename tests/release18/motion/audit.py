"""Check frozen masks, energy controls and paired improvements without external recordings."""
import argparse
import csv
import gzip
import json
import hashlib
from pathlib import Path
from collections import Counter
import numpy as np

HERE=Path(__file__).resolve().parent
DEV=HERE.parents[2]
BASE=DEV/'validation/v018/motion'
PATHS=('dry','fixed','quick','reverse','through','slow','pause')
MODES=('standard','prostrong','basic')


def read(p):
    with p.open()as f:
        rows=list(csv.DictReader(f))
    assert rows and all(None not in r and None not in r.values() for r in rows),p
    return rows


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def integer(r,k):
    return int(float(r[k]))


def sums(q,*fields):
    return tuple(sum(integer(r,k)for r in q)for k in fields)


def key(r):
    return (r['id'],r['mode'],r['path'])



def check_totals(folder):
    trials=read(folder/'trials.csv')
    for total in read(folder/'summary.csv'):
        source,key,scene=total['source'],total['group'],total['scene']
        def matches(r):
            origin='synthetic' if r['split']=='calibrated' else 'recorded'
            current='moving' if float(r['amp']) else r['path']
            name=str(abs(float(r['amp']))) if key=='amount' else r.get(key,'all')
            return (origin,current,name)==(source,scene,total['name'])
        rows=[r for r in trials if matches(r)]
        assert len(rows)==integer(total,'n')>0
        for metric in ('available','crossed','hit3','held','held_1','held_5','last3','end_ok','end_n',
                       'end_paired','end_blank','end_off','end_over5','back5','low_blank','low_over5',
                       'source_pair','source_ok5'):
            assert sums(rows,metric)==sums([total],metric),(folder,metric,total['name'])
        for key in ('end','source'):
            pairs=integer(total,'end_paired' if key=='end' else 'source_pair')
            err=sum(float(r[key+'_error'])for r in rows)
            if pairs:
                mean=float(total['mean_error' if key=='end' else 'source_mean_error'])
                assert abs(err/pairs-mean)<1e-5
    legacy=read(folder/'legacy-pairs.csv')
    for row in read(folder/'legacy-summary.csv'):
        selected=[r for r in legacy if r['version']==row['version'] and r.get(row['group'],'all')==row['name']]
        assert len(selected)==integer(row,'n')
        for name in list(row)[4:]:
            assert abs(sum(float(r[name]) for r in selected)-float(row[name]))<1e-4
    edge=read(folder/'boundary-trials.csv')
    for row in read(folder/'boundary.csv'):
        selected=[r for r in edge if r['path']==row['path']]
        assert len(selected)==integer(row,'n')==72
        for name in list(row)[2:]:
            assert sums(selected,name)==sums([row],name)


def check_clusters(folder,changes):
    for row in read(folder/'cluster.csv'):
        split=row['split']
        metric=row['metric']
        selected=[r for r in changes if float(r['amp']) and (r['split']==split or
                     (split=='recorded' and r['split']!='calibrated'))]
        assert len(selected)==integer(row,'n')
        deltas=Counter()
        for r in selected:
            deltas[r['id']]+=integer(r,metric)
        assert len(deltas)==integer(row,'sources')
        assert sum(deltas.values())==integer(row,'net')
        assert sum(v>0 for v in deltas.values())==integer(row,'sources_up')
        assert sum(v<0 for v in deltas.values())==integer(row,'sources_down')
        assert sum(deltas.values())-max(deltas.values())==integer(row,'worst_leave_one_out')
        assert sum(max(0,integer(r,metric)) for r in selected)==integer(row,'plus')
        assert sum(max(0,-integer(r,metric)) for r in selected)==integer(row,'minus')


def verify(root,frozen=False):
    meta=json.loads((root/'identity.json').read_text())
    assert meta['panel']==digest(HERE/'panel.py') and meta['cases']==2772
    for name in ('legacy','boundary'):
        h=json.loads((root/(name+'-identity.json')).read_text())
        assert h['core']==meta['core'] and h['script']==digest(HERE/(name+'.py'))
    sources=read(root/'panel.csv')
    field=[z for z in sources if z['upstream']]
    assert len(sources)==132 and len(field)==len({r['upstream']for r in field})==96
    assert len({r['family']for r in field})==8 and len({r['pad_index']for r in field})==9
    for split in ('development','reserved'):
        q=[z for z in field if z['split']==split]
        assert len(q)==48 and set(Counter(z['family']for z in q).values())=={6}
        assert set(Counter(z['ref']for z in q).values())=={6}
        assert set(Counter(abs(float(z['amount']))for z in q).values())=={8}
    manifest=read(root/'inputs.csv')
    assert len({key(z)for z in manifest})==len(manifest)==2772
    assert len({z['pcm_sha256']for z in manifest})==924
    trials=read(root/'trials.csv')
    assert [key(z) for z in trials]==[key(z)for z in manifest]
    assert len(read(root/'phase.csv'))==4*len(trials)
    for r in trials:
        n=integer(r,'end_n')
        assert n==21
        assert integer(r,'held')<=integer(r,'available')<=1
        assert integer(r,'held')<=integer(r,'last3')<=integer(r,'hit3')
        assert integer(r,'held')<=integer(r,'held_1')<=integer(r,'held_5')
        assert integer(r,'end_paired')<=integer(r,'end_reference')<=n
        assert integer(r,'end_blank')+integer(r,'end_off')+integer(r,'end_paired')<=n
        if r['split']=='calibrated':
            assert integer(r,'end_reference')==21
        else:
            assert r['err_1000']==''
    q=[r for r in trials if r['split']!='calibrated' and float(r['amp'])]
    assert len(q)==1440 and len(read(root/'sensitivity.csv'))==1728
    legacy=read(root/'legacy-trials.csv')
    assert len(legacy)==1080 and len({key(z)for z in legacy})==1080
    assert len(read(root/'legacy-pairs.csv'))==1152
    edge=read(root/'boundary-trials.csv')
    assert len(edge)==360
    assert len({(r['index'],r['mode'],r['path'])for r in edge})==360
    if frozen:
        assert meta['core']=='36760993a092db969989ca4a9ff0385ff4013d57026c53a7a9ebb75542491b40'
        assert sums(q,'hit3','available','held','held_1','held_5','back5')==(854,1183,222,476,868,195)
        assert sums(legacy,'changed')==(0,)
        base=[r for r in read(root/'legacy-summary.csv')if r['group']=='all']
        for r in base:
            assert sums([r],'cross','hit3','last3','final_eligible','reverse5')==(255,106,18,176,122)
        with np.load(root/'controls.npz',allow_pickle=False)as arr:
            assert len(arr.files)==132*2*3
        with gzip.open(root/'diagnostic.csv.gz','rt')as f:
            assert len({(z['id'],z['path'])for z in csv.DictReader(f)})==240
    check_totals(root)
    print(root.name,meta['core'],len(manifest)+len(legacy)+len(edge),'streams verified')


def pair(old,new):
    for filename,keys in [('inputs.csv',('id','mode','path')),('legacy-trials.csv',('id','mode','path')),
                          ('boundary-trials.csv',('index','mode','path'))]:
        a,b=[read(folder/filename)for folder in (old,new)]
        for r,s in zip(a,b,strict=True):
            assert all(r[k]==s[k]for k in (*keys,'pcm_sha256'))
    old_t=read(old/'trials.csv')
    new_t=read(new/'trials.csv')
    for a,b in zip(old_t,new_t,strict=True):
        for k in ('id','mode','path','split','end_n','end_reference','available','source_n'):
            assert a[k]==b[k],(k,a[k],b[k])
    deltas=read(new/'changes.csv')
    for a,b,d in zip(old_t,new_t,deltas,strict=True):
        assert key(a)==key(b)==key(d)
        for k in list(d)[6:]:
            assert abs(float(b[k])-float(a[k])-float(d[k]))<1e-5
    check_clusters(new,deltas)
    print('Matched PCM and source masks. All paired trial changes reconcile.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,default=BASE/'v017')
    parser.add_argument('--candidate',type=Path)
    args=parser.parse_args()
    verify(args.baseline,True)
    if args.candidate:
        verify(args.candidate)
        pair(args.baseline,args.candidate)
