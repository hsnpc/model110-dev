"""Summarize paired gates and distinguish every selection from a direct replay."""
from pathlib import Path
import os,json,hashlib,csv
from pair import save,read,stat,old,out,kit
def get(key):return json.loads((out/(key+'.json')).read_text())
def rows(key):return read(out/(key+'.csv'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=Path(os.environ['APP16'])/'app/src/main/cpp'
b=Path(os.environ['APP17'])/'app/src/main/cpp'
def hashes(root):return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}
before,after=hashes(a),hashes(b)
changed={k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
save('source-edits.csv',[dict(file=k,dev16=before.get(k,''),dev17=after.get(k,''))for k in sorted(changed)],['file','dev16','dev17'])
baseline=old.parent
references=[]
for line in (baseline/'checksums.sha256').read_text().splitlines():
    digest,name=line.split(maxsplit=1)
    if name.startswith('validation/v0.1.1-dev16/regression/') or name=='validation/v0.1.1-dev16/history-legacy.csv.gz':
        assert sha(kit/name)==digest,name
        references.append(dict(path=name,sha256=digest))
assert len(references)>40
save('references.csv',references)
bank=get('bank/summary')
assert bank['dev17']==sha(os.environ['CORE17'])
assert bank['dev16']==sha(os.environ['CORE16'])
acquisition=[r for r in rows('bank/acquisition')if r['build']=='dev17']
allrow=next(r for r in acquisition if r['axis']=='total')
assert [int(allrow[k]) for k in ('clips','starts','lock','empty','wrong_run','octave_run')]==[3247,69390,60126,5880,4906,2116]
assert len([r for r in acquisition if r['axis']=='instrument'])==71
high=next(r for r in acquisition if r['group']=='C6-C8')
assert (int(high['starts']),int(high['lock']))==(10944,9090)
span=[r for r in rows('bank/span') if r['axis']=='total' and r['kind']=='retreat' and r['hops']=='1']
assert len(span)==5 and all(int(r['valid'])==2350058 for r in span)
gates=[]
def gate(name,before,after,wanted):
    gates.append(dict(metric=name,dev16=before,dev17=after,goal=wanted,met=int(after<=before if wanted=='at_most' else after==before)))
for k in ('lock','empty','wrong_run','octave_run','median_ms','p90_ms'):gate('bank_'+k,allrow[k],allrow[k],'same')
for r in span:gate('retreat_gt_'+r['limit'],int(r['dev16']),int(r['dev17']),'at_most')
for k,v in get('safety/gates').items():
    if k!='fixed':gate('unisons_'+k,{'late_step1':524,'dip_step1':533}[k],v,'at_most')
for key,expected in [('reversal',217),('series',513)]:
    r=get('transfer/'+key)
    assert r['dev16']==expected
    gate(key+'_hits',expected,r['dev17'],'same')
    gate(key+'_time_or_coverage_changes',0,sum(r[k] for k in ('slower','faster','gained','lost')),'same')
    for i,p in enumerate((50,90)):gate(key+'_p'+str(p)+'_ms',r['dev16_ms'][i],r['dev17_ms'][i],'same')
save('gates.csv',gates)
coverage=[]
def entry(name,unit,count,direct):
    assert 0<=direct<=count
    coverage.append(dict(panel=name,unit=unit,comparisons=count,direct=direct,retained=count-direct))
entry('bank','starts',69390,len(rows('bank/replays')))
entry('interference','streams',9694,sum(int(r['direct'])for r in rows('safety/inventory')))
entry('auxiliary','trials',24693,sum(int(r['direct'])for r in rows('auxiliary/coverage')))
for task,n in [('offgrid',2688),('transfer',1728)]:
    direct=n if os.getenv('FULL')=='1' else len(rows(task+'/fresh'))
    entry('continuous' if task=='transfer' else 'offgrid','streams',n,direct)
matched=sum(int(r['direct'])for r in rows('transfer/reversal-streams'))
entry('reversals','streams',576,matched)
entry('holds','streams',576,matched)
for tag,n in [('primary',81),('older',12)]:
    if not (out/'field'/(tag+'.csv')).is_file():
        print('Unverified field panel',tag,flush=True)
        continue
    entry(tag+' field','traces',n,sum(int(r['direct']) for r in rows('field/'+tag)))
if os.getenv('FULL')=='1':
    assert len(coverage)==9 and all(r['retained']==0 for r in coverage),coverage
save('coverage.csv',coverage)
print('Coverage',coverage)
print('Review',[r for r in gates if not r['met']])
if (out/'screen').is_dir():
    from arm_comparison import compare
    save('arm-comparison.csv',list(compare(out)))
