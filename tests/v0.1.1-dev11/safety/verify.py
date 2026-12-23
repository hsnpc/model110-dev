"""Check the packaged safety evidence without native binaries or an audio bank."""
from collections import Counter
import json
from math import isclose
from statistics import median
from sys import argv
from pathlib import Path
from match import PANELS, V, read, digest

VERSIONS=('dev9','dev10','dev11')

def inventory(root):
    table=read(root/'inventory.csv')
    assert {q['panel']:int(q['n']) for q in table}==PANELS
    assert len(table)==len(PANELS)==22
    builds={(q['engine'],q['binary']):q['sha256'] for q in read(root/'builds.csv')}
    for version in VERSIONS[:2]:
        for line in (V/(version+'-native.sha256')).read_text().splitlines():
            sig,fn=line.split()
            assert builds[version,fn]==sig
    final=builds['final','core.a']
    assert final=='2acc23409770dfa868740e20909822fc911664ed115b24d3f35ca593aaf4ee12'
    assert final==json.loads((V.parents[1]/'v0.1.1-dev11/build/build.json').read_text())['core_sha256']
    baseline={(q['panel'],q['group']):q for f in ('identity.csv','extra-identity.csv') for q in read(V/f)}
    for q in table:
        panel=q['panel']
        assert q['method']=='native'
        assert all(len(q[k])==64 for k in ('inputs',*VERSIONS))
        for k in ('changed_9_to_10','changed_9_to_11','changed_10_to_11'):
            assert int(q[k])==int(panel=='expanded')
        assert len({q[k] for k in VERSIONS})==(3 if panel=='expanded' else 1)
        if q['dev10_proposals']!='':
            assert int(q['dev10_proposals'])==(2 if panel=='expanded' else 0)
        for arm in VERSIONS[:2]:
            if panel in ('trough','deep','boundary'):
                path=V/panel/('streams.csv' if panel=='boundary' else arm+'.csv')
                z=read(path)
                assert digest(r['pcm'] for r in z)==q['inputs']
                assert digest(r[arm if panel=='boundary' else 'stream'] for r in z)==q[arm]
            elif panel in ('focus','gaps'):
                assert q[arm]==next(r['ordered_digest'] for r in read(V/('restored-'+arm+'.csv')) if r['panel']==panel and r['arm']==arm)
            elif panel not in ('short','slow'):
                slot='expanded-full' if panel=='expanded' else panel
                group='complete' if panel in ('beats','continuity','reversals') else 'all'
                assert baseline[slot,group][arm]==q[arm]
    print('Native comparisons',len(table),'panels,',sum(PANELS.values()),'trial slots')
    return next(q for q in table if q['panel']=='expanded'),final

def check_expanded(root,entry,core):
    summary=read(root/'stationary/summary.csv')
    frames=read(root/'stationary/frames.csv')
    assert len({q['pcm'] for q in summary})==len({q['labels'] for q in summary})==len({q['rings'] for q in summary})==1
    expanded=read(root/'expanded.csv')
    for key in ('rings','labels'):
        assert all(len({q[key] for q in expanded if q['window']==win and q['shape']=='all'})==1
                   for win in ('full','after','late','trough'))
    for arm in VERSIONS:
        full=next(q for q in expanded if q['arm']==arm and q['window']=='full' and q['shape']=='all')
        assert full['sha']==entry[arm]
        key=next(q for q in summary if q['arm']==arm and q['window']=='full')
        if arm=='dev11':assert key['core']==core
        rows=[r for r in frames if r['arm']==arm]
        target=next(r for r in rows if r['index']=='29')
        assert round(abs(float(target['prev_step'])),3)==dict(dev9=4.060,dev10=11.345,dev11=.083)[arm]
        for window in ('full','trough','late','after'):
            selected=[r for r in rows if (window=='full' or (window=='trough' and float(r['trough_ms'])<=48) or
                (window=='late' and float(r['time_ms'])>=1813) or (window=='after' and 913<=float(r['time_ms'])<=1413))]
            obs=next(q for q in summary if q['window']==window and q['arm']==arm)
            steps=[abs(float(q['prev_step'])) for q in selected if q['prev_step']]
            assert len(selected)==int(obs['positions'])
            assert len(steps)==int(obs['pairs'])
            assert sum(int(q['tracked'])==0 for q in selected)==int(obs['missing'])
            assert isclose(sum(steps),float(obs['variation']),abs_tol=1e-9)
            for v in (1,5):
                assert sum(s>v for s in steps)==int(obs['step'+str(v)])
                assert sum(float(r['error'])>v for r in selected if r['error'])==int(obs['over'+str(v)])
    print('Stationary pair, expanded windows and channel hashes passed')

