"""Verify the comparison and optionally the exact source package. Requires only Python's standard library."""
import csv, gzip, json, os, subprocess, sys, hashlib, zipfile
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError('Enable Python assertions')
here=Path(__file__).resolve().parent
root=here.parents[1]
base=root/'validation/v0.1.1-dev12'
out=root/'validation/v0.1.1-dev13'
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(name,p=out):
    f=p/name
    with (gzip.open(f,'rt') if f.suffix=='.gz' else f.open()) as h:return list(csv.DictReader(h))
def only(name,**kw):
    hits=[r for r in read(name)if all(r[k]==str(v) for k,v in kw.items())]
    assert len(hits)==1,(name,kw,len(hits))
    return hits[0]
def vals(r,k):return [int(r[j])for j in k.split()]
def count(name,n):
    a=read(name)
    assert len(a)==n,(name,n,len(a))
    return a
def check_codes():
    identity=out/'build'
    core=json.loads((identity/'build.json').read_text())['core_sha256']
    assert core==json.loads((identity/'primary.json').read_text())['core']==(identity/'native.sha256').read_text().split()[0]
    assert (identity/'native.sha256').read_bytes()==(identity/'rebuilt.sha256').read_bytes()
    assert only('transfer/series/builds.csv',build='dev13')['core']==core
    print('Final core',core)
    if len(sys.argv)>1:
        f=Path(sys.argv[1])
        assert sha(f.read_bytes())==(identity/'AppOnly.sha256').read_text().split()[0]
        inv={s[1].replace('./','InstrumentTuner110_Android/',1):s[0]for line in (identity/'dev13.sha256').read_text().splitlines() if (s:=line.split('  ',1))}
        with zipfile.ZipFile(f)as z:
            assert z.testzip()is None
            assert len(inv)==97 and len(set(z.namelist()))==len(z.namelist())
            assert set(inv)=={q.filename for q in z.infolist() if not q.is_dir()}
            assert all(sha(z.read(k))==v for k,v in inv.items())
            t=z.read('InstrumentTuner110_Android/app/build.gradle')
            assert b'versionCode 19' in t and b'versionName "0.1.1-dev13"'in t
        print('AppOnly verified against the 97-file inventory')

versions=['11','12','13']
def totals(rows,k):
    return [sum(int(r[f]) for r in rows) for f in k.split()]
def key(r):
    return r['id'],r['path'],r['mode']

