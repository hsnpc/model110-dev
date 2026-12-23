"""Cross-check the short-turn fix on the remaining chromatic harmonica recordings."""
import csv
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

dev = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(dev/'tests/motion9/recorded'))
import run as motion

audio = Path(os.environ['AUDIO'])
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
players = {version: Path(path) for version, path in zip(('dev9', 'dev10'), sys.argv[2:], strict=True)}
rows = [r for r in motion.read(audio/'catalog.csv') if r['instrument']=='ChromaticHarmonica'
        and r['id']!='ext_chromaticharmonica_084_1d8652cf']
assert len(rows)==14
paths = {'dry': [(0.,0.), (1.10,0.)]}
for name, sign in [('rise',1),('fall',-1)]:
    paths[name] = [(0.,0.),(.25,0.),(.44,20*sign),(.58,20*sign),(.80,-12*sign),(1.10,-12*sign)]
modes = ['standard','prostrong','basic']
sha = lambda b: hashlib.sha256(b).hexdigest()

def record(r, folder):
    x, up, sr = motion.load(r, audio)
    assert sr==44100
    nominal = 440*2**((int(r['midi'])-69)/12)
    signals = {key:motion.render(up,sr,curve) for key,curve in paths.items()}
    inputs = {}
    for lead in (0,350,700):
        for key, (wave,*_) in signals.items():
            f = folder / f'{key}-{lead}.f32'
            f.write_bytes(bytes(4*lead)+wave.tobytes())
            inputs[lead,key] = f
    batch = [(lead, mode, key) for lead,key in inputs for mode in modes]
    request = ''.join(f'{sr} 440 {m} direct\t{inputs[i,k]}\n' for i,m,k in batch)
    outputs = {}
    for ver,play in players.items():
        blocks = subprocess.check_output([play], input=request.encode()).strip().split(b'\n\n')
        outputs[ver] = dict(zip(batch,blocks,strict=True))
    def matrix(blob):
        return np.loadtxt(io.BytesIO(blob),delimiter=',',skiprows=1)
    for p,mode,key in batch:
        scene = p,mode,key
        raw = {k:v[scene] for k,v in outputs.items()}
        a,b = map(matrix,raw.values())
        guide = matrix(outputs['dev9'][p,mode,'dry'])
        np.testing.assert_array_equal(a[:,0],guide[:,0])
        np.testing.assert_array_equal(a[:,0],b[:,0])
        t=(guide[:,0]-p)/sr-motion.LEAD
        _,st,cp,mp=signals[key]
        base=motion.interpolate(t,motion.as_cents(guide,nominal),np.interp(t,st,mp))
        expected=base+np.interp(t,st,cp)
        item=dict(id=r['id'],pad=p,mode=mode,path=key,pcm=sha(inputs[p,key].read_bytes()),
                  dev9=sha(raw['dev9']),dev10=sha(raw['dev10']),changed=int(raw['dev9']!=raw['dev10']),
                  other=int(np.any(np.delete(a,2,1)!=np.delete(b,2,1))),frames=len(t))
        for tag,z in [('dev9',a),('dev10',b)]:
            y=motion.as_cents(z,nominal)
            for window,start,end in [('all',.25,1.1),('first',.44,.54),('last',.80,.90)]:
                mask=(t>=start)&(t<end)
                err=np.abs(y[mask]-expected[mask])
                field=tag+'_'+window+'_'
                item[field+'missing']=int(sum(~np.isfinite(y[mask])))
                item[field+'valid']=int(np.sum(np.isfinite(err)))
                for n in (1,5):
                    item[field+'over'+str(n)]=int(np.sum(err>n))
        yield item

data=[]
for r in rows:
    with tempfile.TemporaryDirectory() as temp:
        data.extend(record(r,Path(temp)))
    print(r['id'],len(data),sum(r['changed'] for r in data),flush=True)
motion.csv_write(out/'other-reeds.csv',data)
summary=[]
for path in ('dry','rise','fall','turns'):
    group=[r for r in data if (r['path']!='dry' if path=='turns' else r['path']==path)]
    summary.append(dict(path=path,streams=len(group),**{k:sum(r[k] for r in group)
                        for k,v in group[0].items() if isinstance(v,int) and k!='pad'}))
motion.csv_write(out/'other-reeds-summary.csv',summary)
