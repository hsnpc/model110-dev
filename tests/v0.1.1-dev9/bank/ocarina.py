"""Check the raw C#5 carrier interruption at many alignments with two waveform guides."""
import csv
import gzip
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from reference import read, write, rings, REF
from peaks import partials
from displacements import score

name='plk_oca_073_002'
nominal=440.0*2**(4/12)
labels='rate route mode align pad'.split()
versions=['dev6','dev8','dev9']
root=Path(os.environ['SCRATCH'])/'next'
pcm=root/'lab/pcm'
dest=root/'compact'
dest.mkdir(parents=True,exist_ok=True)
work=root/'ocarina'
work.mkdir(exist_ok=True)
source=np.fromfile(pcm/(name+'-48000-direct'),dtype='<f4')[24000:].astype(float)

def cents(a,b):
    return 1200*math.log2(a/b)

@lru_cache(maxsize=4096)
def guides(t):
    tp=partials(source,t,nominal)
    freq=tp.get(1)
    agree=sum(abs(cents(f,freq))<=5 for f in tp.values()) if freq else 0
    sustained=score.reference(name,t,nominal,source)['guide']
    return (sustained or '',freq if agree>=2 else '')

def capture(version,app,core):
    sha=rings.sha(core.read_bytes())
    if version!='dev9':
        assert sha==json.loads((REF.parent.parent/('v0.1.1-'+version)/'bank/probes/run.json').read_text())['core_sha256']
    player=rings.player(app,core,work/version)
    def trial(job):
        rate,route,mode,j,pad=job
        data=bytes(4*pad)+(pcm/f'{name}-{rate}-{route}').read_bytes()
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            file=Path(tmp)/'entry'
            file.write_bytes(data)
            out=subprocess.check_output([player,str(rate),mode,file,route]).strip()
        digest=rings.sha(b'\n'.join(z.split(b'|')[0]for z in out.splitlines()))
        frames,strobes=rings.parse(out,digest)
        info=dict(zip(labels,job))
        info.update(pcm=rings.sha(data),core=sha,stream=digest,strobe=rings.sha(b'\n'.join(strobes)),frames=len(frames))
        rows=[]
        for a,b,c in zip(frames,frames[1:],frames[2:]):
            t=1000*((int(b[0])-pad)/rate-.5)
            if not 540<=t<=760:continue
            x,y,z=[float(k[2]) for k in (a,b,c)]
            triple=a[1]==b[1]==c[1]==b'1' and a[3]==b[3]==c[3]
            jump=max(0,cents(min(x,z),y),cents(y,max(x,z))) if triple else ''
            rows.append(dict(zip(labels,job))|dict(sample=int(b[0]),ms=t,hz=y,excursion=jump,tracked=int(b[1]),target=float(b[3])))
        return info,rows

    jobs=[(rate,route,mode,j,round(j*hop/27)) for rate,hop in [(48000,1144),(44100,1050)]
          for j in range(27) for route in ('direct','mic') for mode in ('standard','prostrong','strong')]
    with ThreadPoolExecutor(int(os.getenv('JOBS',3))) as pool:
        blocks=list(pool.map(trial,jobs))
    stats=[r for r,_ in blocks]
    rows=[x for _,g in blocks for x in g]
    if version=='dev8':
        recorded={(x['rate'],x['route'],x['mode']):x['sha']for x in read(root/'base/bank/runs.csv.gz')
                  if x['id']==name and x['panel']=='native'}
        checked=0
        for row in stats:
            key=tuple(str(row[k]) for k in labels[:3])
            if row['align']==0 and key in recorded:
                assert row['stream']==recorded[key]
                checked+=1
        assert checked==10
    write(work/(version+'-streams.csv'),stats)
    write(work/(version+'-frames.csv'),rows)
    print(version,sha,len(stats),len(rows),sum(x['excursion']!='' and x['excursion']>1 for x in rows),flush=True)

