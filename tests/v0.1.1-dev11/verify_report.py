"""Verify the comparison and optionally the exact source package. Requires only Python's standard library."""
import csv, gzip, json, os, subprocess, sys, hashlib, zipfile
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError('Enable Python assertions')
here=Path(__file__).resolve().parent
root=here.parents[1]
base=root/'validation/v0.1.1-dev10'
out=root/'validation/v0.1.1-dev11'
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
    assert only('transfer/series/builds.csv',build='dev11')['core']==core
    print('Final core',core)
    if len(sys.argv)>1:
        f=Path(sys.argv[1])
        assert sha(f.read_bytes())==(identity/'AppOnly.sha256').read_text().split()[0]
        inv={s[1].replace('./','InstrumentTuner110_Android/',1):s[0]for line in (identity/'dev11.sha256').read_text().splitlines() if (s:=line.split('  ',1))}
        with zipfile.ZipFile(f)as z:
            assert z.testzip()is None
            assert len(inv)==95 and len(set(z.namelist()))==len(z.namelist())
            assert set(inv)=={q.filename for q in z.infolist() if not q.is_dir()}
            assert all(sha(z.read(k))==v for k,v in inv.items())
            t=z.read('InstrumentTuner110_Android/app/build.gradle')
            assert b'versionCode 19' in t and b'versionName "0.1.1-dev11"'in t
        print('AppOnly verified against the 95-file inventory')
def primary():
    key=lambda r:(r['id'],r['path'],r['mode'])
    before,after=[read('real/streams.csv',p)for p in (base,out)]
    assert len(before)==len(after)==2772
    assert sum(x['dev10']!=y['dev11']for x,y in zip(before,after,strict=True))==2
    for x,y in zip(before,after,strict=True):
        assert key(x)==key(y) and x['dev9']==y['dev9']
        for r in (x,y):assert vals(r,'detection target phase')==[0,0,0]
    assert len(read('real/changed-since-dev10.csv'))==2
    old,new=[read('real/cases.csv',p)for p in (base,out)]
    sets=[]
    for v,rows,expected in zip(('dev9','dev10','dev11'),(old,old,new),([856,811,88,36,5,750,244,3633],[856,811,84,32,5,753,247,3629],[856,811,84,32,5,753,247,3627])):
        g={key(x):x for x in rows if x['version']==v and x['guide']=='fixed' and x['family']!='Generated'}
        assert len(g)==1440 and len({x[0]for x in g})==96
        assert set(Counter(x['family'] for x in g.values()).values())=={180}
        fields='arrived eligible_after departed over1_run over5_run terminal3 hold over5'
        assert [sum(int(r[f])for r in g.values())for f in fields.split()]==expected==vals(only('real/three-way.csv',version=v,family='all'),fields)
        sets.append(g)
    for k in sets[0]:
        a,b,c=[q[k]for q in sets]
        assert a['arrival_ms']==b['arrival_ms']==c['arrival_ms']
        assert b['departed']==c['departed']<=a['departed']
    assert (out/'real/remaining.csv').read_bytes()==(base/'real/remaining.csv').read_bytes()
    counts=Counter((r['ending'],r['severity'])for r in count('real/remaining.csv',84))
    assert counts['persistent','over5']==5 and sum(n for (t,_),n in counts.items()if t=='recovered')==48
    assert vals(only('real/remaining-summary.csv',group='all'),'sources movements inside outside mixed unavailable')==[25,45,10,13,43,18]
    s=count('real/offsets.csv',324)
    assert [sum(int(r['paired_'+f])for r in s)for f in ('arrived','eligible_after','departed')]==[207,196,92]
    delays=[round(float(r['dev11_paired_arrival_ms'])-float(r['dev10_paired_arrival_ms']),3)for r in count('real/offset-differences.csv',8)if r['dev10_paired_arrival_ms']!=r['dev11_paired_arrival_ms']]
    assert delays==[23.833,23.833]
    count('real/observer.csv.gz',5128)
    count('real/alternatives.csv',11)
    count('real/alternative-cases.csv',1320)
    print('Primary and offset checks passed. Departures 88 / 84 / 84. Two offset delays.')
