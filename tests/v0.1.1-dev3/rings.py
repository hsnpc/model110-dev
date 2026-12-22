"""Replay Basic and Pro strobe integration on paired dev2/dev3 cents and native harmonics."""
import sys,subprocess,json,csv,gzip
import numpy as np
from pathlib import Path
j=Path(__file__).resolve().parent
g=j.parent/'v0.1.1-dev2'
sys.path.insert(0,str(g))
from strobe import read,num,OLD
def compare(app,work,out):
    old=OLD.parent.parent/'v0.1.1-dev2/beats'
    assert read(old/'manifest.csv')==read(work/'manifest.csv')
    data=read(old/'manifest.csv')
    trials=read(work/'trials.csv')
    delta={(int(r['index']),int(r['frame'])):float.fromhex(r['dev2'])for r in read(old/'pitch-delta.csv')}
    def chunks():
        with gzip.open(OLD/'frames.f64.gz','rb')as f,gzip.open(work/'frames.f64.gz','rb')as g:
            chunk=[]
            for i,r in enumerate(data):
                n=int(r['frames'])
                a,b=[np.frombuffer(t.read(n*30*8),dtype='<f8').reshape(n,30).copy() for t in (f,g)]
                trace=[]
                for h,v in enumerate(a):
                    if (i,h) in delta:v[2]=delta.pop((i,h))
                    sample=[v[0]*1e3/int(r['rate']),int(v[1]),num(v[3])]
                    for hz in (v[2],b[h,2]):sample.append(num(1200*np.log2(hz/v[3])) if v[1] else 0.)
                    sample.extend([[int(v[6+6*k]),num(v[8+6*k]),num(v[10+6*k])]for k in range(4)])
                    trace.append(sample)
                assert np.array_equal(a.view('<u8'),b.view('<u8'))
                chunk.append(dict(index=i,kind=trials[i]['group'],mode=r['mode'],trace=trace))
                if len(chunk)==120:
                    yield chunk
                    chunk=[]
            assert not delta and not chunk and f.read()==g.read()==b''
    result={}
    for q in chunks():
        s=subprocess.check_output(['node',g/'strobe.cjs',app/'app/src/main/assets/app.js'],input=json.dumps(q).encode())
        for row in csv.DictReader(s.decode().splitlines()):
            key=tuple(row[k] for k in ('refresh_hz','group','mode'))
            report=result.setdefault(key,dict.fromkeys(row,0))
            for i,(k,val) in enumerate(row.items()):
                if i<3:report[k]=val
                elif k=='peak_speed_delta':report[k]=max(report[k],float(val))
                else:report[k]+=int(val)
    for v in result.values():
        assert sum(v[k] for k in ('changed_tracked','changed_fallback','changed_first','peak_speed_delta'))==0
    with (out/'rings.csv').open('w')as f:
        w=csv.DictWriter(f,fieldnames=list(next(iter(result.values()))),lineterminator='\n')
        w.writeheader();w.writerows(result.values())
    print('Verified identical motion at 60/120 Hz across',sum(r['ring_updates'] for r in result.values()),'band updates.')
if __name__=='__main__': compare(*map(Path,sys.argv[1:]))