def compare(selected):
    print('Comparing',selected,flush=True)
    def merged(table):
        return zip(*[read(work/(v+'-'+table+'.csv')) for v in selected],strict=True)
    results=[]
    for group in merged('streams'):
        keys=labels+['pcm','strobe','frames']
        assert all(all(r[k]==group[0][k] for k in keys) for r in group)
        entry={k:group[0][k] for k in keys}
        for v,r in zip(selected,group):
            entry[v+'_sha']=r['stream']
        results.append(entry)
    write(dest/'ocarina-streams.csv',results)
    frames=[]
    for group in merged('frames'):
        keys=labels+['sample','ms','tracked','target']
        assert all(all(r[k]==group[0][k] for k in keys) for r in group)
        entry={k:group[0][k] for k in keys}
        t=float(entry['ms'])
        rate=int(entry['rate'])
        h=1000*(1050 if rate==44100 else 1144)/rate
        for shift,mark in [(0,''),(1.5,'center_')]:
            long,short=guides(t-h*shift)
            for freq,kind in [(long,'long'),(short,'short')]:
                entry[mark+kind+'_hz']=freq
                for v,r in zip(selected,group):
                    entry[mark+kind+'_'+v]=cents(float(r['hz']),freq) if freq and int(r['tracked']) else ''
        for v,r in zip(selected,group):
            entry[v+'_hz']=r['hz']
            entry[v+'_excursion']=float(r['excursion']) if r['excursion'] else ''
        frames.append(entry)
    sample=defaultdict(list)
    groups=defaultdict(list)
    for f in frames:
        key=tuple(f[k]for k in labels)
        sample[key].append(f)
        groups['all','all'].append(f)
        for field in ('rate','mode','align','route'):
            groups[field,f[field]].append(f)
        if f['align']=='0' and f['rate']=='48000' and not(f['route']=='direct' and f['mode']=='prostrong'):
            groups['original','five'].append(f)
    with gzip.GzipFile(filename='',fileobj=(dest/'ocarina-frames.csv.gz').open('wb'),mode='wb',mtime=0) as fd:
        import io
        tmp=io.StringIO()
        w=csv.DictWriter(tmp,list(frames[0]),lineterminator='\n')
        w.writeheader();w.writerows(frames)
        fd.write(tmp.getvalue().encode())
    counts=[]
    grid=guides(650)[0]
    assert grid
    for (axis,value),subset in groups.items():
        ids=sorted({tuple(f[k]for k in labels) for f in subset})
        nearest=[min(sample[key],key=lambda f:abs(float(f['ms'])-650))for key in ids]
        for version in selected:
            x=[z[version+'_excursion'] for z in subset if z[version+'_excursion']!='']
            base=dict(axis=axis,value=value,version=version,trials=len(ids),frames=len(subset),triples=len(x),
                      excursion_1=sum(z>1 for z in x),excursion_3=sum(z>3 for z in x),
                      max_excursion=max(x),missing=sum(r['tracked']=='0'for r in subset))
            for name2 in ('long','short','center_long','center_short','tick650'):
                if name2=='tick650':
                    a=[abs(cents(float(z[version+'_hz']),grid)) for z in nearest if int(z['tracked'])]
                else:
                    k=name2+'_'+version
                    a=[abs(r[k]) for r in subset if r[k]!='']
                base.update({name2+'_n':len(a),name2+'_over1':sum(y>1 for y in a),name2+'_mae':np.mean(a) if a else ''})
            counts.append(base)
            if axis in ('all','original'):print(base,flush=True)
    write(dest/'ocarina-summary.csv',counts)
    flagged={(r['rate'],r['route'],r['mode'],r['sample']):r for r in read(REF/'stability-deltas.csv')
             if r['id']==name and r['kind']=='excursion' and r['threshold']=='1' and r['panel']=='native'}
    assert len(flagged)==7
    chosen=[]
    for row in groups['original','five']:
        k=tuple(row[f]for f in ('rate','route','mode','sample'))
        if k not in flagged:continue
        old=flagged.pop(k)
        for ver in ['dev6','dev8']:assert abs(row[ver+'_excursion']-float(old[ver+'_c']))<1e-9
        chosen.append(row)
    assert not flagged
    write(dest/'ocarina-flagged.csv',chosen)

if __name__=='__main__':
    for v in sys.argv[1:]:
        if v=='baseline':compare(versions[:2])
        elif v=='compare':compare(versions)
        else:
            assert v in versions
            capture(v,Path(os.environ['APP'+v[-1]]),Path(os.environ['CORE'+v[-1]]))
