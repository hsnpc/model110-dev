"""Compare deterministic nuisance signals, matched tones and pickup routing."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'release14/field'))
from build import build
RATE, HOP = 48000, 1144
MODES = ('standard','prostrong','basic','pickup')
VERSIONS = ('v014','v015')


def scenes():
    t = np.arange(RATE*2) / RATE
    rng = np.random.default_rng(140036)
    noise = rng.normal(size=len(t))
    def smooth(n):
        return np.convolve(noise, np.ones(n)/np.sqrt(n), mode='same')
    def wave(f):
        return np.sin(2*np.pi*f*t)
    def burst(start, tau):
        return np.exp(-np.maximum(t-start,0)/tau) * (t >= start)
    def hum(f):
        return .002*(wave(f)+.30*wave(2*f)+.12*wave(3*f))
    knocks = sum(burst(s,.026)*(.035*smooth(23)+.025*wave(133)+.01*wave(537))
                 for s in [.19,.75,1.09,1.54])
    rub = .005*(smooth(55)+.12*noise)*(1+.72*wave(4.52))*np.sin(np.pi*t/2)**2
    fan = .002*(smooth(82)+.3*wave(97)+.17*wave(194))
    hiss = .018*noise*(burst(.75,.046)+burst(1.13,.033))
    for name, background in [('silence',np.zeros_like(t)),('hum50',hum(50)),('hum60',hum(60)),
                             ('knocks',knocks),('rubbing',rub),('fan',fan),('broadband',hiss)]:
        for hz in [0., 51.9, 61.74, 295.8]:
            env = burst(.75,.84)*np.clip((t-.75)/.006,0,1)
            tone = .009*env*(wave(hz)+.65*wave(hz*2)+.44*wave(hz*3)+.2*wave(hz*4))
            yield name+'-'+str(hz), name, hz, (background+tone).astype('<f4')
    # A non-harmonic, overlapping wide descent as a separate routing check.
    x = .012*burst(.12,.87)*wave(437.6)+.014*burst(.75,.76)*wave(295.8)
    yield 'descent','descent',295.8,x.astype('<f4')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def capture(args, out):
    meta = {}
    for v,app,host in [(VERSIONS[0],args.old,args.left),(VERSIONS[1],args.new,args.right)]:
        data = {}
        with TemporaryDirectory() as temp:
            tmp = Path(temp)
            exe = tmp/'sound'
            build(app, host/'core.a', exe)
            pickup = tmp/'external'
            p = (exe.with_suffix('.cpp')).read_text()
            assert p.count('InputProfile::mic')==1 and p.count('bool mic = true;')==1
            p = p.replace('InputProfile::mic','InputProfile::pickup').replace('bool mic = true;', 'bool mic = false;')
            src = pickup.with_suffix('.cpp')
            src.write_text(p)
            subprocess.run(['g++','-std=c++17','-O3','-I',app/'app/src/main/cpp',src,
                            host/'core.a','-pthread','-o',pickup],check=True)
            meta[v] = dict(core_sha256=json.loads((host/'build.json').read_text())['core_sha256'],
                           mic=sha(exe.read_bytes()),external=sha(pickup.read_bytes()))
            pcm = tmp/'audio.f32'
            for name,_,_,x in scenes():
                x.tofile(pcm)
                for mode in MODES:
                    command = [pickup, str(RATE),'standard',pcm] if mode=='pickup' else [exe,str(RATE),mode,pcm]
                    b = subprocess.check_output(command)
                    data[mode+'_'+name] = np.loadtxt(io.BytesIO(b),delimiter=',',skiprows=1)
        np.savez_compressed(out/(v+'.npz'),**data)
        print('Captured',v,len(data),flush=True)
    (out/'builds.json').write_text(json.dumps(meta,indent=2)+'\n')


def render(records):
    buf = io.StringIO()
    w = csv.DictWriter(buf,fieldnames=list(records[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(records)
    return buf.getvalue()


def compare(out, verify):
    rows, totals = [], []
    meta = json.loads((out/'builds.json').read_text())
    a,b = [np.load(out/(v+'.npz'),allow_pickle=False) for v in VERSIONS]
    assert set(a)==set(b) and len(a)==116
    for version,data in zip(VERSIONS,(a,b)):
        sibling = out.parent/'metadata'/('host14.json' if version=='v014' else 'host.json')
        if sibling.exists():
            assert meta[version]['core_sha256']==json.loads(sibling.read_text())['core_sha256']
        for mode in MODES:
            results = []
            for name,background,hz,x in scenes():
                key = mode+'_'+name
                z = data[key]
                assert z.shape==(len(x)//HOP,10) and np.isfinite(z).all()
                assert np.array_equal(z[:,0],HOP*(1+np.arange(len(z))))
                assert np.all((z[:,1]==0)|(z[:,1]==1))
                t = z[:,0]/RATE
                idx = (t>=.75)&(t<1.55) if hz else np.ones(len(t),bool)
                voiced = z[idx,1]>0
                valid = (voiced & (np.abs(1200*np.log2(np.maximum(z[idx,2],.01)/hz))<=50)
                         if hz else np.zeros_like(voiced))
                def longest(flags):
                    ends = np.flatnonzero(np.diff(np.r_[False,flags,False]))
                    return int(np.max(ends[1::2]-ends[::2],initial=0))
                d = dict(version=version,mode=mode,scene=background,hz=hz,hops=int(idx.sum()),
                         voiced=int(voiced.sum()),longest=longest(voiced),matched=int(valid.sum()),
                         hit=int(longest(valid)>=3),changed_hops=int(np.any(a[key]!=b[key],axis=1).sum()),
                         pcm_sha256=sha(x.tobytes()),trace_sha256=sha(z.astype('<f8').tobytes()))
                results.append(d)
                rows.append(d)
            empty = [r for r in results if r['hz']==0]
            tones = [r for r in results if r['hz']>0 and r['scene']!='descent']
            totals.append(dict(version=version,mode=mode,ambient_hops=sum(r['hops'] for r in empty),
                               ambient_voiced=sum(r['voiced'] for r in empty),
                               ambient_sustained=sum(r['longest']>=3 for r in empty),
                               tones=len(tones),tone_hits=sum(r['hit'] for r in tones),
                               descent=results[-1]['hit'],changed_hops=sum(r['changed_hops'] for r in results)))
    a.close()
    b.close()
    for path,content in [(out/'trials.csv',render(rows)),(out/'summary.csv',render(totals))]:
        if verify:
            assert path.read_text()==content, path
        else:
            path.write_text(content)
    print(render(totals),end='')


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ['old','new','left','right']:
        ap.add_argument('--'+key,type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--verify',action='store_true')
    args=ap.parse_args()
    if not args.verify:
        args.out.mkdir(exist_ok=True,parents=True)
        capture(args,args.out)
    compare(args.out,args.verify)
