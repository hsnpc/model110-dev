"""Verify dev12 safety aggregates against trial-level observations and archived references."""
from collections import Counter
from pathlib import Path
from math import isclose
from statistics import median
from sys import argv
import json
from legacy import PANELS,PREV,read
import precision,turn_summary,unison_summary,micro,containment

ARMS=('dev10','dev11','dev12')

def same(rows,data):
    assert rows==[{k:str(v)for k,v in r.items()}for r in data]

def summary(root):
    ref=read(PREV/'inventory.csv')
    baseline=read(root/'baseline/inventory.csv')
    final=read(root/'inventory.csv')
    assert {r['panel']:int(r['n'])for r in final}==PANELS
    assert len(final)==22 and sum(PANELS.values())==21338
    changes=read(root/'changes.csv')
    assert len({(r['panel'],r['index'])for r in changes})==len(changes)
    assert all(q['panel']in PANELS and 0<=int(q['index'])<PANELS[q['panel']] for q in changes)
    for a,b,row in zip(ref,baseline,final,strict=True):
        for k in ('panel','n','comparison','inputs','dev10','dev11'):assert a[k]==b[k]==row[k]
        assert a['changed_10_to_11']==b['vs10_dev11']==row['vs10_dev11']
        for i,x in enumerate(ARMS):
            for y in ARMS[i+1:]:
                matched=[q for q in changes if q['panel']==row['panel'] and q[x]!=q[y]]
                assert len(matched)==int(row['vs'+x[3:]+'_'+y])
                assert bool(matched)==(row[x]!=row[y])
    base_changes=read(root/'baseline/changes.csv')
    assert len(base_changes)==1
    assert base_changes==[{k:r[k]for k in base_changes[0]} for r in changes if r['dev10']!=r['dev11']]
    builds=read(root/'builds.csv')
    assert builds[:6]==read(root/'baseline/builds.csv')
    prior={(r['engine'],r['binary']):r['sha256']for r in read(PREV/'builds.csv')}
    hashes={}
    assert len(builds)==len({(r['build'],r['binary'])for r in builds})==9
    for r in builds:
        tag=r['build']
        assert tag in ARMS and r['binary'] in ('core.a','play','continuity')
        assert len(bytes.fromhex(r['sha256']))==32
        if tag!='dev12':assert r['sha256']==prior['final' if tag=='dev11'else tag,r['binary']]
        if r['binary']=='core.a':hashes[tag]=r['sha256']
    build=root.parent/'build/build.json'
    if build.exists():assert hashes['dev12']==json.loads(build.read_text())['core_sha256']
    print('Verified 22 historical panels, input and output digests, and native identities')
    return hashes,changes

def expanded(root,changes):
    data=read(root/'expanded.csv')
    assert [r for r in data if r['arm']!='dev12']==[r for r in read(PREV/'expanded.csv') if r['arm']!='dev9']
    details=read(root/'expanded-changes.csv')
    affected={r['index']:r for r in changes if r['panel']=='expanded'}
    assert {q['slot']for q in details}==set(affected)
    raw=next(r for r in read(root/'inventory.csv') if r['panel']=='expanded')
    prior={(q['window'],q['shape']):q for q in data if q['arm']=='dev11'}
    for arm in ARMS:
        selected=[q for q in data if q['arm']==arm]
        assert len(selected)==len(prior)
        for slot,r in affected.items():
            rows=[x for x in details if x['slot']==slot and x['arm']==arm]
            assert set(q['window']for q in rows)=={'full','after','late','trough'}
            assert all(q['sha']==r[arm] and r['input_id']==q['pcm'] for q in rows)
        for row in selected:
            shape=row['shape']
            window=row['window']
            base=prior[window,shape]
            assert row['rings']==base['rings'] and row['labels']==base['labels']
            if shape=='all'and window=='full':assert row['sha']==raw[arm]
            def subset(version):
                return [q for q in details if q['arm']==version and q['window']==window and (shape=='all'or q['shape']==shape)]
            for k in ('positions','missing','over1','over5','over50','pairs','step1','step5','held1','loss','variation'):
                def total(tag):return sum(float(x[k])for x in subset(tag))
                assert isclose(float(row[k])-float(base[k]),total(arm)-total('dev11'),abs_tol=1e-7)
    print('Verified expanded panel changes, schedules and grouped channel digests')

