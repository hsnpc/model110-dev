"""Verify the comparison and optionally the exact source package. Requires only Python's standard library."""
import csv, gzip, json, os, subprocess, sys, hashlib, zipfile
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError('Enable Python assertions')
here=Path(__file__).resolve().parent
root=here.parents[1]
base=root/'validation/v0.1.1-dev13'
out=root/'validation/v0.1.1-dev14'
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
    core=json.loads((identity/'native.json').read_text())['core_sha256']
    assert core==json.loads((identity/'primary.json').read_text())['core']==(identity/'native.sha256').read_text().split()[0]
    assert (identity/'native.sha256').read_bytes()==(identity/'rebuilt.sha256').read_bytes()
    assert only('transfer/series/builds.csv',build='dev14')['core']==core
    print('Final core',core)
    if len(sys.argv)>1:
        f=Path(sys.argv[1])
        assert sha(f.read_bytes())==(identity/'AppOnly.sha256').read_text().split()[0]
        inv={s[1].replace('./','InstrumentTuner110_Android/',1):s[0]for line in (identity/'dev14.sha256').read_text().splitlines() if (s:=line.split('  ',1))}
        with zipfile.ZipFile(f)as z:
            assert z.testzip()is None
            assert len(inv)==97 and len(set(z.namelist()))==len(z.namelist())
            assert set(inv)=={q.filename for q in z.infolist() if not q.is_dir()}
            assert all(sha(z.read(k))==v for k,v in inv.items())
            t=z.read('InstrumentTuner110_Android/app/build.gradle')
            assert b'versionCode 19' in t and b'versionName "0.1.1-dev14"'in t
        print('AppOnly verified against the 97-file inventory')


versions=['12','13','14']
def totals(rows,k):
    return [sum(int(r[f]) for r in rows) for f in k.split()]
def key(r):
    return r['arm'],r['id'],r['path'],r['mode']

def primary():
    scores=count('real/scores.csv',10260)
    streams=count('real/streams.csv',14364)
    for name,items in [('scores',scores),('streams',streams),('summary',read('real/summary.csv'))]:
        assert [r for r in items if r['v']!='14']==read('baseline/'+name+'.csv'),name
    assert all(int(r['nonpitch_identical']) for r in streams if r['v']=='14')
    assert len({(key(r),r['v'])for r in streams})==len(streams)
    table={key(r):r for r in count('real/paired.csv',2880)}
    assert len(table)==2880
    for v in versions:
        all_real=[r for r in scores if r['v']==v and r['family']!='Generated']
        assert len(all_real)==2880 and {key(r)for r in all_real}==set(table)
        for arm in ['primary','mirror']:
            items=[r for r in all_real if r['arm']==arm]
            assert len({r['id'] for r in items})==96
            assert sorted(Counter(r['family']for r in items).values())==[180]*8
            assert all(int(r['unresolved'])==(int(r['over1_run']) and not int(r['terminal3']))for r in items)
            k='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold hold1 valid fixed_loss wrong_way'
            assert totals(items,k)==vals(only('real/summary.csv',arm=arm,v=v,family='real'),k)
            for r in items:
                pair=table[key(r)]
                assert all(r[k]==pair[k+v] for k in ('arrived','eligible_after','departed','over1_run','unresolved','terminal3','valid','hold','over5_run','fixed_loss'))
                inv='mirror' if arm=='primary' else 'primary'
                assert float(r['amount'])==-float(table[(inv,)+key(r)[1:]]['amount'])
        assert totals([r for r in scores if r['family']=='Generated'and r['v']==v],'arrived departed unresolved')==[531,1,0]
        for label in ('all','up','down'):
            subset=[q for q in all_real if label=='all'or (float(q['amount'])>0)==(label=='up')]
            z=only('real/outcomes.csv',axis='all'if label=='all'else 'sign',label=label,build='dev'+v)
            k='arrived eligible_after departed fixed_loss over1_run over5_run unresolved terminal3 hold valid last_over1'
            assert totals(subset,k)==vals(z,k)
            assert len({r['id']for r in subset if r['departed']=='1'})==int(z['departed_sources'])
        print('dev'+v,'arrivals, eligible, losses, unresolved, terminal',totals(all_real,'arrived eligible_after departed unresolved terminal3'))
    references=count('real/control-check.csv',8640)
    for guide,total in [('historical',50995),('untreated13',51057),('spectral',41368)]:
        items=[r for r in references if r['reference']==guide]
        assert len(items)==2880 and totals(items,'common')==[total]
        for v in versions:
            x=only('real/control-summary.csv',scope='all',reference=guide,version=v)
            assert int(x['common'])==total
            assert abs(sum(float(r['absolute'+v]) for r in items)/total-float(x['common_mae']))<1e-9
            for k in ('arrived','eligible_after','departed','over1_run','unresolved','terminal3'):
                assert sum(int(r[k+v])for r in items)==int(x[k])
    checks=count('real/after.csv',1629)
    assert all(r['pairs13']==r['pairs14'] for r in checks)
    assert all(int(q['departed14'])<=int(q['departed13'])and int(q['unresolved14'])<=int(q['unresolved13']) and
               int(q['arrived14'])>=int(q['arrived13'])and int(q['eligible_after14'])>=int(q['eligible_after13'])for q in table.values())
    assert len([r for r in table.values()if r['departed13']!=r['departed14']])==6
    assert len([r for r in table.values()if r['unresolved13']!=r['unresolved14']])==5
    assert len([r for r in table.values()if r['arrival_ms13']and float(r['arrival_ms14'])<float(r['arrival_ms13'])])==4
    assert not any(q['arrival_ms13']and float(q['arrival_ms14'])>float(q['arrival_ms13'])for q in table.values())
    z=count('real/isolation.csv',480)
    assert sorted(Counter(r['variant'] for r in z).values())==[48]*10
    assert not any(int(r['edits'])for r in z if r['variant']=='full')
    assert len(count('real/horn.csv',2835))==2835
    assert len(count('baseline/isolated.csv',321))==321
    for name,n in [('current',666),('legacy',324),('reflected',1602)]:
        rows=count('real/'+name+'-starts.csv',n)
        assert sum(int(r['orig']) for r in rows)*9==len(rows)
        assert len({(r['id'],r['path'],r['mode'],r['pad'])for r in rows})==n
        metrics=read('real/reflected-summary.csv') if name=='reflected' else [z for z in read('real/nine-summary.csv')if z['panel']==name]
        assert len(metrics)>=8
        for row in metrics:
            sets=[{j for j,r in enumerate(rows)if int(r[row['metric']+v])}for v in versions]
            a,b,c=sets
            assert vals(row,'dev12 dev13 dev14 exited entered')==[len(a),len(b),len(c),len(b-c),len(c-b)]
    print('Checked 2,880 movements, 540 synthetic movements and 2,592 alignment trials per version')
