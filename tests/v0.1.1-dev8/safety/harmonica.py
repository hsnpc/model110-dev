"""Independent hold and latency check for chromatic harmonica at 27 callback phases."""
import hashlib, io, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import numpy as np

D=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/motion9/recorded'))
import run as s
A=Path(os.environ['AUDIO'])
if len(sys.argv) not in (5,6):
    raise SystemExit('harmonica.py DEV7_PLAYER RC1_PLAYER DEV8_PLAYER OUTPUT_DIRECTORY [ALTERNATE_C6_ID]')
players=list(map(Path,sys.argv[1:4]))
dest=Path(sys.argv[4]);dest.mkdir(exist_ok=True,parents=True)
labels=('dev7','dev8-rc1','dev8')
modes=('standard','prostrong','basic')
idx,r=next((i,r) for i,r in enumerate(s.manifest(A)) if r['id']=='ext_chromaticharmonica_084_1d8652cf')
# Keep the original motion and clock on the additional C6 sources.
if len(sys.argv)==6:
    r=next(v for v in s.read(A/'catalog.csv') if v['id']==sys.argv[5])
    assert r['instrument']=='ChromaticHarmonica' and r['midi']=='84'
    labels=('dev7','dev8')
    players=[players[0],players[2]]
x,up,sr=s.load(r,A)
assert sr==44100
nom=440*2**((int(r['midi'])-69)/12)
spectra=s.source_reference(x,sr,r)
curves=dict(s.paths(r,idx))
dry,*_=s.render(up,sr,curves['control'])
signal,st,cp,mp=s.render(up,sr,curves['reverse'])
def digest(x):return hashlib.sha256(x).hexdigest()
def run(i):
    pad=round(1050*i/27)
    a=bytes(4*pad)+dry.tobytes()
    b=bytes(4*pad)+signal.tobytes()
    raw=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        (root/'dry').write_bytes(a)
        (root/'moved').write_bytes(b)
        for j,player in enumerate(players):
            req=''.join(f'{sr} 440 {m} direct\t{root/scene}\n' for m in modes for scene in (['dry','moved'] if j==0 else ['moved']))
            raw.append(subprocess.check_output([player],input=req.encode()).strip().split(b'\n\n'))
    def mat(blob):
        return np.loadtxt(io.BytesIO(blob),delimiter=',',skiprows=1)
    records=[];chgs=[];curves_out=[]
    for j,m in enumerate(modes):
        dry_mat=mat(raw[0][j*2])
        blobs=[raw[0][j*2+1],*[other[j] for other in raw[1:]]]
        mats=list(map(mat,blobs))
        for v in mats:
            np.testing.assert_array_equal(dry_mat[:,0],v[:,0])
            np.testing.assert_array_equal(mats[0][:,[0,1,3,4,5]],v[:,[0,1,3,4,5]])
        ys=[s.as_cents(v,nom) for v in mats]
        t=(dry_mat[:,0]-pad)/sr-s.LEAD
        motion=np.interp(t,st,cp)
        pos=np.interp(t,st,mp)
        guide=s.interpolate(t,s.as_cents(dry_mat,nom),pos)
        spec=s.interpolate(*spectra,pos)
        source=np.where(np.isfinite(spec),spec,float(r['ref_delta_c']))
        changed=np.any([mat[:,2]!=mats[0][:,2] for mat in mats[1:]],axis=0)
        if len(labels)==2 and np.any(changed):
            for k in np.flatnonzero((t>=.23)&(t<=1.05)):
                curves_out.append(dict(align=i,pad=pad,mode=m,time=t[k],fixed=guide[k]+motion[k],
                                       spectrum=spec[k]+motion[k],dev7=ys[0][k],dev8=ys[1][k]))
        for k in np.flatnonzero(changed):
            chgs.append(dict(align=i,pad=pad,mode=m,time=t[k],fixed=guide[k]+motion[k],spectrum=spec[k]+motion[k],**{v:y[k] for v,y in zip(labels,ys)}))
        for v,y,block in zip(labels,ys,blobs):
            mid=s.metric(t,y,guide,motion,source,curves['reverse'],'reverse')['midpoint_delay_ms']
            for kind,z in [('fixed',guide),('spectrum',spec)]:
                row=dict(align=i,pad=pad,mode=m,build=v,pcm=digest(b),stream=digest(block),guide=kind,midpoint_delay_ms=mid)
                for tag,start,end in [('first',.44,.54),('last',.8,.9),('total',.25,1.10)]:
                    here=(t>=start)&(t<end)
                    used=here&np.isfinite(y)&np.isfinite(z)&(abs(z-source)<=50)&(abs(y-source-motion)<=50)
                    err=abs(y[used]-z[used]-motion[used])
                    for field,num in dict(n=here.sum(),used=used.sum(),missing=sum(here&~np.isfinite(y)),over1=sum(err>1),over5=sum(err>5),absolute=sum(err)).items():
                        row[tag+'_'+field]=num
                records.append(row)
    return records,chgs,curves_out
with ThreadPoolExecutor(int(os.getenv('JOBS',2))) as pool:
    data,diffs,curves_out=zip(*pool.map(run,range(27)))
rows=[r for g in data for r in g];chgs=[r for g in diffs for r in g]
def save(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
save(dest/'harmonica-trials.csv',rows)
examples=[v for g in curves_out for v in g]
if examples:save(dest/'harmonica-examples.csv',examples)
if chgs:save(dest/'harmonica-differences.csv',chgs)
totals=[]
for mode in ['all',*modes]:
    for kind in ('fixed','spectrum'):
        for build in labels:
            g=[r for r in rows if (mode=='all' or r['mode']==mode) and r['guide']==kind and r['build']==build]
            ms=[r['midpoint_delay_ms'] for r in g if r['midpoint_delay_ms']!='']
            agg=dict(mode=mode,guide=kind,build=build,n=len(g),midpoint_n=len(ms),median_ms=np.median(ms),mean_ms=np.mean(ms))
            agg.update({k:sum(r[k] for r in g) for k in g[0] if k.startswith(('first_','last_','total_'))})
            totals.append(agg)
save(dest/'harmonica-summary.csv',totals)