def beat_rows(root,changes):
    tables=read(root/'beat-tables.csv')
    assert {r['table']:int(r['n'])for r in tables}=={'trials.csv':2640,'summary.csv':113,
        'stationary.csv':660,'strobe.csv':10560,'strobe-summary.csv':16}
    assert all(len({r[arm]for arm in ARMS})==1 for r in tables)
    changed={r['index'] for r in changes if r['panel']=='beats'}
    if changed:
        details=read(root/'beat-frames.csv')
        assert {r['index']for r in details}==changed
        trajectory=read(root/'beat-trajectories.csv')
        assert all(r['anchor']=='stop'for r in trajectory)
        assert [r for r in trajectory if len({r[arm]for arm in ARMS})>1]==details
        same(read(root/'beat-effects.csv'),precision.beat_metrics(trajectory,ARMS))
    print('Verified 2,640 beat trial scores and fine movement on changed streams')

def reversal_rows(root,changes):
    table=read(root/'reversal-summary.csv')
    rules=('own','fixed','spectral2')
    assert len(table)==36
    if not any(r['panel']=='reversals' for r in changes):
        assert all(int(q['score_changes'])==0 for q in table)
        return
    details=read(root/'reversal-changes.csv')
    index={(r['part'],r['rule'],r['arm']):r for r in table}
    assert len(index)==len(table)
    for guide in rules:
        for arm in ARMS:
            assert sum(int(q['n'])for q in table if q['rule']==guide and q['arm']==arm)==4956
    for q in table:
        ref=index[q['part'],q['rule'],'dev11']
        def sample(tag):
            return [r for r in details if r['part']==q['part'] and r['label']==q['rule'] and r['arm']==tag]
        base,observed=sample('dev11'),sample(q['arm'])
        assert [r['trial']for r in base]==[r['trial']for r in observed]
        assert ref['n']==q['n']
        fields=list(details[0])[list(details[0]).index('supported'):]
        assert sum(any(x[k]!=y[k]for k in fields)for x,y in zip(base,observed))==int(q['score_changes'])
        for k in list(q)[5:20]:
            assert int(q[k])-int(ref[k])==sum(int(y[k]or 0)-int(x[k]or 0)for x,y in zip(base,observed))
        for k in list(q)[20:]:
            value,sign=k.rsplit('_',1)
            assert int(q[k])==sum((float(y[value])-float(x[value]))*(1 if sign=='up'else -1)>0
                                  for x,y in zip(base,observed)if x[value]and y[value])
    print('Verified paired reversal score changes on 4,956 moving trials per guide')

def supplemental(root,changes):
    import sensitivity
    from math import isfinite
    fields=read(root/'measurements.csv')
    report=root/'measurement-changes.csv'
    details=read(report) if report.exists() else []
    assert set(row['panel']for row in fields)==set(sensitivity.AVAILABLE)
    keys={(row['panel'],row['key'])for row in fields}
    assert len(keys)==len(fields)
    for r in details:
        assert 0<=int(r['index'])<PANELS[r['panel']] and r['dev11']!=r['dev12']
        assert int(r['scored'])==int((r['panel'],r['key'])in keys)
    for q in fields:
        subset=[r for r in details if r['panel']==q['panel'] and r['key']==q['key']]
        assert len(subset)==int(q['changed'])
        def numbers(tag):
            return [float(r[tag]) for r in subset if r[tag] and isfinite(float(r[tag]))]
        diff=sum(numbers('dev12'))-sum(numbers('dev11'))
        assert isclose(diff,float(q['dev12_sum'] or 0)-float(q['dev11_sum'] or 0),abs_tol=.000001)
        assert len(numbers('dev12'))-len(numbers('dev11'))==int(q['dev12_n'])-int(q['dev11_n'])
    for q in changes:
        if q['panel']not in sensitivity.AVAILABLE or q['dev11']==q['dev12']:continue
        assert any(r['panel']==q['panel']and r['index']==q['index']and r['pcm']==q['input_id']
               and r['dev11']==q['dev11']and r['dev12']==q['dev12']for r in details)
    print('Verified changes to measurements across 17 supplemental panels')

