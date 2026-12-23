"""Cross-check the acquisition, waveform and three-core MONO summaries without raw audio."""
from collections import Counter
import csv, gzip, json, math, sys
from pathlib import Path
sys.dont_write_bytecode=True
import three_versions

root=Path(__file__).resolve().parents[3]/'validation'
dest=Path(sys.argv[1]) if len(sys.argv)>1 else root/'v0.1.1-dev13/bank'
def read(name,folder=dest):
    with (folder/name).open(newline='') as f:
        return list(csv.DictReader(f))
def data(name,folder=dest):
    return json.loads((folder/name).read_text())
def only(rows,**filters):
    row,=[r for r in rows if all(r[k]==v for k,v in filters.items())]
    return row
def key(row):
    return tuple(row[k] for k in ['panel','id','rate','route','mode','pad'])
earlier=root/'v0.1.1-dev11/bank'
previous=root/'v0.1.1-dev12/bank'
info=data('coverage.json')
assert info['dev13_native_total']==69390 and info['full_stream_callbacks']==4841472
assert info['dev13_auxiliary_total']==24693
assert info['dev13_panels']==dict(native=32470,offset=12160,balanced=24760)
assert info['dev13_core']==data('probes/run.json')['core_sha256']==data('acoustic/v018.json')['core']
for path,tag in [(earlier,'dev11'),(previous,'dev12')]:
    assert info[tag+'_core']==data('coverage.json',path)[tag+'_core']
    assert info[tag+'_core']==data('probes/run.json',path)['core_sha256']
    assert gzip.decompress((path/'inputs.csv.gz').read_bytes())==gzip.decompress((dest/'inputs.csv.gz').read_bytes())
    for table,n in [('paired-hashes.csv',9),('control-hashes.csv',16)]:
        old=read(table,path)
        same=0
        for x,y in zip(old,read(table),strict=True):
            assert x['table']==y['table'] and x['dev9']==y['dev9']
            same+=x[tag]==y['dev13']
        assert len(old)==n
        print('Matching tables vs',tag,table,same,'of',n)
    for table,column,n in [('ocarina-streams.csv','sha',324),('muted-streams.csv','mono',864)]:
        records=read(table,path)
        assert len(records)==n
        for a,b in zip(records,read(table),strict=True):
            assert all(a[k]==b[k] for k in ('mode','pad','align','rate','pcm','frames','strobe','dev9_'+column))
        print('Matching four-channel strobe sets vs',tag,table,n)
groups=read('three-versions.csv')
assert len(groups)==80 and groups==three_versions.table(dest)
for family,count in [('family',8),('instrument',71)]:
    rows=[r for r in groups if r['axis']==family]
    assert len(rows)==count
    for k in groups[0]:
        if k in ('family','axis','value'):continue
        assert sum(int(r[k]) for r in rows)==int(groups[0][k]),k
for r in groups:
    for k in r:
        if k.startswith('dev11_') and '_step_' not in k and '_excursion_' not in k:
            assert r[k]==r[k.replace('dev11','dev12')]==r[k.replace('dev11','dev13')],(k,r)
assert read('changed-labels.csv')==read('changed-arrivals.csv')==[]
summ=only(read('summary.csv'),panel='all',axis='total',value='all')
assert summ==only(read('summary.csv',previous),panel='all',axis='total',value='all')
assert int(summ['clips'])==3247 and int(summ['trials'])==69390
assert sum({r['test']:int(r['trials']) for r in read('control-versions.csv')}.values())==24693
for row in read('control-versions.csv'):
    assert row['dev11']==row['dev12']==row['dev13']
    assert row['dev12_changed_sequences']==row['dev13_changed_sequences']=='0'
all_changes={}
for loc,version in ((previous,'dev12'),(dest,'dev13')):
    for r in read('changed-streams.csv',loc):
        entry=all_changes.setdefault(key(r),dict.fromkeys(('dev11','dev12','dev13'),r['dev9']))
        assert entry['dev11']==r['dev9']
        entry[version]=r[version]
