"""Remove the new periodicRoot exception on the changed-input subset of v016."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,subprocess,sys,tempfile,csv,json
tests=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(tests/'range'))
import run

cpp=Path(os.environ['APP'])/'app/src/main/cpp'
build=Path(os.environ['BIN'])
out=Path(os.environ['LATE_OUT'])
audio=Path(os.environ['AUDIO'])
ref=tests.parent/'validation/v016/range'
assert run.sha(build/'core.a')==json.loads((ref/'binary-digests.json').read_text())['v016']['core.a']
clips={r['id']:r for r in run.read(ref/'range/catalog.csv')}
out.mkdir(exist_ok=True,parents=True)
data=[]
with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    src=(cpp/'mono/scoring.cpp').read_text()
    expr='const bool periodicRoot = resolved'
    assert src.count(expr)==1
    patch=tmp/'scoring.cpp'
    patch.write_text(src.replace(expr,'const bool periodicRoot = false && resolved'))
    probe=tmp/'jobs'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp),
                    build/'jobs.cpp',patch,build/'core.a','-pthread','-o',probe],check=True)
    for panel in ['native','probes']:
        keys={r['case'] for k in ('changes','changed-frames') for r in run.read(ref/f'{panel}-{k}.csv')}
        plan=[r for r in run.read(ref/'range'/(panel+'.csv')) if r['case'] in keys]
        target={(r['case'],r['mode']):r for r in run.read(ref/'range'/panel/'trials.csv')}
        def one(group):
            return run.batch(group,clips,audio,probe)
        with ThreadPoolExecutor(3) as pool:
            pairs=[p for group in pool.map(one,[plan[i:i+6]for i in range(0,len(plan),6)])for p in group]
        assert len(pairs)==2*len(keys)
        for r,frames in pairs:
            s=target[r['case'],r['mode']]
            c=clips[r['id']]
            common=r['stable'] and int(s['stable'])
            data.append(dict(panel=panel,case=r['case'],mode=r['mode'],family=c['family'],
                 review=c['review'],instrument=c['instrument'],note=r['note'],
                 disabled=r['track'],shipped=s['track'],
                 gain=int(s['stable'])-r['stable'],
                 blank_delta=s['track'].count('-')-r['track'].count('-'),
                 correct_delta=s['track'].count('+')-r['track'].count('+'),
                 time_delta_ms=round(float(s['third_ms'])-r['third_ms'],3) if common else ''))
with (out/'root-effect.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,list(data[0]))
    w.writeheader()
    w.writerows(data)
for panel in ('native','probes'):
    for mode in ('standard','strong'):
        d=[r for r in data if r['mode']==mode and r['panel']==panel and not r['review']]
        print(panel,mode,len(d),'gains,losses,earlier,later,correct_delta,blank_delta',
              sum(r['gain']>0 for r in d),sum(r['gain']<0 for r in d),
              sum((r['time_delta_ms']or 0)<0 for r in d),sum((r['time_delta_ms']or 0)>0 for r in d),
              sum(r['correct_delta'] for r in d),sum(r['blank_delta'] for r in d))
