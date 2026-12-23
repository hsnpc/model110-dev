"""Check the portable report with Python's standard library."""
from pathlib import Path
from collections import Counter
import sys,statistics,gzip,csv,json

def read(path):
    with (gzip.open if path.suffix=='.gz' else open)(path,'rt',encoding='utf8',newline='')as f:
        return list(csv.DictReader(f))

def close(x,y):
    return abs(float(x)-float(y))<1e-6

def compare_prefix(home,count):
    data=read(home/'streams.csv.gz')
    earlier=read(home/'baseline-streams.csv.gz')
    assert len(data)==len(earlier)==count
    assert all(all(r[k]==v for k,v in b.items())for r,b in zip(data,earlier))
    assert len({tuple(r[k]for k in ('key','mode','sign','color') if k in r)for r in data})==count
    for row in data:
        assert int(row['frames'])>0
        for k,v in row.items():
            if k=='pcm' or k.startswith('dev'):assert len(v)==64 and int(v,16)>=0
    return data

def verify_legacy(home,cores):
    builds=read(home/'builds.csv')
    assert len(builds)==54
    assert len({(q['panel'],q['subset'],q['version'])for q in builds})==54
    for b in builds:
        assert b['core']==cores[b['version']] and len(b['driver'])==64
        assert {q['version']for q in builds if q['panel']==b['panel']and q['subset']==b['subset']}==set(cores)
    streams=read(home/'streams.csv.gz')
    assert len(streams)==15120 and len({(z['panel'],z['key'])for z in streams})==15120
    for row in streams:
        assert row['dev9']==row['dev10']==row['dev11']
        for k in ('pcm','dev9','dev12'):assert len(row[k])==64 and int(row[k],16)>=0
    batches=read(home/'coverage.csv')
    assert len(batches)==12 and {z['panel']for z in batches}=={z['panel']for z in streams}
    for b in batches:
        q=[r for r in streams if r['panel']==b['panel']]
        assert len(q)==int(b['streams'])
        for x,y in ((9,10),(10,11),(11,12)):
            assert sum(z[f'dev{x}']!=z[f'dev{y}']for z in q)==int(b[f'changed_{x}_{y}'])
    ids=home/'changed-streams.csv'
    columns=('pcm','dev11','dev12')
    expected=Counter(tuple(z[k]for k in columns)for z in streams if z['dev11']!=z['dev12'])
    assert expected==Counter(tuple(z[k]for k in columns)for z in (read(ids) if ids.is_file() else []))
    traces=home/'trace-coverage.csv'
    edits=home/'trace-edits.csv'
    checked=read(traces)if traces.is_file()else []
    changes=read(edits)if edits.is_file()else []
    assert len(checked)==sum(expected.values())
    coords=('panel','id','pcm','mode')
    assert Counter(tuple(z[k]for k in coords)for z in checked)==Counter(tuple(z[k]for k in coords)for z in (read(ids)if ids.is_file()else []))
    assert sum(int(q['changed']or 0)for q in checked)==len(changes)
    for r in changes:
        assert r['detection']in ('0','1') and r['rings']in ('0','1','')
    details=read(home/'mirror-trials.csv.gz')
    assert len(details)==4032
    by_key={(z['key'],z['pcm']):z for z in streams if z['panel']=='mirror'}
    for z in details:
        index='|'.join(z[k]for k in ('id','path','mode'))
        assert z['output']==by_key[index,z['pcm']][z['build']]
    for g in read(home/'mirror-summary.csv'):
        moving=[z for z in details if z['build']==g['build']and z['path']not in ('dry','fixed')]
        assert len(moving)==int(g['trials'])==1440
        for k in list(g)[2:]:assert close(sum(float(z[k])for z in moving),g[k])
    offsets=home/'offsets'
    extra=read(offsets/'streams.csv.gz')
    assert len(extra)==648
    expected=Counter((r['pcm'],r['dev11'],r['dev12'])for r in streams if r['panel']=='extra')
    assert expected==Counter((r['pcm'],r['dev11'],r['dev12'])for r in extra)
    detail=offsets/'edits.csv.gz'
    counts=Counter(tuple(r[k]for k in ('id','path','mode','align27'))for r in (read(detail)if detail.exists()else []))
    for r in extra:
        n=counts[tuple(r[k]for k in ('id','path','mode','align27'))]
        assert n==int(r['changed']) and bool(n)==(r['dev11']!=r['dev12'])
    for file,n in [('trials.csv.gz',2268),('own-trials.csv.gz',972)]:
        records=read(offsets/file)
        assert len(records)==n and {r['build']for r in records}=={'dev11','dev12'}
    effects=read(home/'paired-effects.csv')
    assert len(effects)==298
    for q in effects:
        assert int(q['n'])==sum(int(q[k])for k in ('shared','gained','lost'))
        assert int(q['shared'])>=int(q['lower'])+int(q['higher'])
        if int(q['lower'])+int(q['higher'])==0:assert q['old_shared']==q['new_shared']
    for metric,source,n in [('contrast','pairs',864),('summary','trials',1728)]:
        records=read(home/('relative/'+source+'.csv.gz'))
        assert len(records)==n*3
        for r in read(home/('relative/'+metric+'.csv')):
            sel=[z for z in records if z['build']==r['build'] and z.get(r['group'],'all')==r['label']]
            assert len(sel)==int(r['trials'])
            for c in ('scheduled','valid','late','departed','eligible','terminal','arrived','above5','half'):
                if c in r:assert sum(int(z[c])for z in sel)==int(r[c])
            for k,num,den in [('mae','abs_sum','valid'),('late_mae','late_abs_sum','late')]:
                if r[k]:assert close(sum(float(z[num])for z in sel)/int(r[den]),r[k])
    print('Verified 15120 existing transfer streams per build')

