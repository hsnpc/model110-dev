"""Off-grid transient controls for the MONO high-frequency assist."""
import argparse, csv, io, math, pathlib, subprocess, tempfile
import numpy as np

def probe(path, exe):
    rng = np.random.default_rng(138)
    records = []
    jobs = []
    for rate in (44100, 48000):
        for i,high in enumerate(np.geomspace(2337, 4168, 9)):
            delay = int((0.5 + rng.uniform(0, 0.022)) * rate)
            t = np.arange(round(0.5*rate))/rate
            noise = 0.027 * rng.standard_normal(t.size) * np.exp(-t / 0.017)
            impact = 0.018 * np.sin(2*math.pi*122*t) * np.exp(-t/0.022)
            for scene in ('strike','click','partial'):
                hz = high / 9 if scene == 'partial' else high
                y = noise + impact
                if scene == 'strike':
                    for d, a in zip((-4.3,0.,3.8), (0.65,1.,0.57)):
                        y = y + 0.008*a*np.sin(2*math.pi*(high+d)*t)*np.exp(-t/0.10)
                elif scene == 'partial':
                    for number,a in zip((1,2,3,4,5,9),(0.42,0.35,0.30,0.24,0.18,1)):
                        y = y + 0.015*a*np.sin(2*math.pi*number*hz*t)*np.exp(-t/0.21)
                else:
                    y = y + 0.10*np.sin(2*math.pi*high*t)*np.exp(-t/0.002)
                fn = path/(str(len(records))+'.raw')
                np.pad(y,(delay,0)).astype('=f4').tofile(fn)
                for j,mode in enumerate(('standard','strong')):
                    records.append((rate,i,scene,mode,hz,delay))
                    jobs.append(f'{j} {rate} 440 0\t{fn}\n')
    frames = subprocess.run([exe],input=''.join(jobs),text=True,capture_output=True,check=True).stdout.strip().split('\n\n')
    assert len(frames) == len(records)
    rows = []
    for rec, block in zip(records,frames):
        rate, i, scene, mode, hz, delay = rec
        track=''
        for f in csv.DictReader(io.StringIO(block)):
            if int(f['sample']) < delay: continue
            if int(f['tracked']) == 0: track += '-'
            elif scene == 'click': track += 'x'
            elif abs(1200*math.log2(float(f['hz'])/hz)) < 50: track += '+'
            else: track += 'x'
        rows.append((rate,i,scene,mode,hz,track))
    return rows

parser=argparse.ArgumentParser()
parser.add_argument('base',type=pathlib.Path)
parser.add_argument('candidate',type=pathlib.Path)
parser.add_argument('out',type=pathlib.Path)
a=parser.parse_args()
with tempfile.TemporaryDirectory() as temp:
    ref, new = [probe(pathlib.Path(temp),p.resolve()) for p in (a.base,a.candidate)]
with a.out.open('w') as f:
    w=csv.writer(f)
    w.writerow(('rate','index','scene','mode','hz','base_track','candidate_track'))
    for b,r in zip(ref,new):
        assert b[:-1] == r[:-1]
        w.writerow([*b,r[-1]])
for scene in ('strike','click','partial'):
    for run in (ref,new):
        t=[r[-1] for r in run if r[2]==scene]
        print(scene,len(t),sum('+++' in x for x in t),sum('x' in x for x in t),sum('xxx' in x for x in t))
