"""Check all transfer reports from the portable CSVs with the standard library."""
from pathlib import Path
import sys,csv,gzip,statistics
from hashlib import sha256
from math import isclose

def rows(f):
    with (gzip.open if f.suffix=='.gz'else open)(f,'rt')as h:return list(csv.DictReader(h))

def verify(out,base=False):
    frozen=out/'baseline.sha256'
    if frozen.exists():
        for line in frozen.read_text().splitlines():
            checksum,relative=line.split('  ',1)
            assert sha256((out/relative).read_bytes()).hexdigest()==checksum,relative
    stamp=out/"vibrato.sha256"
    if stamp.exists():
        for line in stamp.read_text().splitlines():
            checksum,relative=line.split("  ",1)
            assert sha256((out/relative).read_bytes()).hexdigest()==checksum,relative
    versions=['dev13','dev14']+([] if base else ['dev15'])
    prefix='baseline-'if base else ''
    tag="before-" if base else ""
    vdetail=rows(out/"release"/(tag+"vibrato.csv"))
    assert len(vdetail)==144*len(versions)
    for z in rows(out/"release"/(tag+"vibrato-summary.csv")):
        if z["axis"]!="all":continue
        held=[r for r in vdetail if r["build"]==z["build"]]
        assert len(held)==144
        for k in ("usable","common","supported","timed"):
            assert int(z[k])==sum(int(r[k])for r in held)
        for k in ("amplitude","amplitude_error","phase_delay_ms"):
            assert isclose(float(z[k+"_median"]),statistics.median(float(r[k])for r in held if r[k]))
    receipt=rows(out/(prefix+'receipts.csv'))
    sizes=dict(series=1728,unseen=864,mirror=2016,timbre=864,boundary=1296,reserve=864,hold=576,branch=648,fresh=774,release=1152)
    assert len(receipt)==len(sizes)*len(versions)
    visibility=rows(out/(prefix+'visibility.csv'))
    for a,b in [('dev13','dev14')]+([] if base else [('dev14','dev15'),('dev13','dev15')]):
        changes=[r for r in visibility if r['previous']==a and r['build']==b]
        assert len(changes)==len(sizes)
        assert sum(int(r['streams'])for r in changes)==10782
        for z in changes:assert int(z['streams'])==sizes[z['panel']]
    assert {(z['panel'],z['build'])for z in receipt}=={(k,v)for k in sizes for v in versions}
    for v in versions:
        cores={z['core']for z in receipt if z['build']==v}
        assert len(cores)==1 and len(next(iter(cores)))==64
        if v=='dev15' and (out.parent/'build/native.sha256').is_file():
            assert next(iter(cores))==(out.parent/'build/native.sha256').read_text().split()[0]
    if not base:assert [r for r in receipt if r['build']!='dev15']==rows(out/'baseline-receipts.csv')
    p=rows(out/'reserve/plan.csv')
    assert len(p)==96 and len(set(r['upstream'] for r in p))==48 and len(set(r['family']for r in p))==8
    assert not ({r['upstream']for r in p}&{r['upstream']for k in ('series','timbre','unseen')for r in rows(out/k/'plan.csv')})
    p=rows(out/'fresh/plan.csv')
    assert len(p)==86 and len(set(r['upstream']for r in p))==43 and len(set(r['family']for r in p))==8
    assert not ({r['upstream']for r in p}&{r['upstream']for k in ('series','timbre','unseen','reserve','release')for r in rows(out/k/'plan.csv')})
    q=rows(out/'release/plan.csv')
    assert len(q)==128 and len(set(r['upstream']for r in q))==16
    assert all(len(set(z['shape'] for z in q if z['upstream']==r['upstream']))==8 for r in q)
    exposure=rows(out/'fresh/exposure.csv')
    assert {r['upstream']for r in exposure}=={r['upstream']for r in p}
    assert len(exposure)==43 and len({r['upstream'] for r in exposure if int(r['extended_reserve'])})==14
    speed=rows(out/(prefix+'matched-speed.csv'))
    assert len(speed)==8*len(versions)
    for z in speed:
        assert int(z['matched'])+int(z['gained'])==int(z['half'])
        assert int(z['matched'])+int(z['lost'])==int(next(q['half']for q in speed if q['group']==z['group'] and q['panel']==z['panel'] and q['build']=='dev14'))
    for panel,n in sizes.items():
        d=out/panel
        def table(name):return rows(d/(prefix+name))
        mirror=panel=='mirror'
        streams=table('trials.csv.gz' if mirror else 'streams.csv.gz')
        assert len(streams)==n*(len(versions)if mirror or panel=="hold" else 1)
        assert len({z['inputs']for z in receipt if z['panel']==panel})==1
        for v in versions:
            logs=[r for r in streams if r['build']==v] if mirror or panel=="hold" else streams
            record=next(z for z in receipt if z['panel']==panel and z['build']==v)
            assert len(logs)==n==int(record['streams'])
            for key,field in [('inputs','pcm'),('outputs','output' if mirror or panel=='hold' else v+'_stream')]:
                assert all(len(r[field])==64 for r in logs)
                assert sha256(''.join(r[field]for r in logs).encode()).hexdigest()==record[key]
            if v!='dev13':
                for z in visibility:
                    if z['build']!=v or z['panel']!=panel:continue
                    prev=z['previous']
                    if mirror or panel=='hold':
                        old=[r for r in streams if r['build']==prev]
                        for k in ('stream','detection','rings'):
                            field='output' if k=='stream' else k
                            assert int(z[k])==sum(a[field]!=b[field] for a,b in zip(old,logs,strict=True))
                    else:
                        for k in ('stream','detection','rings'):
                            assert int(z[k])==sum(r[prev+'_'+k]!=r[v+'_'+k] for r in logs)
            if panel=='hold':
                turns=[z for z in table('readings.csv.gz') if z['build']==v and z['window']=='turn' and z['old']!='nan']
                ref=next(z for z in table('summary.csv') if z['build']==v and z['window']=='turn' and z['axis']=='all')
                assert len(turns)==int(ref['historical'])
                for field in ('old','delta','direct','primary','mirror'):
                    assert int(ref[field+'_wrong'])==sum(float(z[field])<-.1 for z in turns)
                    assert int(ref[field+'_weak'])==sum(abs(float(z[field]))<=.1 for z in turns)
                    assert int(ref[field+'_right'])==sum(float(z[field])>.1 for z in turns)
                    assert int(ref[field+'_missing'])==sum(z[field]=='nan' for z in turns)
                assert int(ref['matched'])==len(turns)-int(ref['delta_missing'])
                omitted=table('omitted.csv.gz')
                for q in table('omitted-summary.csv'):
                    if q['build']!=v:continue
                    cohort=[r for r in omitted if all(r[k]==q[k]for k in ('build','after_ms','dropped'))]
                    assert len(cohort)==288==int(q['streams'])
                    for col in ('correct','net_correct','halfway'):
                        times=[float(r[col]) for r in cohort if r[col]]
                        assert len(times)==int(q[col])
                        assert isclose(statistics.median(times),float(q[col+'_median_ms']))
                timings=table('timing.csv.gz')
                for key in ('paired','primary','mirror'):
                    by_arm=[r for r in timings if r['build']==v and r['arm']==key]
                    ref=next(z for z in table('speed.csv')if z['axis']=='all' and z['arm']==key and z['build']==v)
                    assert len(by_arm)==int(ref['n'])==288
                    for measure in ('correct','net_correct','halfway','recovered'):
                        values=[float(z[measure])for z in by_arm if z[measure]]
                        assert len(values)==int(ref[measure])
                        assert isclose(statistics.median(values),float(ref[measure+'_ms']))
                    for measure in ('overshoot','lagged','wrong','weak','right','after','supported'):
                        assert sum(int(z[measure])for z in by_arm)==int(ref[measure])
                continue
            if mirror:
                batch=[r for r in logs if r['path']not in ('dry','fixed')]
                ref=next(r for r in table('summary.csv')if r['axis']=='all'and r['build']==v)
                assert len(batch)==1440==int(ref['trials'])
                for k in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','hold1','hold5','valid','over5'):
                    assert int(ref[k])==sum(int(r[k])for r in batch)
                assert int(ref['unresolved'])==sum(r['over1_run']=='1'and r['terminal3']=='0'for r in batch)
                continue
            for row in table('coverage.csv'):
                if row['build']!=v or row.get('family','all')!='all':continue
                batch=[r for r in streams if row.get('id','all')=='all' or r['id']==row['id']]
                assert int(row['streams'])==len(batch) and int(row['frames'])==sum(int(r['frames'])for r in batch)
                for name,col in [('stream','changed_streams'),('detection','changed_detection_streams'),('rings','changed_ring_streams')]:
                    assert sum(r['dev13_'+name]!=r[v+'_'+name]for r in batch)==int(row[col])
            if panel=='timbre':
                details=table('comparisons.csv.gz')
                for ref in table('summary.csv'):
                    if ref['build']!=v or ref['axis']!='all':continue
                    batch=[r for r in details if all(r[k]==ref[k]for k in ('build','comparison','window'))]
                    assert len(batch)==144==int(ref['pairs'])
                    assert int(ref['common'])==sum(int(z['common'])for z in batch)
                    assert isclose(float(ref['absolute']),sum(float(z['absolute'])for z in batch))
                continue
            arms=table('arms.csv.gz')
            for ref in table('summary.csv'):
                if ref['build']!=v or ref['axis']!='all':continue
                batch=[r for r in arms if r['build']==v and ('id'not in ref or r['id']==ref['id'])]
                assert len(batch)==int(ref['n'])
                for k in ('scheduled','valid','opposite1','opposite5','half','opposite','near5','jumps5','adjusted_opposite1'):
                    if k in ref:assert int(ref[k])==sum(int(z[k])for z in batch)
                if 'half' in ref:assert float(ref['half_median_ms'])==statistics.median(float(r['half_ms'])for r in batch if r['half_ms'])
        details=table('common.csv.gz') if panel not in ('mirror','timbre','hold') else []
        if details:
            for row in table('common-summary.csv'):
                if row['axis']!='all':continue
                batch=[r for r in details if r['build']==row['build']and r['window']==row['window']]
                assert int(row['meaningful'])==sum(int(row[k])for k in ('negative','neutral','positive'))
                for k in ('paired','meaningful','strict_opposite','over5','negative','neutral','positive','improved','worse'):
                    assert int(row[k])==sum(int(z[k])for z in batch)
                assert isclose(float(row['mae'])*int(row['paired']),sum(float(r['absolute'])for r in batch))
        if panel in ('fresh','release'):
            for label,expected in [('handoff',4*n),('follow',2*n)]:
                records=table(label+'.csv.gz')
                assert len(records)==expected*len(versions)
                for total in table(label+'-summary.csv'):
                    if total['axis']!='all':continue
                    batch=[q for q in records if q['build']==total['build'] and q['window']==total['window']]
                    assert int(total['n'])==len(batch)
                    for k in list(total)[list(total).index('n')+1:]:
                        assert isclose(float(total[k]),sum(float(x[k])for x in batch),abs_tol=1e-7)
                    if label=='follow':
                        assert all(int(r['incomplete'])+int(r['terminal_support'])==1 for r in batch)
                        assert all(int(r['breach'])==sum(int(r[k])for k in ('confirmed_return','unresolved_complete','unsupported_end'))for r in batch)
        if mirror:
            step_data=table('native-steps.csv.gz')
            for z in table('step-summary.csv'):
                if z['axis']!='all':continue
                sample=[q for q in step_data if q['window']==z['window'] and q['build']==z['build']]
                assert len(sample)==576
                for key in ('scheduled','supported','common','opposed','against1','against5','added1','removed1','positive','spikes','slide1','slide3'):
                    assert sum(int(q[key]) for q in sample)==int(z[key])
                for key in ('variation','net','backslide'):
                    assert isclose(sum(float(q[key])for q in sample),float(z[key]),abs_tol=1e-8)
            matched=table('matched.csv.gz')
            detail=table('cross.csv.gz')
            assert len(matched)==1440*len(versions) and len(detail)==4*len(matched)
            key=lambda r:(r['build'],r['id'],r['path'],r['mode'])
            digests={key(q):q['output']for q in streams}
            assert len({key(r)for r in matched})==len(matched)
            assert all(r['mirror']==digests[key(r)]for r in matched)
            primary=out.parent/'real/streams.csv'
            if primary.is_file():
                original={('dev'+z['v'],z['id'],z['path'],z['mode']):z['stream']for z in rows(primary) if z.get('arm','primary')=='primary'}
                available={k[0] for k in original}
                assert all(r['primary']==original[key(r)] for r in matched if r['build'] in available)
            for build in versions:
                signatures={(r['id'],r['path'],r['mode']):r['pcm']for r in matched if r['build']==build}
                if build=='dev13':anchor=signatures
                else:assert signatures==anchor
            for row in table('cross-summary.csv'):
                if row['axis'] not in ('all','source_set'):continue
                batch=[z for z in detail if z['build']==row['build'] and z['window']==row['window'] and
                       (row['axis']=='all'or z['source_set']==row['value']or (row['value']=='all_loss'and z['source_set']!='rest'))]
                assert len(batch)==int(row['n'])
                if row['value']=='priority':assert len(batch)==80
                if row['value']=='all_loss':assert len(batch)==222
                for k in ('scheduled','paired','eligible','wrong','weak','right','supported','over1','over5','better','worse','with_zero'):
                    assert int(row[k])==sum(int(z[k])for z in batch)
                assert int(row['eligible'])==sum(int(row[k])for k in ('wrong','weak','right'))
                assert isclose(float(row['mae'])*int(row['paired']),sum(float(r['absolute'])for r in batch))
        print(panel,n,'replays accounted for in',versions)
if __name__=='__main__':verify(Path(sys.argv[1]),len(sys.argv)>2 and sys.argv[2]=='base')
