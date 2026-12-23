"""Independent, audio-free checks on the portable instrument-bank results."""
from pathlib import Path
from collections import defaultdict, Counter
import csv
import gzip
import hashlib
import json
import math
import sys
from statistics import mean
import restoration

ARCHIVE=Path(__file__).resolve().parents[3]/'validation'
TAGS=('dev12','dev13','dev14')
KEY='panel id rate route mode pad'.split()
PAST={t:ARCHIVE/('v0.1.1-'+t)/'bank' for t in TAGS[:2]}


def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as file:
        return list(csv.DictReader(file))


def key(row,extra=()):
    return tuple(row[k]for k in [*KEY,*extra])


def content(path):
    raw=path.read_bytes()
    return hashlib.sha256(gzip.decompress(raw)if path.suffix=='.gz'else raw).hexdigest()


def verify(dest):
    info=json.loads((dest/'coverage.json').read_text())
    assert info['dev14_panels']=={'native':32470,'balanced':24760,'offset':12160}
    assert sum(info['dev14_panels'].values())==info['dev14_native_total']==69390
    assert info['full_stream_callbacks']==4841472
    assert info['dev14_core']==json.loads((dest/'probes/run.json').read_text())['core_sha256']
    assert info['dev14_core']==json.loads((dest/'acoustic/v018.json').read_text())['core']
    assert len(read(dest/'inputs.csv.gz'))==12988
    for tag,folder in PAST.items():
        assert info[tag+'_core']==json.loads((folder/'coverage.json').read_text())[tag+'_core']
        assert content(folder/'inputs.csv.gz')==content(dest/'inputs.csv.gz')
        for name,n in [('paired-hashes.csv',9),('control-hashes.csv',16)]:
            old,current=read(folder/name),read(dest/name)
            assert len(old)==len(current)==n
            for a,b in zip(old,current):
                assert a['table']==b['table'] and a['dev9']==b['dev9']
                if (dest/b['table']).exists():
                    assert content(dest/b['table'])==b['dev14']
    print('Primary capture',info['dev14_native_total'],'starts,',info['full_stream_callbacks'],'callbacks, 12,988 matched PCM hashes.')
    runs=read(dest/'three-versions.csv')
    assert len([r for r in runs if r['axis']=='family'])==8
    assert len([r for r in runs if r['axis']=='instrument'])==71
    total,=[r for r in runs if r['axis']=='total']
    assert (total['starts'],total['clips'])==('69390','3247')
    for kind in ('family','instrument','band','mode'):
        for k in total:
            if k in ('family','value','axis') or (kind=='mode' and k=='clips'):continue
            assert int(total[k])==sum(int(r[k])for r in runs if r['axis']==kind), (kind,k)
    for name in ('changed-labels','changed-arrivals','control-changes'):
        count=len(read(dest/(name+'.csv')))
        print(name,count)
        assert not count, 'Changed acquisition requires a separate review.'
    for tag in TAGS:
        print(tag,'lock, empty, wrong, octave, continuous',
              *(total[tag+'_'+f]for f in ('lock','empty','bad_run','oct_run','continuous_note')))
    controls=read(dest/'control-versions.csv')
    assert sum({r['test']:int(r['trials'])for r in controls}.values())==info['dev14_auxiliary_total']==24693
    assert sum(int(r['dev14_changed_sequences'])for r in controls)==0
    for label in ['three','levels','extra']:
        runs=read(dest/(label+'-rings.csv'))
        edits=read(dest/(label+'-edits.csv'))
        groups=defaultdict(list)
        for item in edits:
            groups[key(item)].append(item)
        for r in runs:
            assert not int(r['track_differences']) and len({r[t+'_rings']for t in TAGS})==1
            events=groups.pop(key(r),[])
            for tag in TAGS[:2]:
                count=0
                for e in events:
                    c=1200*math.log2(float(e['dev14_hz'])/float(e[tag+'_hz']))
                    assert math.isclose(c,float(e['change_vs_'+tag]),abs_tol=1e-10)
                    count+=int(c!=0.)
                assert count==int(r['edits_vs_'+tag])
                assert bool(count)==(r[tag+'_hash']!=r['dev14_hash'])
        assert not groups
        if label=='three':
            expected={}
            for tag,f in zip(TAGS,[*PAST.values(),dest]):
                for item in read(f/'changed-streams.csv'):
                    hashes=expected.setdefault(key(item),dict.fromkeys(TAGS,item['dev9']))
                    hashes[tag]=item[tag]
            assert len(expected)==len(runs)
            for row in runs:
                assert all(row[t+'_hash']==expected[key(row)][t] for t in TAGS)
            for tag in TAGS[:2]:
                print('Primary changes against',tag,sum(bool(int(r['edits_vs_'+tag])) for r in runs),
                      'starts,',sum(int(r['edits_vs_'+tag])for r in runs),'callbacks')
        print(label,len(runs),'four-channel matches,',sum(int(r['hops'])for r in runs),'callbacks per build')
    staged=read(dest/'limits-frames.csv')
    details=read(dest/'local.csv')
    edits={key(r,['sample']):r for r in read(dest/'three-edits.csv')if float(r['change_vs_dev13'])}
    assert len(edits)==len(staged)==len(details)
    for stage,entry in zip(staged,details,strict=True):
        mark=key(stage,['sample'])
        assert mark==key(entry,['sample'])
        obs=edits.pop(mark)
        assert all(stage[k]==entry[k]for k in ['before','after'])
        for tag in ['dev13','dev14']:
            c=1200*math.log2(float(obs[tag+'_hz'])/float(stage['target_hz']))
            assert math.isclose(float(stage[tag+'_c']),c,abs_tol=1e-9)
        for src in ['long','short','center_long','center_short']:
            if not entry[src+'_hz']:continue
            for tag in TAGS:
                expected=1200*math.log2(float(obs[tag+'_hz'])/float(entry[src+'_hz']))
                assert math.isclose(expected,float(entry[src+'_'+tag]),abs_tol=1e-9)
    assert not edits
    for row in read(dest/'local-summary.csv'):
        if row['axis']!='total':continue
        method=row['method']
        valid=[v for v in details if v[method+'_hz']]
        assert len(valid)==int(row['supported'])
        for tag in TAGS:
            counts=defaultdict(list)
            for r in valid:
                counts[r['id']].append(abs(float(r[method+'_'+tag])))
            error=mean(mean(g)for g in counts.values())
            assert math.isclose(float(row[tag+'_clip_mae']),error,abs_tol=1e-9)
    print('Matched diagnostic pitch, direct edits and four source estimates on',len(staged),'revised readings.')
    cases=read(dest/'crossings.csv')
    fields=Counter()
    for item in cases:
        threshold=float(item['limit'])
        a,b,c=[float(item[t])>threshold for t in TAGS]
        assert len({a,b,c})>1
        for kind,value in [('total','all'),('family',item['family']),('instrument',item['instrument'])]:
            k=(kind,value,item['kind'],threshold)
            for metric,n in [('added',c>b),('removed',c<b),('vs12',c-a)]:
                fields[k,metric]+=n
    checks=read(dest/'thresholds.csv')
    assert len(checks)==960
    for row in checks:
        k=row['axis'],row['value'],row['kind'],float(row['limit'])
        added=fields.pop((k,'added'),0)
        removed=fields.pop((k,'removed'),0)
        assert added==int(row['added']) and removed==int(row['removed'])
        assert added-removed==int(row['dev14'])-int(row['dev13'])
        assert fields.pop((k,'vs12'),0)==int(row['dev14'])-int(row['dev12'])
    assert not fields
    print('Verified all',len(cases),'per-sample step and reversal threshold changes.')
    for r in read(dest/'tick-summary.csv'):
        assert (r['ticks'],r['missing'],r['segments'])==('493614','72651','44982')
        assert int(r['gained'])-int(r['lost'])==int(r['dev14_within'])-int(r['dev13_within'])
    table=read(dest/'ticks.csv')
    for row in read(dest/'tick-summary.csv'):
        tolerance=int(row['tolerance'])
        for tag in TAGS[:2]:
            diff=sum((abs(float(item['dev14']))<=tolerance)-(abs(float(item[tag]))<=tolerance)for item in table)
            assert int(row['dev14_within'])-int(row[tag+'_within'])==diff
    for name,n in [('direction',54),('movement',8),('sensitivity',360)]:
        file=name+'-baseline.csv'
        frozen=dest/file
        if not frozen.is_file():
            frozen=ARCHIVE/'v0.1.1-dev14/bank'/file
        old=read(frozen)
        current=read(dest/(name+'.csv'))
        if name=='movement':
            current=[r for r in current if r['before']=='dev12' and r['after']=='dev13']
        assert len(old)==len(current)==n
        for a,b in zip(old,current,strict=True):
            assert all(a[k]==b[k] for k in a)
    print('Matched 54 direction, 8 movement and 360 threshold records to the frozen dev12 and dev13 baselines.')
    changes=read(dest/'direction-changes.csv')
    summary=read(dest/'direction.csv')
    sensitivity=read(dest/'sensitivity.csv')
    assert len(summary)==54
    for r in summary:
        valid=int(r['valid'])
        assert valid+sum(int(r[k])for k in ('unavailable','target_switch','off_note'))==int(r['scheduled'])
        rows=[q for q in changes if q['lag_hops']==r['lag_hops'] and q['kind']==r['direction']
              and r['family'] in ('all',q['family'])]
        assert len(rows)==int(r['changes'])
        assert int(r['edits'])==sum(q['dev14']!=q['dev13']for q in rows)
        still=r['direction']=='still'
        bins=[q for q in sensitivity if all(r[k]==q[k] for k in ('family','lag_hops','direction'))and q['limit']=='0.25']
        assert valid==sum(int(q['valid'])for q in bins)
        for tag in TAGS:
            assert all(int(r[tag+'_'+a])==sum(int(q[tag+'_'+b]) for q in bins)
                       for a,b in [('flat','flat'),('wrong','opposite'),('right','right')])
            if not still:
                assert valid==sum(int(r[tag+'_'+m])for m in ['right','flat','wrong'])
        for tag in TAGS[:2]:
            for category in ('right','flat','wrong'):
                def hit(q,t):
                    d=float(q[t])
                    if category=='flat':return abs(d)<=.25
                    if still or abs(d)<=.25:return False
                    return ((d>0)==(q['kind']=='up'))==(category=='right')
                assert sum(hit(q,'dev14')-hit(q,tag)for q in rows)==int(r['dev14_'+category])-int(r[tag+'_'+category])
    revised=restoration.assess(dest)
    restoration.audit(dest,revised)
    assert [{k:str(v)for k,v in r.items()}for r in revised]==read(dest/'restoration.csv')
    print('Matched natural-direction regressions and recoveries by interval, family and instrument.')
    for lag in ('0','1.5'):
        moving=[r for r in summary if r['family']=='all' and r['lag_hops']==lag and r['direction']!='still']
        still,=[r for r in summary if r['family']=='all' and r['lag_hops']==lag and r['direction']=='still']
        for tag in TAGS:
            print('Lag',lag,tag,'correct, opposite, flat',
                  *(sum(int(r[tag+'_'+k]) for r in moving)for k in ['right','wrong','flat']),
                  'still flat',still[tag+'_flat'])
    for study,field,n in [('muted','mono',864),('ocarina','sha',324)]:
        candidate=read(dest/(study+'-streams.csv'))
        assert len(candidate)==info[study+'_total']==n
        assert sum(int(r['frames'])for r in candidate)==info[study+'_callbacks']
        for tag,folder in PAST.items():
            old=read(folder/(study+'-streams.csv'))
            count=0
            for a,b in zip(old,candidate,strict=True):
                assert all(a[k]==b[k]for k in ['pcm','strobe','frames','rate','mode','align','pad'])
                count+=int(a[tag+'_'+field]!=b['dev14_'+field])
            print(study,'vs',tag,count,'changed streams out of',n,'all four strobe channels matched')
    plateau=read(dest/'plateau.csv')
    assert len(plateau)==16
    edits={key(e,['sample']):e for e in read(dest/'three-edits.csv')}
    for part in ['233','350']:
        selection=[r for r in plateau if r['pad']==part]
        assert len(selection)==8
        for row in selection:
            step=key(row,['sample'])
            for tag in ['dev13','dev14']:
                if step in edits:
                    expected=1200*math.log2(float(edits[step][tag+'_hz'])/float(row['relative_to_hz']))
                    assert math.isclose(float(row[tag+'_c']),expected,abs_tol=1e-9)
                else:
                    assert row['dev13_c']==row['dev14_c']
            if row['sample']=='43050':
                assert row['dev13_path']=='plateau_start' and row['dev14_path']=='reversal'
            if row['sample']=='45150':
                assert row['dev13_path']=='plateau_continuation' and row['dev14_path']=='plateau_start'
    print('Matched the two delayed plateau starts to the original pitched callbacks.')
    spots=read(dest/'alignment-crossings.csv')
    for event in spots:
        delta=1200*math.log2(float(event['dev14_hz'])/float(event['dev13_hz']))
        assert math.isclose(float(event['delta_c']),delta,abs_tol=1e-9)
        assert any((float(event['dev14_excursion_c'])>c)!=(float(event['dev13_excursion_c'])>c)
                   for c in [1,3])
    for study in ['ocarina','muted']:
        for c in [1,3]:
            def total(folder,tag):
                rows=[r for r in read(folder/(study+'-summary.csv'))if r['axis']=='all']
                if study=='ocarina':
                    return int(next(r for r in rows if r['version']==tag)['excursion_'+str(c)])
                return int(rows[0][tag+'_over'+str(c)])
            a=total(PAST['dev13'],'dev13')
            b=total(dest,'dev14')
            delta=sum((float(e['dev14_excursion_c'])>c)-(float(e['dev13_excursion_c'])>c)
                      for e in spots if e['study']==study)
            assert delta==b-a
            print(study,'excursions over',c,'cent(s)',total(PAST['dev12'],'dev12'),a,b)
    print('Verified all bank comparisons.')


if __name__=='__main__':
    verify(Path(sys.argv[1])if len(sys.argv)>1 else ARCHIVE/'v0.1.1-dev14/bank')