def controls():
    for name,n in [('weak',360),('bass',216),('swells',144)]:
        assert all((r['dev13']==r['dev14'])==(int(r['changed'])==0)for r in count('controls/'+name+'.csv',n))
    assert all(r['stream12']==r['stream13']==r['stream14'] for r in count('timbre/trials.csv',576))
    off=count('offgrid/incremental.csv',2688)
    assert totals(off,'callbacks changed')==[152782,len(read('offgrid/edits.csv'))]
    for x,y in zip(off,read('offgrid/paired.csv',base),strict=True):
        assert all(x[k]==y[k] for k in y)
    assert len(count('offgrid/alignment-streams.csv',378))==378
    start_set=count('offgrid/alignment-trials.csv',810)
    assert len({(r['id'],r['align'],r['path'],r['route'],r['version'])for r in start_set})==810
    match={(r['id'],r['align'],r['path'],r['route']):r for r in start_set if r['version']=='14'}
    differences=[]
    for r in start_set:
        if r['version']!='13':continue
        z=match[r['id'],r['align'],r['path'],r['route']]
        for k in r:
            if k!='version'and r[k]!=z[k]:
                differences.append(dict(id=r['id'],align=r['align'],orig=r['original'],path=r['path'],route=r['route'],field=k,dev13=r[k],dev14=z[k]))
    assert differences==count('offgrid/alignment-deltas.csv',4)
    assert totals(count('controls/older.csv',12),'hops edits')==[86171,len(read('controls/older-edits.csv'))]
    for fn in ('real/reset.csv','real/mirror-reset.csv'):
        assert all(x['clean']==x['replay'] for x in read(fn))and len(read(fn))>0
    rows=count('build/sanitized-paths.csv',120)
    assert totals(rows,'frames')==[7716] and len({r['route'] for r in rows})==6
    assert all(r['dev13']==r['sanitized14']for r in rows if r['route']in ('pickup','locked','preset'))
    assert totals(read('build/catalog-counts.csv'),'verified_clips')==[3247]
    print('Bass, timbre, off-grid, legacy recordings, reset and sanitizer checks passed')
def field():
    old=read('controls/field.csv',base)
    now=count('controls/field.csv',81)
    changes=count('controls/field-compare.csv',81)
    assert totals(now,'hops')==[405906]
    edits=Counter(q['trace']for q in read('controls/field-edits.csv'))
    for a,b,c in zip(old,now,changes,strict=True):
        assert a['trace']==b['trace']==c['trace']and a['hops']==b['hops']==c['hops']
        assert a['dev13']==c['dev13']and b['dev14']==c['dev14']and edits[c['trace']]==int(c['edits'])
    p,q=read('controls/field-summary.csv')
    k='trial_n crossed timely reversal endpoint_n held first3 final3 grid'
    assert vals(p,k)==vals(q,k)==[675,623,485,19,351,190,212,184,4212]
    assert vals(p,'present opposite gap10')==[971914,40705,156926]
    assert vals(q,'present opposite gap10')==[971914,40705,156927]
    assert sum(edits.values())==112
    print('Private captures checked',len(changes),sum(edits.values()),'frequency edits')
def checks():
    data=json.loads((out/'build/results.json').read_text())
    core=(out/'build/native.sha256').read_text().split()[0]
    assert core==data['core_lib_sha256']==only('safety/beats/identity.csv',arm='dev14')['core']
    assert {r['core']for r in count('build/field-driver.csv',81)}=={core}
    assert [data[k]for k in ['suites_passed','active_checks_passed','optional_fixture_checks_skipped','checks_failed']]==[20,250,19,0]
    assert totals(count('build/optional-inputs.csv',13),'skipped_checks')==[19]
    assert len(set(r['scene']for r in count('build/timing.csv',7)))==7
    assert len(count('build/benchmark.csv',84))==84
    assert 'Checked 2736' in (out/'build/sanitize.log').read_text()
    assert 'All ' in (out/'build/viewer.log').read_text() and '@@' not in (out/'index.html').read_text()
    assert json.loads((out/'bank/coverage.json').read_text())['dev14_core']==core
    assert json.loads((out/'build/offgrid.json').read_text())['core']==core
    print('Build receipts checked')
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
    controls()
    field()
    checks()
    for section in ('bank','transfer','safety'):
        section_check(section)
    subprocess.run([sys.executable,'-B',str(here/'transfer/selection.py'),str(out/'transfer')],cwd=root,check=True)
    print('All offline report checks passed')
if __name__=='__main__':run()
