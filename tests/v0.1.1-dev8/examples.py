"""Recapture chart examples and verify every emitted stream against its panel hash."""
from pathlib import Path
import argparse, csv, gzip, hashlib, io, subprocess, sys, tempfile
import numpy as np

D = Path(__file__).resolve().parents[2]
V = D / 'validation/v0.1.1-dev2/reversals'
T = D / 'tests/v0.1.1-dev2/reversals'
ver = ('dev6', 'dev7', 'dev8')
def data(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        return list(csv.DictReader(f))

def run(a, kind):
    root = a.out.parent
    if kind == 'harp':
        sys.path.insert(0, str(T))
        import capture as c
        sample = 'orch_harp_065_mf_db27eb'
        row = next(r for r in data(V/'transfer/plan.csv') if r['id']==sample)
        row['rate']=44100
        clip = next(r for r in data(a.audio/'catalog.csv') if r['id']==sample)
        waves,lead,*_=c.render(row,clip,a.audio)
        grid=440*np.exp2((int(row['midi'])-69)/12)
        ids=(15,)
        real='historical',1
        plain='control',0
        route='direct'
        modes=('standard',)
        hashes={}
        for v in ver:
            for label in ['dry','turns']:
                for q in data(root/f'safety/focus/{v}-{label}.csv'):
                    if q['id']==sample and q['sign'] in ('0','1') and q['guide']!='spectral':
                        hashes.setdefault((int(q['align27']),q['mode'],int(q['sign'])),dict(pcm=q['pcm']))[v]=q['stream']
    else:
        sys.path.insert(0, str(D/'tests/v0.1.1-dev3/holdout'))
        import capture as c
        rows,cat=c.schedule(a.audio)
        row=dict(rows[80],rate=44100)
        sample=row['id']
        assert 'oca_' in sample
        waves,*_=c.render(row,cat[sample],a.audio)
        grid,lead=row['grid'],c.LEAD
        ids=range(11,19)
        real,plain,route,modes='vib','dry','mic',c.PROFILES
        hashes={(int(q['align27']),q['mode'],q['path']):q for q in data(root/'transfer/crest-hashes.csv.gz')
                if q['id']==sample and q['rate']=='44100'}
    sr=row['rate']
    def render(tag,path):
        sig=bytes(4*pad)+waves[path][0].tobytes()
        source.write_bytes(sig)
        expected=hashes[align,mode,path[1] if kind=='harp' else path]
        assert hashlib.sha256(sig).hexdigest()==expected['pcm']
        cmd=f'{sr} {row["ref"]} {mode} {route}\t{source}\n'
        raw=subprocess.check_output([bins[tag]],input=cmd.encode()).strip()
        assert hashlib.sha256(raw).hexdigest()==expected[tag]
        raw=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
        t=(raw[:,0]-pad)/sr-lead
        z=np.full(len(t),np.nan)
        ok=raw[:,1]==1
        z[ok]=1200*np.log2(raw[ok,2]/grid)
        return t,z
    cases=[]
    with tempfile.TemporaryDirectory() as name:
        scratch=Path(name)
        bins={v:scratch/v for v in ver}
        for v,exe in bins.items():
            subprocess.run(['g++','-O3','-std=c++17','-I'+str(getattr(a,'app'+v[-1])/'app/src/main/cpp'),
                            T/'jobs.cpp',getattr(a,'core'+v[-1]),'-pthread','-o',exe],check=True)
        source=scratch/'sample'
        for align in ids:
            pad=round(1050*align/27)
            for mode in modes:
                td,z=render('dev6',plain)
                captures=[render(v,real) for v in ver]
                t=captures[0][0]
                _,tx,delta,clock,*extra=waves[real]
                if kind=='ocarina':
                    delta,clock=delta+clock,extra[0]
                src=np.interp(t,tx,clock)
                src=np.where(abs(src-t)<1.e-8,t,src)
                ref=np.interp(src,td,np.where(abs(z)<=50,z,np.nan),left=np.nan,right=np.nan)+np.interp(t,tx,delta)
                for j,at in enumerate(t):
                    if not (.18<=at<=1.05):continue
                    y=[r[1][j] for r in captures]
                    cases.append(dict(id=sample,mode=mode,pad=pad,align=align,ms=1000*(at-(.8 if kind=='harp' else 0)),
                                      guide=ref[j],**dict(zip(ver,y))))
    out=a.out/f'{kind}-examples.csv'
    with out.open('w') as f:
        w=csv.DictWriter(f,list(cases[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(cases)
    print(kind,len(cases),'callbacks')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app6','app7','app8','core6','core7','core8','audio','out'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('kind',choices=('harp','ocarina'))
    a=p.parse_args()
    run(a,a.kind)