def primary():
    scores=count('real/scores.csv',5940)
    streams=count('real/streams.csv',8316)
    assert [r for r in scores if r['v']!='13']==read('baseline/scores.csv')
    assert [r for r in streams if r['v']!='13']==read('baseline/streams.csv')
    assert [r for r in read('real/summary.csv') if r['v']!='13']==read('baseline/summary.csv')
    assert all(int(r['nonpitch_identical']) for r in streams)
    inventory={key(r):r for r in count('build/panel-inputs.csv.gz',2772)}
    assert len(inventory)==2772
    for v,expected in zip(versions,[(84,32,19,753),(78,32,19,753),(74,24,16,754)]):
        items=[r for r in scores if r['v']==v and r['family']!='Generated']
        assert len(items)==len(set(map(key,items)))==1440
        assert sorted(Counter(r['family'] for r in items).values())==[180]*8
        assert all(int(r['unresolved'])==(int(r['over1_run']) and not int(r['terminal3'])) for r in items)
        k='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold hold1 valid fixed_loss wrong_way'
        values=totals(items,k)
        assert values==vals(only('real/summary.csv',v=v,family='real'),k)
        assert tuple(values[2:5]+values[6:7])==expected
        assert values[:2]==[856,811] and values[5]==5 and values[7:10]==[247,499,25504]
        assert values[10]==values[2]
        generated=[r for r in scores if r['v']==v and r['family']=='Generated']
        assert len(generated)==540 and totals(generated,'arrived departed unresolved')==[531,1,0]
        batch=[r for r in streams if r['v']==v]
        assert len(set(map(key,batch)))==len(batch)==2772
        if v=='13':
            assert all(r['stream']==inventory[key(r)]['stream_sha256'] for r in batch)
            assert sum(int(r['edits'])>0 for r in batch)==35 and totals(batch,'edits')==[52]
            assert [r for r in items if int(r['departed'])]==read('real/remaining.csv')
            assert len({r['id'] for r in items if int(r['unresolved'])})==6
        print('dev'+v, 'departures, runs over one, unresolved and terminal',*expected)
    paired=count('real/paired.csv',1440)
    assert all(r['eligible_after12']==r['eligible_after13'] and r['arrived12']==r['arrived13']for r in paired)
    assert not any(r['departed12']<r['departed13'] or r['unresolved12']<r['unresolved13']for r in paired)
    assert count('real/priority.csv',19)==[r for r in paired if r['unresolved12']=='1']
    assert len({r['id']for r in paired if r['departed13']!=r['departed12']})==2
    assert totals(count('real/sources.csv',96),'departed11 departed12 departed13 unresolved13')==[84,78,74,16]
    after=count('real/after.csv',811)
    assert totals(after,'pairs11 pairs12 pairs13 after_out11 after_out12 after_out13')==[10756]*3+[920,908,899]
    for r in count('real/sensitivity.csv',20):
        n=int(r['consecutive'])
        q=[t for t in after if int(t['support'])>=n]
        events=[{key(t)for t in q if int(t[r['rule']+v])>=n}for v in versions]
        assert vals(r,'eligible dev11 dev12 dev13 avoided added')==[len(q),*map(len,events),len(events[1]-events[2]),len(events[2]-events[1])]
    assert len(count('real/offsets.csv',324))==324
    starts=count('real/nine-starts.csv',324)
    for r in count('real/nine-summary.csv',8):
        events=[{i for i,t in enumerate(starts)if t[r['metric']+v]=='1'}for v in versions]
        assert vals(r,'dev11 dev12 dev13 exited entered')==[*map(len,events),len(events[1]-events[2]),len(events[2]-events[1])]
    assert vals(only('real/nine-summary.csv',metric='unresolved'),'dev11 dev12 dev13')==[70,70,66]
    isolated=count('real/isolation.csv',210)
    for case,diff in zip(('full','phase','fade','masked','crossing','split'),(0,5,24,8,9,0)):
        z=[r for r in isolated if r['omitted']==case]
        assert len(z)==35 and totals(z,'changed')==[diff]
        if case=='full':assert all(r['sha']==inventory[key(r)]['stream_sha256']for r in z)
    print('Matched arrivals, nine origins, persistence and branch checks passed')

def continuous():
    horn=count('real/horn.csv',2835)
    for v,n in zip(versions,(69,72,69)):
        arm='dev'+v
        a=only('real/horn-summary.csv',version=arm,pad='all')
        assert sum(float(r[arm])<0 for r in horn)==int(a['opposite'])==n
        assert abs(sum(abs(float(r[arm])-1) for r in horn)/len(horn)-float(a['mae']))<1e-10
        z=only('transfer/series/summary.csv',build=arm,axis='all',point='all')
        assert vals(z,'n half opposite1 opposite5')==[1152,513,412 if v=='12'else 410,68]
        q=only('transfer/mirror/cross-summary.csv',build=arm,window='turn',axis='all',value='all')
        assert vals(q,'eligible wrong weak right')==[6950,887,1575 if v=='13' else 1580,4488 if v=='13'else 4483]
        s=only('safety/fixed/summary.csv',arm=arm,axis='all',value='all',window='late')
        assert vals(s,'n_trials pairs step01')==[270,3720,57 if v=='11'else 0]
        if v=='13':assert s['stream_vs_dev12']=='0'
        tail=only('safety/beats/steps.csv',arm=arm,shape='fixed',window='tail')
        assert vals(tail,'trials pairs step01 step1 step5')==[660,13196,4563 if v=='13' else 4551,1076,225]
        assert vals(only('transfer/mirror/summary.csv',build=arm,axis='all',point='all'),'trials departed unresolved hold')==[1440,178,70,203 if v=='12'else 212]
        assert sum(int(row['streams']) for row in read('transfer/receipts.csv') if row['build']==arm)==6768
    print('Motion, polarity and late stationary checks passed')

def controls():
    for name,n in [('weak',360),('bass',216),('swells',144)]:
        assert all(r['dev12']==r['dev13'] and int(r['changed'])==0 for r in count('controls/'+name+'.csv',n))
    assert all(r['stream11']==r['stream12']==r['stream13'] for r in count('timbre/trials.csv',576))
    assert totals(count('offgrid/incremental.csv',2688),'callbacks changed')==[152782,5]
    assert len(count('offgrid/edits.csv',5))==5
    assert read('offgrid/own-deltas.csv')==count('offgrid/fixed-deltas.csv',4)
    assert totals(count('controls/older.csv',12),'hops edits')==[86171,30]
    assert totals(count('real/reset.csv',150),'frames')==[9652]
    assert all(x['clean']==x['replay'] for x in read('real/reset.csv'))
    rows=count('build/sanitized-paths.csv',210)
    assert totals(rows,'frames')==[13512] and len({r['route'] for r in rows})==6
    assert all(r['dev12']==r['sanitized13']for r in rows if r['route']in ('pickup','locked','preset'))
    assert totals(read('build/catalog-counts.csv'),'verified_clips')==[3247]
    print('Bass, timbre, off-grid, legacy recordings, reset and sanitizer checks passed')