ring_rows=read('three-rings.csv')
edits=read('three-edits.csv')
assert len(all_changes)==len(ring_rows) and set(all_changes)==set(map(key,edits))==set(map(key,ring_rows))
assert all(r['dev11_rings']==r['dev12_rings']==r['dev13_rings'] for r in ring_rows)
for row in ring_rows:
    for version in ['dev11','dev12','dev13']:
        assert row[version+'_hash']==all_changes[key(row)][version]
for tag in ['dev11','dev12']:
    counts=Counter()
    different=[r for r in edits if r[tag+'_hz']!=r['dev13_hz']]
    for e in different:
        expected=1200*math.log2(float(e['dev13_hz'])/float(e[tag+'_hz']))
        assert abs(expected-float(e['change_vs_'+tag]))<1e-9
        counts[key(e)]+=1
    for r in ring_rows:
        assert counts[key(r)]==int(r['edits_vs_'+tag])
    if tag=='dev11':
        assert len(counts)==info['changed_streams']
        pairs=read('changed.csv')
    else:
        pairs=read('since-dev12.csv') if (dest/'since-dev12.csv').exists() else []
    assert len(pairs)==len(different)
    assert {key(e)+(e['sample'],) for e in pairs}=={key(e)+(e['sample'],) for e in different}
    print('Changes vs',tag,'streams',len(counts),'readings',len(different))
micro=read('microsteps.csv')
assert len(micro)==80
for new,old in zip(micro,read('microsteps.csv',previous),strict=True):
    for k in new:
        if not k.startswith('dev13'):
            assert old[k]==new[k]
    group=only(groups,**{k:new[k] for k in ('axis','value','family')})
    assert group['pairs']==new['pairs'] and group['triples']==new['triples']
    for metric in ('step_1','excursion_1'):
        assert group['dev13_'+metric]==new['dev13_'+metric]
records=read('direction.csv')
assert len(records)==54
detail=read('direction-changes.csv')
for row in records:
    assert int(row['scheduled'])==sum(int(row[k])for k in ('valid','unavailable','target_switch','off_note'))
    count=sum(1 for item in detail if item['lag_hops']==row['lag_hops'] and item['kind']==row['direction'] and row['family'] in ('all',item['family']))
    assert count==int(row['changes'])
print('Confirmed 69,390 starts, 24,693 auxiliary trials, 71 instruments and three-engine motion data.')

import direct
direct.run(dest,audit=True)

trace=read('limits-frames.csv')
traced={key(r)+(r['sample'],):r for r in trace}
assert len(trace)==len(traced)==len(read('changed.csv'))
assert len(read('limits-streams.csv'))==info['changed_streams']
by_path=Counter(r['branch'] for r in trace)
for r in read('limits-summary.csv'):
    assert int(r['edits'])==(len(trace) if r['branch']=='all' else by_path[r['branch']])
for r in read('changed.csv'):
    state=traced[key(r)+(r['sample'],)]
    assert state['target_hz']==r['target_hz']
    for ver in ('dev9','dev13'):
        err=1200*math.log2(float(r[ver+'_hz'])/float(r['target_hz']))
        assert abs(float(state[ver+'_c'])-err)<1e-9
    assert abs(float(state['dev13_c']))<=56.000001
assert read('control-changes.csv')==[]
ranges=read('range-edits.csv')
changed={r['row']:r for r in read('control-differences.csv') if r['table']=='probes/frames.csv.gz'}
assert len(ranges)==len(changed)
for item in ranges:
    raw=changed[item['row']]
    assert raw['column']=='hz'
    for tag in ['dev9','dev13']:
        assert float(raw[tag])==float(item[tag+'_hz'])
    assert abs(float(item['change_c'])-1200*math.log2(float(raw['dev13'])/float(raw['dev9'])))<1e-9
for tag in ['extra','levels']:
    if not (dest/(tag+'-rings.csv')).exists():continue
    aux=read(tag+'-rings.csv')
    assert len(aux)==int(only(read('control-hashes.csv'),table=tag+'.csv')['changed_rows'])
    for row in aux:
        assert row['dev11_rings']==row['dev12_rings']==row['dev13_rings']
        assert row['dev11_hash']==row['dev12_hash']!=row['dev13_hash']
    assert sum(int(r['edits_vs_dev12'])for r in aux)==len(read(tag+'-edits.csv'))
print('Publication paths, transformed recordings and extra strobe captures checked.')
