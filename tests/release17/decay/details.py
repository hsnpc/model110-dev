"""Measure physical distances for changed error frames on the alignment sweeps."""
from report17 import *
import tempfile
def run():
    cases=[]
    for mat in matrix:
        for prefix in ('native','offset','balanced'):
            data=native(mat)if prefix=='native'else read(out/(prefix+'-'+name(*mat)+'.csv'))
            for row in data:
                a,b=[track(row,v)for v in versions]
                if a==b:continue
                if any(m!=n and (m=='+' or n not in '+-')for m,n in zip(a,b,strict=True)):
                    cases.append((prefix,row,mat))
    changes=[]
    for prefix,row,mat in cases:
        ident=row['id']
        c=byid[ident]
        rate,route,mode=mat
        pad=int(row.get('pad',0))
        f=440*2**((int(c['midi'])-69)/12)
        with tempfile.TemporaryDirectory(dir=lab)as td:
            p=Path(td)/'shift'
            p.write_bytes(bytes(4*pad)+pcm(c,rate,route).read_bytes())
            traces=[]
            for tag,folder in [('16','OLD_BIN'),('17','BIN')]:
                t=replay(Path(os.environ[folder]),*mat,[p])[0]
                series=[]
                for r in csv.DictReader(t.splitlines()):
                    s=int(r['sample'])-rate//2-pad
                    if 0<=s<round(float(c['available_ms'])*rate/1000):
                        hz=float(r['hz'])if int(r['tracked'])else 0.
                        series.append((s,hz,float(r['rms'])))
                assert ''.join(mark(hz,int(c['midi'])) for s,hz,rms in series)==track(row,tag)
                traces.append(series)
        for (s,x,rms),(u,y,_) in zip(*traces,strict=True):
            assert s==u
            a,b=[mark(hz,int(c['midi']))for hz in (x,y)]
            if a==b:continue
            z=dict(panel=prefix,id=ident,note=c['note'],family=c['family'],route=route,mode=mode,rate=rate,pad=pad,
                ms=round(s*1000/rate,4),ref_hz=round(f,5),rms_dbfs=round(20*math.log10(max(rms,1e-10)),3),
                mark16=a,mark17=b,hz16=round(x,5),hz17=round(y,5),
                cents16=round(1200*math.log2(x/f),4)if x>0 else '',cents17=round(1200*math.log2(y/f),4)if y>0 else '')
            changes.append(z)
    if changes:write(out/'frame-review.csv',changes)
if __name__=='__main__':run()