def field():
    old=read('controls/field.csv',root/'validation/v0.1.1-dev12')
    now=count('controls/field.csv',81)
    changes=count('controls/field-compare.csv',81)
    assert totals(now,'hops')==[405906]
    edits=Counter(q['trace']for q in read('controls/field-edits.csv'))
    for a,b,c in zip(old,now,changes,strict=True):
        assert a['trace']==b['trace']==c['trace'] and a['hops']==b['hops']==c['hops']
        assert a['dev12']==c['dev12'] and b['dev13']==c['dev13']
        assert edits[b['trace']]==int(c['edits'])
        assert bool(edits[b['trace']])==(a['dev12']!=b['dev13'])
    assert sum(int(r['met'])for r in count('controls/field-protections.csv',51))==51
    assert len(read('controls/field-score-edits.csv'))==34
    assert len(read('controls/field-summary.csv'))==2
    assert all(r['core']==json.loads((out/'build/primary.json').read_text())['core']for r in count('build/field-driver.csv',81))
    assert totals(changes,'hops edits')==[405906,165]
    p,q=read('controls/field-summary.csv')
    k='trial_n crossed timely reversal endpoint_n held first3 final3 grid'
    assert vals(p,k)==vals(q,k)==[675,623,485,19,351,190,212,184,4212]
    assert vals(p,'present opposite gap10')==[971914,40692,156925]
    assert vals(q,'present opposite gap10')==[971914,40705,156926]
    print('Private captures checked',len(changes),sum(edits.values()),'frequency edits')

def checks():
    data=json.loads((out/'build/results.json').read_text())
    core=(out/'build/native.sha256').read_text().split()[0]
    assert core==data['core_lib_sha256']==only('safety/beats/identity.csv',arm='dev13')['core']
    assert [data[k] for k in ['suites_passed','active_checks_passed','optional_fixture_checks_skipped','checks_failed']]==[20,250,19,0]
    assert totals(count('build/optional-inputs.csv',13),'skipped_checks')==[19]
    assert len(set(r['scene'] for r in count('build/timing.csv',7)))==7
    assert len(count('build/benchmark.csv',84))==84
    assert 'FAIL' not in (out/'build/sidecar.log').read_text()
    assert 'Checked 2736 published frames' in (out/'build/sanitize.log').read_text()
    assert 'All 613' in (out/'build/viewer.log').read_text()
    assert '@@' not in (out/'index.html').read_text()
    assert json.loads((out/'bank/coverage.json').read_text())['dev13_core']==core
    assert json.loads((out/'build/offgrid.json').read_text())['core']==core
    for v,a,b in zip(versions,(157800,157798,157808),(322505,322505,322506)):
        bank=root/('validation/v0.1.1-dev'+v+'/bank')
        main,=[r for r in read('summary.csv',bank)if r['panel']=='all' and r['axis']=='total']
        assert vals(main,'clips trials frames lock empty bad_run oct_run')==[3247,69390,3416735,60126,5880,4906,2116]
        ticks,=[r for r in read('all-starts.csv',bank)if r['axis']=='total']
        assert vals(ticks,'ticks missing dev'+v+'_within_1 dev'+v+'_within_5')==[493614,72651,a,b]
    print('Final host pass, optional test inventory and native receipts checked')

def section_check(section):
    env={k:v for k,v in os.environ.items()if k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE')}
    test='check.py'if section=='safety'else 'verify.py'
    command=[sys.executable,'-B',str(here/section/test),str(out/section)]
    result=subprocess.run(command,cwd=root,capture_output=True,text=True,env=env)
    if result.returncode:
        sys.stderr.write(result.stdout+result.stderr)
        result.check_returncode()
    print('Checked',section)

def run():
    check_codes()
    primary()
    continuous()
    controls()
    field()
    checks()
    for section in ('bank','transfer','safety'):
        section_check(section)
    print('All offline report checks passed')
if __name__=='__main__':run()
