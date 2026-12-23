"""Verify the comparison and optionally the exact source package. Requires only Python's standard library."""
import csv, gzip, json, os, subprocess, sys, hashlib, zipfile
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError('Enable Python assertions')
here=Path(__file__).resolve().parent
root=here.parents[1]
base=root/'validation/v0.1.1-dev10'
out=root/'validation/v0.1.1-dev12'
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
    assert only('transfer/series/builds.csv',build='dev12')['core']==core
    print('Final core',core)
    if len(sys.argv)>1:
        f=Path(sys.argv[1])
        assert sha(f.read_bytes())==(identity/'AppOnly.sha256').read_text().split()[0]
        inv={s[1].replace('./','InstrumentTuner110_Android/',1):s[0]for line in (identity/'dev12.sha256').read_text().splitlines() if (s:=line.split('  ',1))}
        with zipfile.ZipFile(f)as z:
            assert z.testzip()is None
            assert len(inv)==97 and len(set(z.namelist()))==len(z.namelist())
            assert set(inv)=={q.filename for q in z.infolist() if not q.is_dir()}
            assert all(sha(z.read(k))==v for k,v in inv.items())
            t=z.read('InstrumentTuner110_Android/app/build.gradle')
            assert b'versionCode 19' in t and b'versionName "0.1.1-dev12"'in t
        print('AppOnly verified against the 97-file inventory')
prev=root/'validation/v0.1.1-dev11'
def primary():
    for r in count('baseline/receipt.csv',10):
        f=root/'validation'/('v0.1.1-'+r['version'])/r['path']
        assert sha(f.read_bytes())==r['sha256']
    key=lambda r:(r['id'],r['path'],r['mode'])
    streams=[read('real/streams.csv',p)for p in (base,prev,out)]
    assert all(len(a)==2772 for a in streams)
    for x,y,z in zip(*streams,strict=True):
        assert key(x)==key(y)==key(z) and x['dev9']==y['dev9']==z['dev9']
        for r in (x,y,z):assert vals(r,'detection target phase')==[0,0,0]
    for i,m,h in [(10,19,40),(11,17,38)]:
        assert sum(r['dev'+str(i)]!=s['dev12'] for r,s in zip(streams[i-10],streams[2],strict=True))==m
        count(f'real/changed-since-dev{i}.csv',h)
    trials=[]
    for i,home,d,e in zip((10,11,12),(base,prev,out),(84,84,78),(3629,3627,3627)):
        v='dev'+str(i)
        cases=read('real/cases.csv',home)
        g={key(x):x for x in cases if x['version']==v and x['guide']=='fixed' and x['family']!='Generated'}
        assert len(g)==1440 and len({k[0]for k in g})==96
        assert Counter(Counter(x['family'] for x in g.values()).values())=={180:8}
        fields='arrived eligible_after departed over1_run over5_run terminal3 hold over5 valid'
        expected=[856,811,d,32,5,753,247,e,25504]
        assert [sum(int(r[f])for r in g.values())for f in fields.split()]==expected==vals(only('real/three-way.csv',version=v,family='all'),fields)
        assert sum(x['over1_run']=='1'and x['terminal3']=='0' for x in g.values())==19
        for guide in ['fixed','own','spectrum']:
            rows=[x for x in cases if x['version']==v and x['guide']==guide and x['family']!='Generated']
            assert len(rows)==1440
            sums=[sum(int(r[f])for r in rows)for f in fields.split()]
            assert sums==vals(only('real/guides.csv',version=v,guide=guide,family='Recorded'),fields)
        trials.append(g)
    fixed=count('real/fixed-time.csv',811)
    assert sum(int(r['dev12_strict']) for r in fixed)==78
    avoided=[]
    for k in trials[0]:
        x,y,z=[q[k]for q in trials]
        assert x['arrival_ms']==y['arrival_ms']==z['arrival_ms']
        assert x['departed']==y['departed']>=z['departed']
        assert x['eligible_after']==y['eligible_after']==z['eligible_after']
        if y['departed']!=z['departed']:avoided.append(k)
    assert len(avoided)==6 and {k[0]for k in avoided}=={'orch_fhornmute_051_v1_399809'}
    assert Counter(k[1]for k in avoided)=={'slow':3,'pause':3}
    counts=Counter((r['ending'],r['severity']) for r in count('real/remaining.csv',78))
    assert counts['persistent','over5']==5 and sum(n for (t,_),n in counts.items()if t=='recovered')==42
    assert vals(only('real/remaining-summary.csv',group='all'),'sources movements inside outside mixed unavailable')==[25,43,10,13,37,18]
    s=count('real/offsets.csv',324)
    assert [sum(int(r['paired_'+f])for r in s)for f in ('arrived','eligible_after','departed')]==[207,196,92]
    count('real/observer.csv.gz',5128)
    align=count('real/alignment.csv',1620)
    assert {len({r['id']for r in align}),len({r['pad']for r in align})}=={6,9}
    for arm,expected in [('10',[1038,1015,110,131]),('11',[1038,1015,110,131]),('12',[1035,1012,103,121])]:
        labels='arrived eligible_after departed hold'
        assert [sum(int(r['paired_'+f+'_'+arm])for r in align)for f in labels.split()]==expected==vals(only('real/alignment-summary.csv',arm=arm,scope='all',sign='both',guide='paired'),labels)
    shared=[r for r in align if r['paired_eligible_after_11']==r['paired_eligible_after_12']=='1']
    assert [len(shared),*[sum(int(r['paired_departed_'+v])for r in shared)for v in ('11','12')]]==[1012,107,103]
    assert sum(x['paired_departed_12']>x['paired_departed_11'] for x in shared)==2
    mirror=count('real/horn-mirror.csv',2835)
    for version,total in [('dev11',69),('dev12',72)]:
        assert sum(float(r[version])<0 for r in mirror)==total
    print('Fixed controls and common clocks verified. Primary 84 / 84 / 78. Aligned subset 107 / 103 on shared trials.')