def verify_timbre(home,cores):
    data=compare_prefix(home,864)
    plan=read(home/'plan.csv')
    assert len(plan)==len({r['upstream']for r in plan})==48
    assert len({r['instrument']for r in plan})==34
    assert sorted(Counter(z['family']for z in plan).values())==[6]*8
    assert {float(r['size'])for r in plan}=={.25,1,2,5,10,20}
    assert {r['ref']for r in plan}=={'390.0','415.0','432.0','437.6','440.0','442.0','463.3','490.0'}
    overlaps=read(home/'overlap.csv')
    assert len(overlaps)==48 and sum(int(z['reused'])for z in overlaps)==16
    for p,z in zip(plan,overlaps):
        assert all(p[k]==z[k]for k in ('key','id','family','upstream'))
        cols=list(z.values())[5:]
        assert len(cols)==14 and max(cols[:6])=='0' and max(cols)==z['reused']
        block=[r for r in data if r['key']==p['key']]
        assert len(block)==18 and len({z['pcm']for z in block})==6
        assert {z['color']for z in block}=={'flat','shelf'}
        assert {z['sign']for z in block}=={'-1','0','1'}
        for r in block:
            assert all(r['dev10_'+k]==r['dev11_'+k]for k in ('stream','detection','rings'))
    coverage=read(home/'coverage.csv')
    edits=read(home/'changes.csv.gz')if (home/'changes.csv.gz').is_file()else []
    assert len(coverage)==27
    for g in coverage:
        family=g['family']
        v=g['build']
        items=[z for z in data if family=='all'or plan[int(z['key'])]['family']==family]
        assert len(items)==int(g['streams']) and sum(int(z['frames'])for z in items)==int(g['frames'])
        assert int(g['changed_callbacks'])==sum(z['build']==v and (family=='all'or z['family']==family)for z in edits)
        for field,label in [('stream','changed_streams'),('rings','changed_ring_streams'),('detection','changed_detection_streams')]:
            assert int(g[label])==sum(z[v+'_'+field]!=z['dev11_'+field] for z in items)
    for prefix in ('baseline-',''):
        rows=read(home/(prefix+'comparisons.csv.gz'))
        assert len(rows)==48*3*4*3*(2 if prefix else 3)
        assert {r['build']for r in rows}==set(cores)-({'dev12'}if prefix else set())
        for z in rows:
            assert int(z['scheduled'])>=int(z['valid'])>=int(z['common'])>=int(z['over1'])>=int(z['over5'])
        for r in read(home/(prefix+'summary.csv')):
            block=[z for z in rows if all(z[k]==r[k]for k in ('build','comparison','window'))and z.get(r['axis'],'all')==r['point']]
            assert len(block)==int(r['pairs'])
            for k in ('scheduled','valid','common','absolute','over1','over5'):
                assert close(sum(float(q[k])for q in block),r[k])
            if int(r['common']):assert close(float(r['absolute'])/int(r['common']),r['mae'])
    print('Verified 864 matched timbre streams per build')

