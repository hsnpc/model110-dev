"""Offline archive checks. Python 3.11 or later, no audio or app required."""
import csv, gzip, hashlib, sys, json, math
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parents[2]
R=D/'validation/v0.1.1-dev17';V=D/'validation/v0.1.1-dev16';P=D/'tests/v0.1.1-dev17'
def digest(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def table(p):
    with (gzip.open(p,'rt',encoding='utf8',newline='') if p.suffix=='.gz' else p.open(encoding='utf8',newline='')) as f:
        yield from csv.DictReader(f)
def key(r):return r['pcm'],r['mode']
def condition(r):return r['id'],r['mode'],r['path'],float(r['amount']),int(r['pad'])
def number(r,k):return int(float(r[k]))
metrics='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold valid'.split()
def totals(u,s):
    return Counter({k:number(u,k+s)for k in metrics})
def verify():
    path=R/'checksums.sha256'
    if path.is_file():
        for line in path.read_text().splitlines():
            h,name=line.split('  ',1)
            assert (D/name).resolve().is_relative_to(D) and digest(D/name)==h,name
    assert (R/'build/frozen.sha256').read_bytes()==(R/'build/android/dev17.sha256').read_bytes()
    assert len((R/'build/frozen.sha256').read_text().splitlines())==97
    assert json.loads((R/'build/core17.json').read_text())['core_sha256']=='a55163830000e9531473c89f033cd5d3b4f97c6a9f244e8e449b5029d44dd9a2'
    summaries={(r['panel'],r['group'],r['v']):r for p in ('summary','matrix-summary')for r in table(R/f'panels/{p}.csv')}
    def compare(label,n,counts):
        for v,t in counts.items():
            r=summaries[label,'all',v]
            assert number(r,'n')==n and t==totals(r,''),(label,v,t,totals(r,''))
        print('OK',label,n,counts['17']['departed'],counts['17']['unresolved'])
    stream={}
    for p,n in [('replay',11407),('unchanged',37121)]:
        a=len(stream)
        for r in table(R/f'build/{p}.csv.gz'):
            k=key(r)
            assert k not in stream and len(r['stream17'])==64
            stream[k]=r['stream17']
        assert len(stream)-a==n
    c=list(table(R/'controls/untreated.csv.gz'))
    assert len(c)==5184 and all(stream.pop(key(r))==r['stream17']for r in c)
    assert len(stream)==43344
    seen={};families=Counter()
    union={v:Counter() for v in ('16','17')}
    for label,n in [('history-legacy',2880),('history-spec',2880),('phase-13',25920),('phase-15',25920),('cross-15',17280),('extra',3024)]:
        delta={key(r):r for r in table(R/f'panels/{label}-changes.csv.gz')}
        count={v:Counter() for v in ('16','17')}
        keys=set()
        for x in table(V/f'{label}.csv.gz'):
            k=key(x);assert k not in keys;keys.add(k)
            y=delta.pop(k,None)
            assert (y is None)==(stream[k]==x['stream16'])
            if y:
                assert y['stream16']==x['stream16'] and y['stream17']==stream[k]
            base=totals(x,'16');final=totals(y,'17')if y else base
            count['16'].update(base);count['17'].update(final)
            if label in ('phase-15','cross-15','extra'):
                z=condition(x)
                if z in seen:assert k==seen[z]
                else:
                    seen[z]=k;families[x['family']]+=1
                    union['16'].update(base);union['17'].update(final)
        assert len(keys)==n and not delta
        compare(label,n,count)
    assert len(seen)==43344
    compare('union',len(seen),union)
    other={v:Counter() for v in ('16','17')}
    additional=direct=0
    for x in table(R/'panels/additional.csv.gz'):
        z=condition(x)
        assert z not in seen
        seen[z]=key(x);families[x['family']]+=1;additional+=1
        assert number(x,'root_hits')==0 or number(x,'direct')==1
        direct+=number(x,'direct')
        if x['stream17']!='=':assert number(x,'direct') and number(x,'root_hits')
        base=totals(x,'16');final=base if x['stream17']=='='else totals(x,'17')
        other['16'].update(base);other['17'].update(final)
    assert additional==112176 and len(families)==8
    assert len(set(seen.values()))==len(seen)==155520
    assert set(Counter(z[0]for z in seen).values())=={1620}
    assert set(Counter(z[:-1]for z in seen).values())=={9}
    compare('unexposed cells',additional,other)
    compare('matrix',155520,{v:union[v]+other[v] for v in union})
    assert direct==1544
    print('Direct additional replays',direct)
    a=list(table(R/'evidence/jumps.csv'))
    assert len(a)==53 and all(abs(float(r['actual_stepdev17']))<=5<abs(float(r['step16']))for r in a)
    named=list(table(R/'evidence/named.csv.gz'))
    assert len(named)==481
    arms=list(table(R/'evidence/arms.csv.gz'))
    assert Counter(r['v'] for r in arms)=={v:1446 for v in ('16','17','a','b')}
    assert all(stream[key(r)]==r['digest'] for r in arms if r['v']=='17')
    assert sum(number(r,'new5') for r in arms if r['v']=='17')==0
    c=list(table(R/'controls/crossings-summary.csv'))
    assert len(c)==60 and [sum(number(r,'over5')for r in c if r['build']==b)for b in ['dev16','A8','dev17']]==[20,168,0]
    assert sum(number(r,'n')==19 for r in table(R/'evidence/spread.csv.gz'))==2112
    assert len(list(table(R/'controls/offsets.csv.gz')))==1728
    assert len(list(table(R/'controls/bass17.csv')))==216
    assert len(list(table(R/'controls/swells17.csv')))==144
    routes=list(table(R/'build/sanitized-final.csv'))
    assert routes and all(r['dev17']==r['sanitized17']for r in routes)
    assert len(routes)==180 and sum(number(r,'frames') for r in routes)==11628
    identity=next(table(R/'confirmation/identity.csv'))
    assert identity['dev17']==json.loads((R/'build/core17.json').read_text())['core_sha256']
    assert digest(R/'confirmation/inputs.csv')==identity['manifest']
    confirm=next(r for r in table(R/'confirmation/summary.csv') if r['subset']=='all' and r['group']=='total')
    assert number(confirm,'n')==38880 and number(confirm,'altered')==30
    assert totals(confirm,'16')==totals(confirm,'17')
    assert number(confirm,'departed17')==3007 and number(confirm,'unresolved17')==1126
    sup=json.loads((R/'supplement/summary.json').read_text())
    assert sup['core_sha256']==identity['dev17']
    assert sup['field']['direct']==93 and sup['field']['callbacks']==492077 and sup['field']['mismatches']==0
    assert sup['unisons']['direct']==864 and sup['unisons']['callbacks']==68130 and sup['unisons']['mismatches']==0
    host=json.loads((R/'build/host-suites.json').read_text())
    assert host['core_lib_sha256']==identity['dev17'] and host['suites_total']==20 and host['optional_fixture_checks_skipped']==19
    assert host['suites_passed']==20 and host['suites_failed']==0 and not host['checks_failed']
    assert len(list(table(R/'build/benchmark.csv')))==84
    assert len(list(table(R/'build/timing.csv')))==7
    print('Passed provenance, direct coverage, paired scores, controls and matched window checks.')
if __name__=='__main__':verify()
