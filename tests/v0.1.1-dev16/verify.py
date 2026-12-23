"""Fast integrity and paired count checks. No audio or engine build needed."""
from pathlib import Path
import csv,hashlib,gzip,sys,zipfile
D=Path(__file__).resolve().parents[2]
V=D/'validation/v0.1.1-dev16'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def table(name):
    f=V/name
    with (gzip.open(f,'rt',newline='') if f.suffix=='.gz' else f.open(newline=''))as z:
        yield from csv.DictReader(z)
def check():
    if (V/'checksums.sha256').exists():
        for line in (V/'checksums.sha256').read_text().splitlines():
            sha,name=line.split('  ',1)
            assert digest(D/name)==sha,name
    ids=set();keys=set();count=0
    for panel,total in [('history-legacy',2880),('history-spec',2880),('phase-15',25920),('phase-13',25920),('cross-15',17280)]:
        data={r['v']:r for r in table(panel+'-summary.csv')if r['group']=='all'}
        fields='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold valid edits fixed'.split()
        sums={v:{f:0 for f in fields}for v in data}
        seen=set();n=0;families=set()
        for r in table(panel+'.csv.gz'):
            key=tuple(r[c] for c in ['id','path','amount','mode','pad'])
            assert key not in seen
            ids.add(r['id']);families.add(r['family']);seen.add(key);n+=1
            if panel in ('phase-15','cross-15'):keys.add(key)
            assert len(r['pcm'])==len(r['aux'])==64
            assert (r['stream15']==r['stream16'])==(int(r['edits16'])==0)
            for v in data:
                q={m:int(r[m+v])for m in fields}
                assert q['arrived']>=q['eligible_after']>=q['departed']>=q['over1_run']>=q['over5_run']
                assert q['unresolved']==int(q['over1_run'] and not q['terminal3'])
                for m in fields:sums[v][m]+=q[m]
        assert len(ids)==96 and len(families)==8 and n==total
        for v in ['14','15','16']:
            for m,k in sums[v].items():assert int(data[v][m])==k,(panel,v,m)
        if panel=='history-legacy':
            assert [sums[v]['departed'] for v in ['14','15','16']]==[246,241,232]
            assert [sums[v]['unresolved'] for v in ['14','15','16']]==[81,72,67]
        if panel=="phase-15":
            assert [sums[v]['departed'] for v in ["14","15","16"]]==[2287,2294,2235]
            assert [sums[v]['unresolved'] for v in ["14","15","16"]]==[994,991,936]
        if panel=='cross-15':
            assert [sums[v]['departed'] for v in ['14','15','16']]==[1648,1636,1610]
            assert [sums[v]['unresolved'] for v in ['14','15','16']]==[684,668,637]
        if panel=='phase-13':
            sub={r['v']:r for r in table(panel+'-summary.csv')if r['group']=='retained'}
            assert [int(sub[v]['departed']) for v in ['14','15','16']]==[757,763,718]
            sub={r['v']:r for r in table(panel+'-summary.csv')if r['group']=='retained other eight'}
            assert [int(sub[v]['departed']) for v in ['14','15','16']]==[513,524,488]
            assert [int(sub[v]['unresolved']) for v in ['14','15','16']]==[230,239,203]
        print(panel,total,'OK')
    assert len(keys)==40320
    assert len(list(table('spread.csv.gz')))==2880
    assert len(list(table('differential.csv.gz')))==38880
    assert len(list(table('build/sanitized-paths.csv')))==108
    assert len(list(table('offsets.csv.gz')))==1728
    for name,n in (('extra.csv.gz',3024),('adverse.csv',166),('untreated.csv.gz',5184),
                   ('controls/harmonica.csv',216),('controls/bass.csv',216),('controls/swells.csv',144),
                   ('build/recheck-starts.csv.gz',1980),('build/recheck-sizes.csv.gz',1440),
                   ('build/recheck-controls.csv.gz',864)):
        assert sum(1 for _ in table(name))==n,name
    assert sum(r['stream15']!=r['stream16'] for r in table('untreated.csv.gz'))==39
    assert all(r['native15']==r['native16'] for r in table('controls/harmonica.csv'))
    for name in ('bass','swells'):
        assert all(int(r['changed'])==0 for r in table('controls/'+name+'.csv'))
    gates=list(table('regression/gates.csv'))
    assert len(gates)==35 and all(int(r['met']) for r in gates)
    for file,n in [('primary',81),('older',12)]:
        d=list(table('regression/field/'+file+'.csv'))
        assert len(d)==n and all(r['dev15']==r['dev16'] for r in d)
    assert all(int(r['changed_sequences'])==0 for r in table('regression/auxiliary/controls.csv'))
    assert len(list(table('build/benchmark.csv')))==84
    print('Matched trajectories, controls and regression gates OK')
    for p in map(Path,sys.argv[1:]):
        h={name:sha for sha,name in (line.split('  ',1) for line in (V/'build/deliverables.sha256').read_text().splitlines())}
        assert digest(p)==h[p.name]
        if p.suffix=='.html':assert digest(p)==digest(V/'index.html')
        if p.suffix=='.zip':
            with zipfile.ZipFile(p)as z:
                assert z.testzip() is None
                for l in (V/'build/android/dev16.sha256').read_text().splitlines():
                    sha,name=l.split('  ',1)
                    assert hashlib.sha256(z.read('InstrumentTuner110_Android/'+name[2:])).hexdigest()==sha
        print(p.name,'OK')
if __name__=='__main__':check()
