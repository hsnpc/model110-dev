"""Validate complete scored windows, then replay groups that could contain a publication."""
import csv, gzip, hashlib, math, os, sys, json, shutil, itertools, io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
kit=Path(os.environ['DEV'])
old=kit/'validation/v0.1.1-dev16/regression/auxiliary'
ref=Path('bank/reference')
dest=Path('bank/results')
out=Path('results/auxiliary')
out.mkdir(parents=True,exist_ok=True)
def load(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as h:return list(csv.DictReader(h))
def write(p,rows):
    with p.open('w',newline='')as h:
        w=csv.DictWriter(h,rows[0]);w.writeheader();w.writerows(rows)
def checked(data,table,tag):
    stamps={r['table']:r for r in load(old/'digests.csv')}
    assert hashlib.sha256(data).hexdigest()==stamps[table][tag],(table,tag)

def reuse():
    for table,folder,key,n in [('acoustic/v018.csv','controls','output_sha256',2280),('levels.csv','bank','stream',6240)]:
        path=ref/folder/table
        for tag in ('dev15','dev16'):checked(path.read_bytes(),table,tag)
        rows=load(path)
        assert len(rows)==n and all(len(r[key])==64 for r in rows)
        (dest/table).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dest/table)
        print('Unchanged full output digests',table,n,flush=True)
def probes():
    sys.path.insert(0,str(kit/'tests/range'))
    import run
    planpath=kit/'validation/v016/range/range/probes.csv'
    plan=load(planpath)
    trials=load(ref/'controls/probes/trials.csv')
    assert len(plan)==5252 and len(trials)==10504
    edits=[r for r in load(old/'pitch-edits.csv') if r['metric']!='extra_hz_at_sample']
    table={(r['key'],r['mode'],r['position']):r for r in edits}
    assert len(table)==len(edits)
    affected={r['key'] for r in edits}
    chosen=set(affected)
    rows={}
    baseline=io.StringIO(newline='')
    detail=io.StringIO(newline='')
    wr=csv.DictWriter(baseline,trials[0]);wr.writeheader()
    wf=csv.writer(detail);wf.writerow(['case','mode','ms','status','hz','target_hz'])
    with gzip.open(ref/'controls/probes/frames.csv.gz','rt') as h:
        traces=itertools.groupby(csv.DictReader(h),key=lambda r:(r['case'],r['mode']))
        for i,(r,((key,mode),data)) in enumerate(zip(trials,traces,strict=True)):
            p=plan[i//2]
            assert (r['case'],r['mode'])==(p['case'],('standard','strong')[i%2])==(key,mode)
            events=list(data)
            sr=int(p['rate']);delay=round(sr*(.5+float(p['delay_ms'])/1000))
            hop={44100:1050,48000:1144}[sr]
            expected=[round(1000*(j-delay)/sr,3) for j in range(hop,delay+sr//2+1,hop) if 0<=j-delay<sr//2]
            assert expected==[float(x['ms']) for x in events],(key,mode,expected,events)
            assert r['track']==''.join(x['status'] for x in events)
            for v in events:
                assert (float(v['hz'])==0)==(v['status']=='-')
            if events[0]['status']!='-':chosen.add(key)
            for x in events:
                edit=table.pop((key,mode,x['ms']),None)
                if edit:
                    assert edit['metric']=='range_hz_at_ms' and x['hz']==edit['dev15']
                    x['hz']=edit['dev16']
                wf.writerow(x.values())
            edit=table.pop((key,mode,''),None)
            if edit:
                assert r[edit['metric']]==edit['dev15']
                r[edit['metric']]=edit['dev16']
            wr.writerow(r)
            rows[key,mode]=(r,[[x[k] for k in ('ms','status','hz','target_hz')] for x in events])
    assert not table and len(rows)==len(trials)
    checked(baseline.getvalue().encode(),'probes/trials.csv','dev16')
    checked(detail.getvalue().encode(),'probes/frames.csv.gz','dev16')
    direct=[dict(case=p['case'],reason='edited' if p['case']in affected else 'tracked_at_first_frame') for p in plan if p['case'] in chosen]
    assert len(chosen)==len(direct)
    write(out/'range-cases.csv',direct)
    print('Verified complete scored windows. Replay',2*len(chosen),'of 10504 on candidate.',flush=True)
    if 'check' in sys.argv:return
    class Screened(ThreadPoolExecutor):
        def map(self,fn,groups):
            def replay(group):
                subset=[p for p in group if p['case'] in chosen]
                current=iter(fn(subset) if subset else [])
                answer=[]
                for p in group:
                    for mode in ('standard','strong'):
                        if p['case'] in chosen:
                            record=next(current)
                            assert record[0]['case']==p['case'] and record[0]['mode']==mode
                            answer.append(record)
                        else:answer.append(rows[p['case'],mode])
                assert next(current,None) is None
                return answer
            return super().map(replay,groups)
    run.ThreadPoolExecutor=Screened
    native=Path(os.environ['CORE17']).parent
    stamp=hashlib.sha256((native/'core.a').read_bytes()).hexdigest()
    assert stamp==json.loads((native/'build.json').read_text())['core_sha256']
    run.run(SimpleNamespace(plan=planpath,build=native,out=dest/'probes',audio=Path('audio'),jobs=int(os.environ['JOBS'])))
if 'range' in sys.argv:probes()
if 'reuse' in sys.argv:reuse()
