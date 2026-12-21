"""Trace frozen trials, then rerun selected whole trials with host-only gate toggles."""
import csv,gzip,hashlib,io,json,math,os,sys,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
t=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(t/'range'))
import run
base,work,out=map(Path,sys.argv[1:4])
phase=sys.argv[4]
jobs=int(sys.argv[5])
clips={x['id']:x for x in run.read(base/'catalog.csv')}
refs={};lines={};gold=defaultdict(list)
for panel in ('native','probes'):
    cache=work/'cache'/panel
    manifest=json.loads((cache/'manifest.json').read_text())
    assert manifest['plan']==run.sha(base/(panel+'.csv'))
    assert manifest['renderer']==run.sha(Path(run.__file__))
    cases=manifest['cases']
    trials=run.read(base/panel/'trials.csv')
    if phase=='trace':
        with gzip.open(base/panel/'frames.csv.gz','rt') as f:
            for r in csv.DictReader(f):gold[r['case'],r['mode']].append((r['hz'],r['target_hz']))
    for n,p in enumerate(run.read(base/(panel+'.csv'))):
        c=clips[p['id']]; h=cases[p['case']]
        path=cache/h['file']
        assert run.sha(path)==h['sha256']
        rate=int(p['rate']); hop={48000:1144,44100:1050}[rate]
        ref=float(p['a4']); lock=ref*2**((int(c['midi'])-69)/12) if int(p['lock']) else 0
        for m,mode in enumerate(('standard','strong')):
            i=len(lines)
            r=trials[n*2+m]
            assert r['case']==p['case'] and r['mode']==mode
            refs[i]=c,p,mode,h['start'],h['cents'],h['scale'],r
            lines[i]=f"{r['aim_hz']} {math.ceil(h['start']/hop)} {m} {rate} {p['a4']} {lock}\t{path}\n"
if phase=='trace':
    plan=[(i,0,0)for i in lines]
else:
    plan=[(int(r['index']),int(r['site']),int(r['second']))for r in run.read(out/(phase+'_plan.csv'))]
def batch(group):
    data=''.join(f'{k} {l} '+lines[i] for i,k,l in group)
    proc=subprocess.run([work/'batch/audit'],input=data,text=True,capture_output=True,check=True)
    streams=proc.stdout.rstrip().split('\n\n')
    logs=proc.stderr.splitlines()
    assert len(group)==len(streams)==len(logs)
    for (i,k,l),stream,log in zip(group,streams,logs):
        c,p,mode,start,ct,scale,r=refs[i]
        row,detail=run.score(c,p,mode,start,ct,scale,csv.DictReader(io.StringIO(stream)))
        if phase=='trace':
            assert row['track']==r['track'] and [(a,b) for _,_,a,b in detail]==gold[r['case'],mode],(i,r)
        yield [i,k,l,row['track'],row['third_ms'],row['first_hit_ms'],log.strip() if phase=='trace' else '',hashlib.sha256(stream.encode()).hexdigest()[:24]]
s=time.time()
with ThreadPoolExecutor(jobs) as pool,(out/(phase+'.csv')).open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('index site second track third_ms first_ms exits hash96'.split())
    n=0
    for group in pool.map(lambda x:list(batch(x)),[plan[i:i+10] for i in range(0,len(plan),10)]):
        writer.writerows(group);n+=len(group)
        if n%500==0 or n==len(plan):
            f.flush();print(phase,n,len(plan),round(time.time()-s,2),flush=True)
