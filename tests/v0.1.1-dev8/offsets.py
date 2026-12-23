"""Measure all four native cores with shifted input padding and equal clocks."""
import io, subprocess, argparse, sys, hashlib
from pathlib import Path
import numpy as np
import soundfile as sf
D = Path(__file__).resolve().parents[2]
R = D/'validation/v0.1.1-dev6'
sys.path[:0] = [str(D/'tests/v0.1.1-dev2/reversals'), str(D/'tests/release18/motion')]
import capture as cap, panel as p
read = cap.read
H = lambda data: hashlib.sha256(data).hexdigest()
parser = argparse.ArgumentParser()
for arg in ('work','out','audio','app5','app6','app7','app8','core5','core6','core7','core8'):
    parser.add_argument('--'+arg, type=Path, required=True)
args = parser.parse_args()
target = args.work
target.mkdir(exist_ok=True, parents=True)
args.out.mkdir(exist_ok=True,parents=True)
A = args.audio
clip = {z['id']:z for z in read(A/'catalog.csv')}
players = {}
for i in ('5','6','7','8'):
    folder = getattr(args,'app'+i)
    exe = target/('dev'+i)
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(folder/'app/src/main/cpp'),
                    D/'tests/v0.1.1-dev2/reversals/jobs.cpp',getattr(args,'core'+i),
                    '-pthread','-o',exe],check=True)
    players['dev'+i] = exe
sax = 'iop_sopsax_novib_pp_c5b5_077'
ocarina = 'plk_oca_073_002'
plan = D / 'validation/v0.1.1-dev2/reversals/transfer/plan.csv'
row = next(q for q in read(plan) if q['id'] == sax)
row['rate'] = 44100
waves, lead, spec_t, spec = cap.render(row, clip[sax], A)
records = []

def render(pcm, sr, mode, route, pad):
    f = target/'sample'
    payload = bytes(4*pad)+pcm.tobytes()
    f.write_bytes(payload)
    data = f'{sr} 440 {mode} {route}\t{f}\n'.encode()
    result = {}
    for name, exe in players.items():
        run = subprocess.run([exe], input=data, capture_output=True, check=True)
        vals = np.loadtxt(io.BytesIO(run.stdout), delimiter=',', skiprows=1, ndmin=2)
        result[name] = vals
        assert np.array_equal(vals[:,0], result['dev5'][:,0])
    return H(payload), result

def observe(label, sr, anchor, samples, zero, ref_t, ref_c, offset, route, mode, pre, post):
    for j, frame in enumerate(samples['dev6']):
        t = (frame[0]-offset)/sr-zero
        if not (pre <= t < post):
            continue
        g = np.interp(t, ref_t, ref_c, left=np.nan, right=np.nan)
        row = dict(id=label,rate=sr,route=route,mode=mode,pad=offset,pcm_sha256=anchor,ms=t*1e3,guide_c=g)
        for tag, seq in samples.items():
            value = 1200*np.log2(seq[j][2]/grid) if seq[j][1] else np.nan
            row[tag+'_c'] = value
            row[tag+'_error_c'] = value-g
        records.append(row)

grid = 440*2**((int(row['midi'])-69)/12)
for sign in [-1,1]:
    sig,tx,m,clock = waves['historical',sign]
    for pos in range(9):
        pad = round(1050*pos/9)
        for mode in p.MODES:
            h,a = render(sig,44100,mode,'direct',pad)
            observe(sax+('_up_down' if sign<0 else '_down_up'),44100,h,a,lead+.8,
                    tx-.8,np.interp(clock,spec_t,spec,left=np.nan,right=np.nan)+m,
                    pad,'direct',mode,0.,.15)
x,sr = sf.read(A/clip[ocarina]['clip'])
grid = 440*2**((int(clip[ocarina]['midi'])-69)/12)
# Use a fixed time for all offsets, with the same reference that the original bank used.
origin = next(r for r in read(R/'bank/guide-changes.csv') if r['id']==ocarina and r['route']=='direct' and r['mode']=='standard')
sample = next(r for r in read(R/'bank/changed.csv') if r['id']==ocarina and r['route']=='direct' and r['mode']=='standard' and float(r['ms'])==644.)
guide = 1200*np.log2(float(sample['dev5_hz'])/grid)-float(origin['dev5_c'])
for pos in range(9):
    pad=round(1144*pos/9)
    for route,amp in [('direct',1.),('mic',10**(-42/20))]:
        for mode in p.MODES:
            h,a=render((x*amp).astype('<f4'),sr,mode,route,pad)
            observe(ocarina,sr,h,a,.5,[.63,.67],[guide,guide],pad,route,mode,.65-.5*1144/sr,.65+.5*1144/sr)

def save(name,rows):
    import csv
    with (args.out/name).open('w') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
assert len(records)==396
pre=read(D/'validation/v0.1.1-dev7/response/offsets.csv')
for r,z in zip(records,pre,strict=True):
    for k in ('id','pcm_sha256','mode','route','pad'):
        assert str(r[k])==z[k]
    for k in ('dev5_c','dev6_c','dev7_c','guide_c'):
        assert abs(r[k]-float(z[k]))<1e-7
save('offsets.csv',records)
summary=[]
for label in ['up_down','down_up','sax','oca']:
    for mode in [*p.MODES,'all']:
        batch = [r for r in records if label in r['id'] and (mode=='all' or mode==r['mode'])
                 and (label=='oca' or r['ms']<100)]
        threshold=1 if label=='oca' else 5
        rec=dict(panel=label,mode=mode,n=len(batch),limit_c=threshold)
        for tag in players:
            err=np.abs([r[tag+'_error_c'] for r in batch])
            assert np.isfinite(err).all()
            rec[tag+'_over']=int(sum(err>threshold))
            rec[tag+'_mae']=round(float(np.mean(err)),6)
        summary.append(rec)
        if mode=='all':print(rec)
save('offset-summary.csv',summary)
