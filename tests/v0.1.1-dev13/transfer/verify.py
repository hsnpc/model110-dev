"""Check all transfer reports from the portable CSVs with the standard library."""
from pathlib import Path
import sys,csv,gzip,statistics
from hashlib import sha256
from math import isclose

def rows(f):
    with (gzip.open if f.suffix=='.gz'else open)(f,'rt')as h:return list(csv.DictReader(h))

def verify(out,base=False):
    versions=['dev11','dev12']+([] if base else ['dev13'])
    prefix='baseline-'if base else ''
    receipt=rows(out/(prefix+'receipts.csv'))
    sizes=dict(series=1728,unseen=864,mirror=2016,timbre=864,boundary=1296)
    assert len(receipt)==len(sizes)*len(versions)
    assert {(z['panel'],z['build'])for z in receipt}=={(k,v)for k in sizes for v in versions}
    for v in versions:
        cores={z['core']for z in receipt if z['build']==v}
        assert len(cores)==1 and len(next(iter(cores)))==64
        if v=='dev13' and (out.parent/'build/native.sha256').is_file():
            assert next(iter(cores))==(out.parent/'build/native.sha256').read_text().split()[0]
    if not base:assert [r for r in receipt if r['build']!='dev13']==rows(out/'baseline-receipts.csv')
    p=rows(out/'unseen/plan.csv')
    assert len(p)==96 and len(set(r['upstream'] for r in p))==48 and len(set(r['family']for r in p))==8
    assert not ({r['upstream']for r in p}&{r['upstream']for k in ('series','timbre')for r in rows(out/k/'plan.csv')})
    for panel,n in sizes.items():
        d=out/panel
        def table(name):return rows(d/(prefix+name))
        mirror=panel=='mirror'
        streams=table('trials.csv.gz' if mirror else 'streams.csv.gz')
        assert len(streams)==n*(len(versions)if mirror else 1)
        assert len({z['inputs']for z in receipt if z['panel']==panel})==1
        for v in versions:
            logs=[r for r in streams if r['build']==v] if mirror else streams
            record=next(z for z in receipt if z['panel']==panel and z['build']==v)
            assert len(logs)==n==int(record['streams'])
            for key,field in [('inputs','pcm'),('outputs','output' if mirror else v+'_stream')]:
                assert all(len(r[field])==64 for r in logs)
                assert sha256(''.join(r[field]for r in logs).encode()).hexdigest()==record[key]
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
                    assert sum(r['dev11_'+name]!=r[v+'_'+name]for r in batch)==int(row[col])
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
        details=table('common.csv.gz') if panel not in ('mirror','timbre') else []
        if details:
            for row in table('common-summary.csv'):
                if row['axis']!='all':continue
                batch=[r for r in details if r['build']==row['build']and r['window']==row['window']]
                assert int(row['meaningful'])==sum(int(row[k])for k in ('negative','neutral','positive'))
                for k in ('paired','meaningful','strict_opposite','over5','negative','neutral','positive','improved','worse'):
                    assert int(row[k])==sum(int(z[k])for z in batch)
                assert isclose(float(row['mae'])*int(row['paired']),sum(float(r['absolute'])for r in batch))
        if mirror:
            matched=table('matched.csv.gz')
            detail=table('cross.csv.gz')
            assert len(matched)==1440*len(versions) and len(detail)==4*len(matched)
            key=lambda r:(r['build'],r['id'],r['path'],r['mode'])
            digests={key(q):q['output']for q in streams}
            assert len({key(r)for r in matched})==len(matched)
            assert all(r['mirror']==digests[key(r)]for r in matched)
            primary=out.parent/'real/streams.csv'
            if primary.is_file():
                original={('dev'+z['v'],z['id'],z['path'],z['mode']):z['stream']for z in rows(primary)}
                assert all(r['primary']==original[key(r)]for r in matched)
            for build in versions:
                signatures={(r['id'],r['path'],r['mode']):r['pcm']for r in matched if r['build']==build}
                if build=='dev11':anchor=signatures
                else:assert signatures==anchor
            for row in table('cross-summary.csv'):
                if row['axis'] not in ('all','source_set'):continue
                batch=[z for z in detail if z['build']==row['build'] and z['window']==row['window'] and
                       (row['axis']=='all'or z['source_set']==row['value']or (row['value']=='all_loss'and z['source_set']!='rest'))]
                assert len(batch)==int(row['n'])
                if row['value']=='priority':assert len(batch)==19
                if row['value']=='all_loss':assert len(batch)==78
                for k in ('scheduled','paired','eligible','wrong','weak','right','supported','over1','over5','better','worse','with_zero'):
                    assert int(row[k])==sum(int(z[k])for z in batch)
                assert int(row['eligible'])==sum(int(row[k])for k in ('wrong','weak','right'))
                assert isclose(float(row['mae'])*int(row['paired']),sum(float(r['absolute'])for r in batch))
        print(panel,n,'replays accounted for in',versions)
if __name__=='__main__':verify(Path(sys.argv[1]),len(sys.argv)>2 and sys.argv[2]=='base')