def motion():
    ids=['plk_acc_064_009','orch_harp_031_mp_f9fa1a']
    prev=count('baseline/turns/matched.csv',447)
    full=count('response/matched.csv',447)
    assert all(all(x[f]==y[f]for f in x)for x,y in zip(prev,full,strict=True))
    assert all(x['dev11']==x['dev12']for x in full)
    assert sum(x['dev11']!=x['dev10']for x in full)==110
    pairs=count('response/pairs.csv',432)
    for s in count('response/summary.csv',8):
        q=[r for r in pairs if all(s[f]==r[f]for f in ('id','size','window'))]
        assert len(q)==54
        for v in ('9','10','11','12'):
            assert sum(int(x['n'])for x in q)==int(s['n'])==int(s['valid'+v])
            assert abs(sum(float(x['sum'+v])for x in q)/int(s['n'])-float(s['mae'+v]))<1e-9
        if s['id']==ids[0]:
            assert float(s['mae11'])<float(s['mae9'])<float(s['mae10'])
            assert int(s['worse9_11'])==0
    rs='response/returns.csv'
    for v,m in zip(('9','10','11','12'),([0,0],[36,6],[0,0],[0,0])):
        assert vals(only(rs,anchor=10,group='accordion_down',arm=v),'opposite gt5_in5')==m
    release=count('response/release.csv',447)
    assert len(release)==len(full)
    for v,steps in zip(('9','10','11','12'),([0,17,0],[6,17,8],[0,17,0],[0,17,0])):
        for tag,n in zip(('down','up','tail'),steps):
            q=only('response/release-summary.csv',group='accordion_'+tag,arm=v)
            assert int(q['full5'])==n==sum(int(r['full5_'+v])for r in release if r['group']==q['group'])
    ext=count('response/extended.csv',72)
    assert all(r['stream11']==r['stream12']for r in ext)
    assert [sum(int(r[k])for r in ext)for k in ('tail_five10','tail_five11','tail_five12','exit_five12')]==[270,244,244,35]
    edges=count('response/extended-edges.csv',144)
    assert sum(r['version']=='12' and abs(float(r['step']))>5 for r in edges)==35
    for v,m in zip(('dev10','dev11','dev12'),([145,103,53],[25,52,32],[25,52,32])):
        r=only('transfer/boundary/summary.csv',build=v,id=ids[0],axis='all',point='all')
        assert vals(r,'opposite jumps5 near5')==m
        assert vals(only('transfer/series/coverage.csv',build=v,id='all'),'streams frames changed_detection_streams changed_ring_streams changed_callbacks')==[1728,113940,0,0,3 if v=='dev12' else 0]
    focus=only('transfer/boundary/controls-summary.csv',id=ids[0],phase='tail',axis='all',point='all')
    assert vals(focus,'valid dev10_jumps5 dev11_jumps5 dev12_jumps5')==[648,73,4,4]
    for v,expected in zip(('dev10','dev11','dev12'),((191,4.309),(58,2.964),(58,2.964))):
        q=only('transfer/boundary/contrast.csv',build=v,id=ids[0],axis='all',point='all')
        assert vals(q,'n early late late_over5')==[216,864,918,expected[0]]
        assert round(float(q['late_mae']),3)==expected[1]
    for version,n in [('dev10',410),('dev11',410),('dev12',412)]:
        r=only('transfer/series/summary.csv',build=version,axis='all',point='all')
        assert vals(r,'n half arrived eligible departed terminal opposite1 opposite5')==[1152,513,496,380,33,228,n,68]
    print('Matched turns, returns, releases and artificial continuations verified')
