"""Screen direct C6-C8 clips or previous third-partial errors on a native build."""
import argparse
import csv
import hashlib
import io
import gzip
import math
import json
import sys
import subprocess
from collections import defaultdict
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

DEV=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(DEV/'tests/range'))
import run

def quick(a):
    base=a.base/'range'
    clips={c['id']:c for c in run.read(base/'catalog.csv')}
    selected=None
    if a.subset=='thirds':
        selected=set()
        old={(r['case'],r['mode']):r for r in run.read(base/'native/trials.csv')}
        with gzip.open(base/'native/frames.csv.gz','rt') as inp:
            for frame in csv.DictReader(inp):
                if frame['status']!='x':continue
                b=old[frame['case'],frame['mode']]
                ratio=float(frame['hz'])/float(b['aim_hz'])
                if abs(abs(1200*math.log2(ratio))-1200*math.log2(3))<50:
                    selected.add(frame['case'])
    candidates=[]
    for p in run.read(base/'native.csv'):
        c=clips[p['id']]
        if c['review']:continue
        if selected is not None:
            if p['case'] not in selected:continue
        elif not 84 <= int(c['midi']) <= 108:
            continue
        if a.subset=='piano' and c['instrument'] not in ('Piano','KawaiUpright','FeltUpright'):
            continue
        candidates.append(p)
    if a.subset=='fast':
        # A deterministic draw from every pitch, with at least one acoustic piano per note.
        bypitch=defaultdict(list)
        for p in candidates:
            bypitch[int(clips[p['id']]['midi'])].append(p)
        order=lambda x: hashlib.sha256(x['id'].encode()).digest()
        candidates=[]
        for midi,v in sorted(bypitch.items()):
            v.sort(key=order)
            pp=[x for x in v if clips[x['id']]['instrument'] in ('Piano','KawaiUpright','FeltUpright')]
            other=[x for x in v if x not in pp]
            candidates+=pp[:2]+other[:3]
    exe=a.build.resolve()/'jobs'
    if (a.build/'build.json').exists():
        info=json.loads((a.build/'build.json').read_text())
        assert info['binary_sha256']==run.sha(exe)
    if a.cache:
        manifest=json.loads((a.cache/'manifest.json').read_text())
        assert manifest['plan']==run.sha(base/'native.csv')
        assert manifest['catalog']==run.sha(a.audio/'clips.csv')
        assert manifest['renderer']==run.sha(Path(run.__file__))
        def play(group):
            lines=[];records=[]
            for p in group:
                r=manifest['cases'][p['case']]
                path=a.cache/r['file']
                assert run.sha(path)==r['sha256']
                assert int(p['lock'])==0
                for i,m in enumerate(('standard','strong')):
                    records.append((clips[p['id']],p,m,r['start'],r['cents'],r['scale']))
                    lines.append(f"{i} {p['rate']} {p['a4']} 0\t{path}\n")
            s=subprocess.run([exe],input=''.join(lines),text=True,capture_output=True,check=True)
            blocks=s.stdout.strip().split('\n\n')
            assert len(blocks)==len(records)
            return [run.score(*rec,csv.DictReader(io.StringIO(out))) for rec,out in zip(records,blocks)]
    else:
        play=lambda g:run.batch(g,clips,a.audio,exe)
    old={(r['case'],r['mode']):r for r in run.read(base/'native/trials.csv')}
    groups=[candidates[i:i+10] for i in range(0,len(candidates),10)]
    output=[]
    with ThreadPoolExecutor(a.jobs) as pool:
        for group in pool.map(play,groups):
            for r,frames in group:
                b=old[r['case'],r['mode']]
                output.append((b,r))
                if r['track']!=b['track']:
                    print(r['id'],r['mode'],b['track'],r['track'],flush=True)
    print('jobs',run.sha(exe),'recordings',len(candidates))
    for mode in ('standard','strong'):
        p=[(b,r) for b,r in output if r['mode']==mode]
        print(mode,len(p),'stable, clean, octave, fully missing, wrong-only (reference then candidate)')
        for j in (0,1):
            print(*[sum(int(k[j][name]) for k in p) for name in ('stable','clean','octave','no_output','wrong_only')])
        print('changes',sum(r['track']!=b['track'] for b,r in p),'gains',sum(int(b['stable'])<r['stable'] for b,r in p),'losses',sum(int(b['stable'])>r['stable'] for b,r in p))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=DEV/'validation/v009/regression',
                   help='Expanded reference regression directory (default v0.0.9)')
    p.add_argument('build',type=Path)
    p.add_argument('--subset',choices=['fast','piano','all','thirds'],default='fast')
    p.add_argument('--audio',type=Path,default=DEV.parent/'InstrumentTuner110_RealAudio')
    p.add_argument('--cache',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    quick(p.parse_args())