def load_report(root):
    if not __debug__:raise RuntimeError("Run with Python assertions enabled")
    builds=read(root/'series/builds.csv')
    cores={r['build']:r['core']for r in builds}
    assert len(builds)==len(set(cores.values()))==3 and set(cores)=={'dev10','dev11','dev12'}
    for name in ('timbre','series','boundary'):
        assert read(root/name/'builds.csv')==builds and read(root/name/'baseline-builds.csv')==builds[:2]
    for name in ('native.sha256','rebuilt.sha256'):
        manifest=root.parent/'build'/name
        if manifest.exists():assert cores['dev12']==manifest.read_text().split()[0]
    record=root.parent/'build/build.json'
    if record.exists():assert json.loads(record.read_text())['core_sha256']==cores['dev12']
    verify_legacy(root/'legacy',cores)
    verify_timbre(root/'timbre',cores)
    plans=read(root/'series/plan.csv')
    assert len(plans)==192 and len({r['upstream']for r in plans})==96 and len({r['family']for r in plans})==8
    assert len({r['instrument']for r in plans})==54
    for panel,n in [('series',1728),('boundary',1296)]:
        home=root/panel
        data=compare_prefix(home,n)
        changed=read(home/'changes.csv.gz') if (home/'changes.csv.gz').exists() else []
        if panel=='series':
            neighbors=read(home/'neighbors.csv') if (home/'neighbors.csv').is_file() else []
            for item,edit in zip(neighbors,[r for r in changed if r['build']=='dev12'],strict=True):
                assert all(item[k]==edit[k]for k in ('key','id','mode','sign','j','ms'))
                for v in ('dev11','dev12'):
                    for edge in ('entry','exit'):
                        step=item[v+'_'+edge]
                        assert int(bool(step)and float(step)*int(item['sign'])< -1)==int(item[v+'_'+edge+'_opposite'])
                if all(item[k]for k in ('dev11_entry','dev11_exit','dev12_entry','dev12_exit')):
                    if not any(z['key']==item['key']and z['mode']==item['mode']and z['sign']==item['sign']and
                               abs(int(z['j'])-int(item['j']))==1 for z in neighbors):
                        assert close(float(item['dev11_entry'])+float(item['dev11_exit']),
                                     float(item['dev12_entry'])+float(item['dev12_exit']))
        for g in read(home/'coverage.csv'):
            build=g['build']
            rows=[r for r in data if g['id']=='all' or g['id']==r['id']]
            assert int(g['streams'])==len(rows)
            assert int(g['frames'])==sum(int(x['frames'])for x in rows)
            assert int(g['changed_callbacks'])==sum(z['build']==build and (g['id']=='all' or g['id']==z['id'])for z in changed)
            for metric,field in [('stream','changed_streams'),('rings','changed_ring_streams'),('detection','changed_detection_streams')]:
                assert int(g[field])==sum(z[build+'_'+metric]!=z['dev11_'+metric]for z in rows)
        for kind,source in [('summary','arms'),('contrast','pairs')]:
            rows=read(home/(source+'.csv.gz'))
            assert len(rows)==n*(2 if source=='arms'else 1)
            for r in read(home/(kind+'.csv')):
                q=[z for z in rows if z['build']==r['build'] and z.get(r['axis'],'all')==r['point'] and
                   (not r.get('id')or r['id']==z['id'])]
                assert len(q)==int(r['n'])
                for k in tuple(rows[0])[tuple(rows[0]).index('scheduled'):]:
                    if k=='half_ms':
                        values=[float(z[k])for z in q if z[k]]
                        if values:assert abs(statistics.median(values)-float(r['half_median_ms']))<1e-7
                    else:
                        assert abs((max if k=='peak'else sum)(float(z[k]) for z in q)-float(r[k]))<1e-6
                for key,den in [('early','early'),('first','early'),('abs','valid'),('late','late'),('own','own_valid'),('transmission','late')]:
                    if key+'_sum' not in r or not int(r[den]):continue
                    metric=key+('_mae' if key!='transmission' else '_mean')
                    assert abs(float(r[key+'_sum'])/int(r[den])-float(r[metric]))<1e-7
        print('Verified',panel,n,'streams per build including controls')
    for group,total in [('support',864),('steps',2592),('controls',1296)]:
        detail=read(root/'boundary'/(group+'.csv.gz'))
        assert len(detail)==total
        for r in read(root/'boundary'/(group+'-summary.csv')):
            cells=[v for v in detail if v['phase']==r['phase'] and v['id']==r['id'] and
                   v.get(r['axis'],'all')==r['point']]
            assert len(cells)==int(r['trials'])
            fields=list(detail[0])
            for key in fields[fields.index('n'):]:
                aggregate=max if key.endswith('_max') else sum
                assert abs(aggregate(float(q[key]) for q in cells)-float(r[key]))<1e-6
            for v in cores:
                assert int(r['valid'])<=int(r[v+'_valid'])<=int(r['n'])
                if group=='support' and int(r['valid']):
                    assert abs(float(r[v+'_sum'])/int(r['valid'])-float(r[v+'_mae']))<1e-7
                if group in ('steps','controls') and v!='dev12':
                    for key,gone in [('jumps5','5'),('opposite','opposite')]:
                        if key=='opposite' and group=='controls':continue
                        assert int(r[v+'_'+key])-int(r[v+'_gone'+gone])+int(r[v+'_new'+gone])==int(r['dev12_'+key])
    table=read(root/'boundary/spectrum.csv.gz')
    assert len(table)==3888 and len(read(root/'boundary/reference.csv'))==96
    for r in read(root/'boundary/spectrum-summary.csv'):
        items=[t for t in table if all(t[k]==r[k]for k in ('id','phase','arm'))and
               (r['delay']=='all' or t['delay']==r['delay'])]
        assert len(items)==int(r['trials'])
        assert int(r['valid'])<=int(r['reference'])<=int(r['n'])
        for k in tuple(table[0])[tuple(table[0]).index('n'):]:
            assert abs(sum(float(v[k]) for v in items)-float(r[k]))<1e-6
        for build in cores:
            if int(r['valid']):
                assert abs(float(r[build+'_sum'])/int(r['valid'])-float(r[build+'_mae']))<1e-7
    print('Verified transfer panel, additional alignments and matched native build records.')
if __name__=='__main__':load_report(Path(sys.argv[1]))