def stationary():
    near=count('controls/neighbors.csv',270)
    assert sum(r['dev10']!=r['dev11']for r in near)==12
    for v,expected,late in zip(('10','11','12'),([7630,1419,57,1],[7630,1497,46,0],[7630,1412,46,0]),[0,57,0]):
        for window in ['all','dip','late']:
            fields='pairs step01 step1 step5'
            rec=only('controls/neighbor-summary.csv',axis='all',window=window,arm=v)
            assert vals(rec,fields)==[sum(int(q[window+'_'+k+'_'+v])for q in near)for k in fields.split()]
            assert abs(sum(float(r[window+'_tv_'+v])for r in near)-float(rec['tv']))<1e-7
            if window=='dip':assert vals(rec,fields)==expected
            if window=='late':assert vals(rec,fields)==[3720,late,0,0]
    panel=count('timbre/trials.csv',576)
    assert all(r['stream10']==r['stream11']==r['stream12']for r in panel)
    for s in count('timbre/summary.csv',12):
        rows=[r for r in panel if r['moving']==s['moving']and r['colour']==s['colour']]
        assert len(rows)==int(s['n'])==144
        for k in ('expected','valid','over5','step01','step1','step5'):
            assert sum(int(r[k+s['arm']])for r in rows)==int(s[k])
    print('Stationary neighbors and paired harmonic-level controls verified')