def check_recorded(root):
    rows=[read(root/'recorded'/(v+'.csv')) for v in VERSIONS]
    assert len(rows[0])==864 and all(z==rows[0] for z in rows)
    z=rows[0]
    assert len({q['id'] for q in z})==16
    assert len({q['mode'] for q in z})==3
    assert len({(q['pcm'],q['mode']) for q in z})==864
    assert set(Counter(q['family'] for q in z).values())=={108}
    assert len({q['family'] for q in z})==8
    assert len({q['path'] for q in z})==6
    assert len({q['weight'] for q in z})==3
    for arm in VERSIONS:
        for q in read(root/'recorded'/(arm+'-summary.csv')):
            fixed=q['arm']=='fixed'
            subset=[r for r in z if (r['path']=='stationary')==fixed]
            if q['split']=='weighted':
                subset=[r for r in subset if (float(r['weight'])>0)==bool(int(q['value']))]
            elif q['split']!='all':
                subset=[r for r in subset if r[q['split']]==q['value']]
            assert len(subset)==int(q['n'])
            for k in list(q)[4:]:
                vals=[float(r[k]) for r in subset if r[k]!='']
                if k=='delay_ms':
                    assert (q[k]=='' if not vals else float(q[k])==median(vals))
                else:assert isclose(sum(vals),float(q[k]),abs_tol=1e-9)
    print('864 controlled recording comparisons passed')

def check_late(root):
    rows={v:read(root/'late'/(v+'.csv')) for v in VERSIONS}
    reference=rows['dev9']
    assert len(reference)==120
    assert len({(q['pcm'],q['mode']) for q in reference})==120
    assert len({q['prefix'] for q in reference})==2
    for v,z in rows.items():
        kit=V.parent if v!='dev11' else V.parents[1]/'v0.1.1-dev11'
        controls={(q['id'],q['path'],q['mode']):q[v] for q in read(kit/'real/streams.csv')}
        for r in z:
            if r['delay']=='dry' and float(r['change'])==0:
                assert r['stream']==controls[r['id'],r['path'],r['mode']]
        for a,b in zip(reference,z,strict=True):
            assert all(a[k]==b[k] for k in list(a)[:list(a).index('stream')]+['labels','missing'])
            assert int(b['missing'])==(10 if b['delay']=='0' and 'harp' in b['id'] else 0)
    pairs=read(root/'late/pairs.csv')
    for i,a in enumerate(VERSIONS):
        for b in VERSIONS[i+1:]:
            differences=[(x,y) for x,y in zip(rows[a],rows[b],strict=True) if x['stream']!=y['stream']]
            obs=[r for r in pairs if r['previous']==a and r['current']==b]
            assert len(differences)==len(obs)==(74 if a=='dev10' else 80)
            for (x,y),q in zip(differences,obs):
                for k in ('mode','change','id','delay'):assert q[k]==x[k]==y[k]
                for k in list(q)[6:]:
                    key=k.removesuffix('_delta')
                    if x[key]=='' or y[key]=='':
                        assert q[k]==''
                    else:assert isclose(float(y[key])-float(x[key]),float(q[k]),abs_tol=1.e-9)
    summary=read(root/'late/summary.csv')
    assert len(summary)==36
    for q in summary:
        subset=[r for r in rows[q['arm']] if r['id']==q['id'] and (r['delay']=='dry')==(q['scenario']=='dry')
            and ('reverse' if float(r['change'])>0 else 'reinforce' if float(r['change'])<0 else 'stopped')==q['action']]
        assert len(subset)==int(q['n'])
        for key in list(q)[5:]:
            vals=[float(r[key]) for r in subset if r[key]!='']
            assert isclose((max if key=='max_step' else sum)(vals),float(q[key]),abs_tol=1e-9)
    print('120 late movement checks and all paired changes passed')

def verify(root):
    check_recorded(root)
    check_late(root)
    check_expanded(root,*inventory(root))

if __name__=='__main__':
    verify(Path(argv[1]) if len(argv)>1 else V.parents[1]/'v0.1.1-dev11/safety')
