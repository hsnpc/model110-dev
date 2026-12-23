"""Shift the callback boundary on the two reported response differences."""
from check import A, D, R, work, cap, clip, read, H, p, np, sf, subprocess, io, write

sax = 'iop_sopsax_novib_pp_c5b5_077'
ocarina = 'plk_oca_073_002'
plan = D / 'validation/v0.1.1-dev2/reversals/transfer/plan.csv'
row = next(q for q in read(plan) if q['id'] == sax)
row['rate'] = 44100
waves, lead, spec_t, spec = cap.render(row, clip[sax], A)
players = {'dev5':work/'core5/player', 'dev6':work/'core6/player',
           'omit_sparse':work/'core6/observernocarry/player'}
records = []

def render(pcm, sr, mode, route, pad):
    f = work/'sample'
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
write(work/'offsets.csv',records)
print('Rows',len(records))