def controls():
    for f,n in [('weak',360),('bass',216),('swells',144),('field',81),('offgrid',2688)]:
        name='controls/'+f+'.csv'if f!='offgrid'else 'offgrid/paired.csv'
        a=count(name,n)
        for x,y,z in zip(a,read(name,base),read(name,prev),strict=True):
            k='pcm'if f!='field'else 'trace'
            assert x[k]==y[k]==z[k]and x['dev9']==z['dev11']==y['dev10']==y['dev9']
            if f in ('weak','bass','swells'):assert x['dev9']==x['dev12']
        if f=='field':assert sum(int(x['hops'])for x in a)==405906
    assert all(x['met']=='1'for x in count('controls/field-protections.csv',51))
    assert all(x['rows_changed']=='0'for x in count('controls/control-audit.csv',5))
    assert sum(int(r['changed']) for r in read('controls/mixtures.csv'))==1
    assert sum(int(r['changed']) for r in read('controls/sweep-pairs.csv'))==0
    recordings=count('controls/older.csv',12)
    assert len({r['video']for r in recordings})==12
    assert sum(int(r['hops'])for r in recordings)==86171
    assert abs(sum(float(r['seconds'])for r in recordings)-2053.888)<1e-5
    assert all(r['dev9']==r['dev10']==r['dev11']and all(int(q)==0 for k,q in r.items()if k.startswith('vs')and not k.endswith('hz')) for r in recordings)
    assert sum(int(r['vs11_hz'])for r in recordings)==8
    count('controls/older-edits.csv',24)
    field=count('controls/field-compare.csv',81)
    assert sum(int(x['changed'])for x in field)==len(count('controls/field-edits.csv',7))==7
    assert sum(x['dev11']!=x['dev12']for x in field)==5
    extended=count('offgrid/incremental.csv',2688)
    assert all(x['dev9']==x['dev11'] for x in extended)
    assert sum(int(x['changed'])for x in extended)==len(read('offgrid/edits.csv'))
    assert sum(int(x['callbacks'])for x in extended)==152782
    assert not any(int(x['changed']) for x in extended)
    assert not read('offgrid/own-deltas.csv') and not read('offgrid/fixed-deltas.csv')
    print('Private records, alternate tuning references and guard inputs verified')
def isolation():
    count('build/isolation.csv',2)
    for path,size,edits,reproduction in [('controls/isolation.csv',270,12,'split_only'),
            ('controls/isolation-turns.csv',136,136,'split_only'),
            ('real/isolation.csv',2772,17,'consensus_only'),
            ('real/isolation-horn.csv',270,57,'consensus_only')]:
        rows=count(path,size)
        assert sum(r['dev11']!=r['dev12'] for r in rows)==edits
        for arm in ('split_only','consensus_only'):
            assert all(r[arm]==r['dev12' if arm==reproduction else 'dev11']for r in rows)
    assert vals(only('real/guide-sensitivity.csv',reference='fixed',scope='all'),'n lower higher')==[38,34,4]
    assert vals(only('real/guide-sensitivity.csv',reference='spectrum',scope='all'),'n lower higher')==[38,2,36]
    print('Isolated components and independent references verified')

def checks():
    data=json.loads((out/'build/results.json').read_text())
    assert data['core_lib_sha256']==(out/'build/native.sha256').read_text().split()[0]
    assert [data[k]for k in ['suites_passed','active_checks_passed','optional_fixture_checks_skipped','checks_failed']]==[20,250,19,0]
    assert len(read('build/optional-inputs.csv'))==13
    assert sum(int(q['skipped_checks']) for q in read('build/optional-inputs.csv'))==19
    assert len(read('real/reset.csv'))==102 and len(read('build/sanitized-paths.csv'))==132
    assert len(read('build/timing.csv'))==7
    print('Build and host checks passed')

def run():
    check_codes()
    primary()
    motion()
    stationary()
    controls()
    isolation()
    checks()
    assert sum(int(r['frames'])for r in read('real/reset.csv'))==6532
    assert all(r['clean']==r['replay'] for r in read('real/reset.csv'))
    assert sum(int(r['frames'])for r in read('build/sanitized-paths.csv'))==8454
    for section in ('bank','transfer','safety'):
        env={k:v for k,v in os.environ.items()if k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE')}
        cmd=[sys.executable,'-B',str(here/section/'verify.py'),str(out/section)]
        result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,env=env)
        if result.returncode:
            sys.stderr.write(result.stdout+result.stderr)
            result.check_returncode()
        print('Checked',section)
    print('All offline report checks passed')
if __name__=='__main__':run()
