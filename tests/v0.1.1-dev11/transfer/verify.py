"""Cross-check the portable transfer report without external audio or binaries."""
from pathlib import Path
import sys, statistics
from import_legacy import read, S, digest, collect

def load_report(root):
    cores={b['build']:b['core']for b in read(root/'series/builds.csv')}
    assert set(cores)=={'dev9','dev10','dev11'} and len(set(cores.values()))==3
    assert all(cores[b['build']]==b['core'] for b in read(S/'relative/builds.csv'))
    assert read(root/'boundary/builds.csv')==read(root/'series/builds.csv')
    builds=read(root/'legacy/builds.csv')
    assert len(builds)==54
    for q in builds:
        assert cores[q['version']]==q['core'] and len(q['driver'])==64
        assert set(t['version']for t in builds if t['panel']==q['panel'] and t['subset']==q['subset'])==set(cores)
    manifest=root.parent/'build/native.sha256'
    if manifest.exists():assert cores['dev11']==manifest.read_text().split()[0]
    effects=read(root/'legacy/paired-effects.csv')
    assert len(effects)==298
    for e in effects:
        assert int(e['n'])>=int(e['shared'])>=int(e['lower'])+int(e['higher'])
        if int(e['lower'])+int(e['higher'])==0:assert e['old_shared']==e['new_shared']
    prior=collect(S)
    streams=read(root/'legacy/streams.csv.gz')
    assert len(streams)==15120
    groups=read(root/'legacy/coverage.csv')
    assert len(groups)==len(prior) and set(q['panel']for q in groups)==set(prior)
    for group in groups:
        key=group['panel']
        rows=[r for r in streams if r['panel']==key]
        assert int(group['streams'])==len(prior[key])==len(rows)
        assert len(set(z['key']for z in rows))==len(rows)
        assert int(group['changed_9_10'])==sum(r['dev9']!=r['dev10']for r in rows)
        assert int(group['changed_10_11'])==sum(r['dev11']!=r['dev10']for r in rows)
        assert next(z['ids_pcm_dev9_dev10']for z in read(root/'legacy/prior.csv')if key==z['panel'])==digest(prior[key])
        for r in rows:
            assert tuple(r[f]for f in ('pcm','dev9','dev10'))==prior[key][tuple(r['key'].split('|'))]
            assert len(r['dev11'])==64
    for metric,source,n in [('contrast','pairs',864),('summary','trials',1728)]:
        records=read(root/('legacy/relative/'+source+'.csv.gz'))
        assert len(records)==n*3
        for r in read(root/('legacy/relative/'+metric+'.csv')):
            sel=[z for z in records if z['build']==r['build'] and z.get(r['group'],'all')==r['label']]
            assert len(sel)==int(r['trials'])
            for c in ('scheduled','valid','late','departed','eligible','terminal','arrived','above5','half'):
                if c in r:assert sum(int(z[c]) for z in sel)==int(r[c])
            for k,num,den in [('mae','abs_sum','valid'),('late_mae','late_abs_sum','late')]:
                if r[k]:assert abs(sum(float(z[num])for z in sel)/int(r[den])-float(r[k]))<1e-7
    plans=read(root/'series/plan.csv')
    assert len(plans)==192 and len({r['upstream']for r in plans})==96 and len({r['family']for r in plans})==8
    assert len({r['instrument']for r in plans})==54
    assert {z['upstream']for z in plans}.isdisjoint(r['upstream']for r in read(S/'relative/plan.csv'))
    for panel,n in [('series',1728),('boundary',1296)]:
        home=root/panel
        data=read(home/'streams.csv.gz')
        assert len(data)==n
        baseline=read(home/'baseline-streams.csv.gz')
        assert len(baseline)==n and all(all(r[k]==v for k,v in z.items()) for r,z in zip(data,baseline))
        changed=read(home/'changes.csv.gz') if (home/'changes.csv.gz').exists() else []
        for g in read(home/'coverage.csv'):
            build=g['build']
            rows=[r for r in data if not g.get('id') or g['id']==r['id']]
            assert int(g['streams'])==len(rows)
            assert int(g['frames'])==sum(int(x['frames'])for x in rows)
            assert int(g['changed_callbacks'])==sum(z['build']==build and (not g.get('id') or g['id']==z['id'])for z in changed)
            for metric,field in [('stream','changed_streams'),('rings','changed_ring_streams'),('detection','changed_detection_streams')]:
                assert int(g[field])==sum(z[build+'_'+metric]!=z['dev9_'+metric]for z in rows)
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
                if group in ('steps','controls') and v!='dev11':
                    for key,gone in [('jumps5','5'),('opposite','opposite')]:
                        if key=='opposite' and group=='controls':continue
                        assert int(r[v+'_'+key])-int(r[v+'_gone'+gone])+int(r[v+'_new'+gone])==int(r['dev11_'+key])
    direct=read(root/'boundary/direct.csv.gz')
    for row in read(root/'boundary/direct-summary.csv'):
        samples=[r for r in direct if r['id']==row['id']]
        coverage=[r for r in read(root/'boundary/streams.csv.gz') if r['id']==row['id']]
        assert len(coverage)==int(row['streams'])
        assert len(samples)==int(row['changed_callbacks'])
        for k,name in [('stream','changed_streams'),('detection','changed_detection'),('rings','changed_rings')]:
            assert int(row[name])==sum(r['dev10_'+k]!=r['dev11_'+k]for r in coverage)
        coords='delay align ref mode sign'.split()
        assert len({tuple(r[q]for q in coords)for r in samples})==int(row['changed_streams'])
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
