"""Both midpoint clocks and the last part of a short pause on C6 reeds."""
import csv, hashlib, io, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(D/'tests/motion9/recorded'))
import run as s
A=Path(os.environ['AUDIO'])
V=D/'validation/v0.1.1-dev8'
out,work=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
work.mkdir(parents=True,exist_ok=True)
players=dict(zip(('dev7','dev8','dev9'),sys.argv[3:]))
idx,seed=next((i,r) for i,r in enumerate(s.manifest(A)) if r['id'].endswith('1d8652cf'))
m=[dict(r,id=seed['id']) for r in s.read(V/'safety/diagnostic/harmonica-trials.csv')]+s.read(V/'response/reed-phases-trials.csv')
m={(r['id'],r['pad'],r['mode'],r['build']):r for r in m if r['guide']=='fixed'}
cat={r['id']:r for r in s.read(A/'catalog.csv')}
curves=dict(s.paths(seed,idx))
sha=lambda b: hashlib.sha256(b).hexdigest()
rows=[]; edits=[]; groups=[]; detail=[]
def test(i):
    p=round(1050*i/27)
    w=work/name/str(p)
    w.mkdir(exist_ok=True,parents=True)
    for lab,pcm in [('dry',dry),('wet',y)]:
        (w/lab).write_bytes(bytes(4*p)+pcm.tobytes())
    modes=('standard','prostrong','basic')
    def blocks(tag):
        cache=w/tag
        if not cache.exists() or tag=='dev9':
            jobs=''.join(f'44100 440 {mode} direct\t{w/lab}\n' for mode in modes for lab in (['dry','wet'] if tag=='dev7' else ['wet']))
            cache.write_bytes(subprocess.check_output([players[tag]],input=jobs.encode()))
        return iter(cache.read_bytes().strip().split(b'\n\n'))
    it={k:blocks(k) for k in players}
    mat=lambda stream: np.loadtxt(io.BytesIO(stream),delimiter=',',skiprows=1)
    results=[];changes=[]
    for mode in modes:
        d=mat(next(it['dev7']))
        t=(d[:,0]-p)/sr-s.LEAD
        pos=np.interp(t,st,mp)
        ref=s.interpolate(t,s.as_cents(d,nom),pos)
        spec=s.interpolate(*spectra,pos)
        move=np.interp(t,st,cp)
        ys={}
        for tag in it:
            wet=next(it[tag]); arr=mat(wet)
            if tag=='dev7': first=arr
            np.testing.assert_array_equal(first[:,[0,1,3,4,5]],arr[:,[0,1,3,4,5]])
            z=s.as_cents(arr,nom)
            ys[tag]=z
            delta=z-ref
            a=t[(t>=.25)&(t<=.8)&(delta<=-10)]
            b=t[(t>=max(.58,a[0]))&(delta>=-4)] if len(a) else []
            row=dict(id=name,align=i,pad=p,mode=mode,build=tag,pcm=sha((w/'wet').read_bytes()),stream=sha(wet),
                     first_ms=round((a[0]-.345)*1e3,5) if len(a) else '',
                     late=int(not len(a) or a[0]>=.58),back_ms=round((b[0]-.69)*1e3,5) if len(b) else '')
            if tag!='dev9':
                base=m[name,str(p),mode,tag]
                assert base['pcm']==row['pcm'] and base['stream']==row['stream']
                assert abs(float(base['midpoint_delay_ms'])-row['first_ms'])<.006
            for title,guide,lo,hi in [('full',ref,.25,1.1),('spectrum',spec,.25,1.1),('pause',ref,.54,.58),('return',ref,.58,.80)]:
                use=(t>=lo)&(t<hi)&np.isfinite(guide)&np.isfinite(z)
                err=np.abs(z[use]-guide[use]-move[use])
                row[title+'_n']=len(err)
                row[title+'_over5']=int(np.sum(err>5))
                row[title+'_sum']=float(err.sum())
            results.append(row)
        if 'dev9' in ys and results[-2]['late']:
            for j in np.flatnonzero((t>=.25)&(t<=1.10)):
                detail.append(dict(id=name,align=i,pad=p,mode=mode,ms=(t[j]-.44)*1000,
                    fixed=ref[j]+move[j],spectrum=spec[j]+move[j],**{k:v[j] for k,v in ys.items()}))
        for j in np.flatnonzero((ys['dev7']!=ys['dev8'])|(ys['dev8']!=ys.get('dev9',ys['dev8']))):
            if not np.isfinite(ys['dev8'][j]):continue
            changes.append(dict(id=name,align=i,mode=mode,time=t[j],fixed=ref[j]+move[j],spectrum=spec[j]+move[j],**{k:v[j] for k,v in ys.items()}))
    return results,changes
for name in sorted(set(k[0] for k in m)):
    r=cat[name]
    x,up,sr=s.load(r,A)
    dry,*_=s.render(up,sr,curves['control'])
    y,st,cp,mp=s.render(up,sr,curves['reverse'])
    spectra=s.source_reference(x,sr,r)
    nom=440*2**((int(r['midi'])-69)/12)
    with ThreadPoolExecutor(int(os.getenv('JOBS',2))) as pool:
        for results,changes in pool.map(test,range(27)):
            rows.extend(results);edits.extend(changes)
    for tag in players:
        case=[v for v in rows if v['id']==name and v['build']==tag]
        g=dict(id=name,build=tag,n=len(case))
        for k in ('first_ms','back_ms'):
            values=[v[k] for v in case if v[k]!='']
            g[k+'_n']=len(values)
            g[k+'_median']=round(np.median(values),4)
            g[k+'_p90']=round(np.percentile(values,90),4)
        for k in case[0]:
            if k.endswith(('_n','_sum','_over5')) or k=='late':g[k]=sum(v[k] for v in case)
        print(name,tag,g['late'],g['first_ms_median'],g['back_ms_median'],g['full_over5'],flush=True)
        groups.append(g)
s.csv_write(out/'reeds.csv',rows)
s.csv_write(out/'reeds-summary.csv',groups)
s.csv_write(out/'reed-edits.csv',edits)

if detail:s.csv_write(out/'reed-traces.csv',sorted(detail,key=lambda r:(r['id'],r['align'],r['mode'],r['ms'])))