def short_rows(root,changes):
    table=read(root/'short-tables.csv')
    details=root/'short-changes.csv'
    obs=read(details)if details.exists()else []
    known={'manifest.csv':82,'trials.csv':738,'response.csv':738,'frames.csv.gz':23616}
    assert len(table)==5
    for q in table:
        name=q['table']
        if name in known:assert int(q['n'])==known[name]
        for v in ('10','12'):
            subset={r['index']for r in obs if r['arm']=='dev'+v and r['table']==name}
            assert len(subset)==int(q['changed'+v])
            assert (q['dev'+v]!=q['dev11'])==bool(subset)
            if name=='frames.csv.gz':
                assert len({r['index']for r in changes if r['panel']=='short' and r['dev'+v]!=r['dev11']})<=len(subset)
    print('Verified 738 short-turn observations and 23,616 recorded frame rows')

def stationary(root,hashes,changes):
    p=root/'stationary'
    exact=next(r for r in changes if r['panel']=='expanded' and r['index']=='336')
    data=read(p/'summary.csv')
    assert len(data)==12
    assert len({q['labels']for q in data})==len({q['rings']for q in data})==1
    for f in ('summary.csv','frames.csv'):
        assert [r for r in read(PREV/'stationary'/f) if r['arm']!='dev9']==[r for r in read(p/f)if r['arm']!='dev12']
    rows=read(p/'micro.csv')
    same(rows,micro.collect(p,ARMS))
    for r in rows:
        q=next(x for x in data if x['arm']==r['arm']and x['window']==r['window'])
        assert q['sha']==exact[r['arm']] and q['pcm']==exact['input_id'] and q['core']==hashes[r['arm']]
        for k in ('missing','pairs','step1','step5'):assert q[k]==r[k]
        assert q['positions']==r['scheduled'] and q['over1']==r['violation1'] and q['over5']==r['violation5']
        assert isclose(float(q['variation']),float(r['variation']),abs_tol=1e-9)
    print('Verified stationary intervals, movement thresholds and captured pitch steps')

def recording(root):
    p=root/'recorded'
    tables={tag:read(p/(tag+'.csv'))for tag in ARMS}
    for tag,z in tables.items():
        if tag!='dev12':assert z==read(PREV/'recorded'/(tag+'.csv'))
        assert len(z)==len({(r['pcm'],r['mode'])for r in z})==864
        assert len({r['family']for r in z})==8 and set(Counter(r['family']for r in z).values())=={108}
        assert len({r['id']for r in z})==16
        for old,new in zip(tables['dev10'],z,strict=True):
            assert all(old[k]==new[k]for k in list(old)[:list(old).index('stream')])
            if old['stream']==new['stream']:assert old==new
        for q in read(p/(tag+'-summary.csv')):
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
    pairs=read(p/'comparison.csv')
    assert len(pairs)==9
    for q in pairs:
        selected=[(x,y) for x,y in zip(tables[q['previous']],tables[q['current']],strict=True)
                  if q['panel']=='all' or (float(x['weight'])>0)==(q['panel']=='weighted')]
        assert len(selected)==int(q['n'])
        for k in list(q)[4:]:
            if k in ('stream','labels','rings'):assert int(q[k])==sum(x[k]!=y[k]for x,y in selected)
            else:
                name,tail=k.rsplit('_',1)
                assert int(q[k])==sum((float(y[name])-float(x[name]))*(1 if tail=='higher'else -1)>0 for x,y in selected)
    print('Verified 864 recording comparisons across eight families')