def motion():
    ids=['plk_acc_064_009','orch_harp_031_mp_f9fa1a']
    prev=count('response/baseline/matched.csv',447)
    full=count('response/matched.csv',447)
    assert all(all(x[f]==y[f]for f in x)for x,y in zip(prev,full,strict=True))
    assert sum(x['dev11']!=x['dev10']for x in full)==110
    pairs=count('response/pairs.csv',432)
    for s in count('response/summary.csv',8):
        q=[r for r in pairs if all(s[f]==r[f]for f in ('id','size','window'))]
        assert len(q)==54
        for v in ('9','10','11'):
            assert sum(int(x['n'])for x in q)==int(s['n'])==int(s['valid'+v])
            assert abs(sum(float(x['sum'+v])for x in q)/int(s['n'])-float(s['mae'+v]))<1e-9
        if s['id']==ids[0]:
            assert float(s['mae11'])<float(s['mae9'])<float(s['mae10'])
            assert int(s['worse9_11'])==0
    rs='response/returns.csv'
    for v,m in zip(('9','10','11'),([0,0],[36,6],[0,0])):
        assert vals(only(rs,anchor=10,group='accordion_down',arm=v),'opposite gt5_in5')==m
    release=count('response/release.csv',447)
    assert len(release)==len(full)
    for v,steps in zip(('9','10','11'),([0,17,0],[6,17,8],[0,17,0])):
        for tag,n in zip(('down','up','tail'),steps):
            q=only('response/release-summary.csv',group='accordion_'+tag,arm=v)
            assert int(q['full5'])==n==sum(int(r['full5_'+v])for r in release if r['group']==q['group'])
    ext=count('response/extended.csv',72)
    assert [sum(int(r[k])for r in ext)for k in ('tail_five10','tail_five11','exit_five11','new_gt5','gone_gt5')]==[270,244,35,0,26]
    edges=count('response/extended-edges.csv',72)
    assert sum(abs(float(r['step']))>5 for r in edges)==35
    assert all(float(r['step'])<0 and abs(float(r['dev10_step']))>5 for r in edges if abs(float(r['step']))>5)
    for v,m in zip(('dev9','dev10','dev11'),([94,52,41],[145,103,53],[25,52,32])):
        r=only('transfer/boundary/summary.csv',build=v,id=ids[0],axis='all',point='all')
        assert vals(r,'opposite jumps5 near5')==m
        assert vals(only('transfer/series/coverage.csv',build=v),'streams frames changed_streams')==[1728,113940,0]
    focus=only('transfer/boundary/controls-summary.csv',id=ids[0],phase='tail',axis='all',point='all')
    assert vals(focus,'valid dev9_jumps5 dev10_jumps5 dev11_jumps5')==[648,4,73,4]
    for v,expected in zip(('dev9','dev10','dev11'),((161,4.108),(191,4.309),(58,2.964))):
        q=only('transfer/boundary/contrast.csv',build=v,id=ids[0],axis='all',point='all')
        assert vals(q,'n early late late_over5')==[216,864,918,expected[0]]
        assert round(float(q['late_mae']),3)==expected[1]
    print('Matched turns, active returns, releases and artificial continuation checks passed')
def controls():
    for f,n in [('weak',360),('bass',216),('swells',144),('field',81),('offgrid',2688)]:
        file='controls/'+f+'.csv'if f!='offgrid'else 'offgrid/paired.csv'
        a=count(file,n)
        for x,y in zip(a,read(file,base),strict=True):
            k='pcm'if f!='field'else 'trace'
            assert x[k]==y[k]and x['dev9']==x['dev11']==y['dev10']==y['dev9']
        if f=='field':assert sum(int(x['hops'])for x in a)==405906
    assert all(x['met']=='1'for x in count('controls/field-protections.csv',51))
    assert all(x['rows_changed']=='0'for x in count('controls/control-audit.csv',5))
    assert all(int(r['changed'])==0 for f in ('mixtures','sweep-pairs') for r in read('controls/'+f+'.csv'))
    recordings=count('controls/older.csv',12)
    assert len({r['video']for r in recordings})==12
    assert sum(int(r['hops'])for r in recordings)==86171
    assert abs(sum(float(r['seconds'])for r in recordings)-2053.888)<1e-5
    assert all(r['dev9']==r['dev10']==r['dev11'] and all(int(n)==0 for k,n in r.items() if k.startswith('vs')) for r in recordings)
    near=count('controls/neighbors.csv',270)
    assert sum(r['dev10']!=r['dev11']for r in near)==12
    for v,expect in zip(('9','10','11'),([7630,1420,48,0],[7630,1419,57,1],[7630,1497,46,0])):
        fields='pairs step01 step1 step5'
        assert vals(only('controls/neighbor-summary.csv',axis='all',window='dip',arm=v),fields)==expect==[sum(int(q['dip_'+k+'_'+v])for q in near)for k in fields.split()]
    assert vals(only('controls/neighbor-summary.csv',axis='all',window='late',arm='11'),'step01 step1')==[57,0]
    print('Recorded field panel, off-grid inputs, stationary neighbors and synthetic controls passed')
def checks():
    data=json.loads((out/'build/results.json').read_text())
    assert data['core_lib_sha256']==(out/'build/native.sha256').read_text().split()[0]
    assert [data[k]for k in ['suites_passed','active_checks_passed','optional_fixture_checks_skipped','checks_failed']]==[20,250,19,0]
    assert len(read('build/optional-inputs.csv'))==13
    assert sum(int(q['skipped_checks']) for q in read('build/optional-inputs.csv'))==19
    assert len(read('real/reset.csv'))==22 and len(read('build/sanitized-paths.csv'))==30
    assert len(read('build/timing.csv'))==7
    print('Build and host checks passed')
def run():
    check_codes()
    primary()
    motion()
    controls()
    checks()
    for f in ('bank','transfer','safety'):
        subprocess.run([sys.executable,'-B',str(here/f/'verify.py'),str(out/f)],check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    print('Final delivery cross-check passed')
if __name__=='__main__':run()