def late(root):
    data={v:read(root/'late'/(v+'.csv')) for v in ARMS}
    reference=data['dev10']
    assert len(reference)==len({(q['pcm'],q['mode']) for q in reference})==120
    assert len({q['prefix'] for q in reference})==2
    for v,z in data.items():
        if v!='dev12':assert z==read(PREV/'late'/(v+'.csv'))
        for a,b in zip(reference,z,strict=True):
            assert all(a[k]==b[k] for k in list(a)[:list(a).index('stream')]+['labels'])
    pairs=read(root/'late/pairs.csv')
    for i,a in enumerate(ARMS):
        for b in ARMS[i+1:]:
            differences=[(x,y) for x,y in zip(data[a],data[b],strict=True) if x['stream']!=y['stream']]
            obs=[r for r in pairs if r['previous']==a and r['current']==b]
            assert len(differences)==len(obs)
            for (x,y),q in zip(differences,obs):
                for k in ('mode','change','id','delay'):assert q[k]==x[k]==y[k]
                for k in list(q)[6:]:
                    key=k.removesuffix('_delta')
                    if x[key]=='' or y[key]=='':assert q[k]==''
                    else:assert isclose(float(y[key])-float(x[key]),float(q[k]),abs_tol=1.e-9)
    totals=read(root/'late/summary.csv')
    assert len(totals)==36
    for q in totals:
        subset=[r for r in data[q['arm']] if r['id']==q['id'] and (r['delay']=='dry')==(q['scenario']=='dry')
            and ('reverse' if float(r['change'])>0 else 'reinforce' if float(r['change'])<0 else 'stopped')==q['action']]
        assert len(subset)==int(q['n'])
        for key in list(q)[5:]:
            vals=[float(r[key]) for r in subset if r[key]!='']
            assert isclose((max if key=='max_step' else sum)(vals),float(q[key]),abs_tol=1e-9)
    print('Verified 120 late movement captures and every reported pairwise change')

def additional(root,hashes):
    neighbors=read(PREV.parent/'controls/neighbors.csv')
    targeted={i for i,q in enumerate(neighbors)if int(q['late_step01_11'])}
    assert len(targeted)==8
    for tag in ARMS:
        turns=read(root/'turns'/(tag+'.csv'))
        assert len(turns)==len({(q['pcm'],q['amount'])for q in turns})==136
        assert {int(q['index'])for q in turns}==targeted
        assert all(q['core']==hashes[tag] for q in turns)
        if tag!='dev12':
            for r in turns:
                if r['shape']!='fixed':continue
                old=neighbors[int(r['index'])]
                assert r['pcm']==old['pcm']and r['sha']==old[tag]
                for k in ('late_pairs','late_step01','late_step1','late_step5'):assert r[k]==old[k+'_'+tag[3:]]
        cases=read(root/'unisons'/(tag+'.csv'))
        assert len(cases)==len({(r['pcm'],r['mode'])for r in cases})==864
        assert len({r['hz']for r in cases})==12 and len({r['mode']for r in cases})==3
        assert {r['voices']for r in cases}=={'2','3'}
        assert {float(r['ratio'])for r in cases}=={.2,.55,.92,1.}
        assert all(q['core']==hashes[tag]for q in cases)
        for r in cases:
            for win in ('full','turn','late','dip'):
                def n(s):return int(r[win+'_'+s])
                assert n('n')-n('lost')>=n('pairs')>=n('step005')>=n('step01')>=n('step025')>=n('step1')>=n('step5')
                assert n('n')-n('lost')>=n('outside1')>=n('outside5')
    same(read(root/'turns/summary.csv'),turn_summary.totals(root/'turns',ARMS))
    same(read(root/'turns/containment.csv'),containment.totals(root/'turns',ARMS))
    same(read(root/'turns/windows.csv'),containment.periods(root/'turns',ARMS))
    same(read(root/'unisons/summary.csv'),unison_summary.totals(root/'unisons',ARMS))
    print('Verified mirrored turns on 8 prefixes and 864 multiregister cancellations')

def verify(root):
    hashes,changes=summary(root)
    expanded(root,changes)
    beat_rows(root,changes)
    reversal_rows(root,changes)
    supplemental(root,changes)
    short_rows(root,changes)
    stationary(root,hashes,changes)
    recording(root)
    late(root)
    additional(root,hashes)

if __name__=='__main__':verify(Path(argv[1]))
