"""Reproducible blind two-line feasibility experiment, independent of the production tuner."""
import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

import numpy as np
import scipy
from scipy.signal import firwin, resample_poly

from observer import analyze

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
OLD = DEV / 'tests/release16'
ARCHIVE = DEV / 'validation/v016/motion/v016'
sys.path.insert(0, str(OLD))
sys.path.insert(0, str(OLD / 'motion'))
import duets
from composite import rec

LEAD = .5
CENTS = 1200.
DURATION = 1.05
TOLERANCE = 1.


def sha(data):
    return hashlib.sha256(data).hexdigest()


def first_run(mask):
    return next((i for i in range(len(mask)-2) if mask[i:i+3].all()), None)


def query_grid(signal, sr):
    hop = {44100: 1050, 48000: 1144}[sr]
    return np.arange(hop, len(signal)+1, hop)


def reduced(mask, v):
    return round(float(np.median(v[mask])), 5) if mask.any() else ''


def evaluate(name, scene, y, sr, times, target, fixed, start, end, direction, group, source, stretch):
    # All observations are generated before loading any trial labels for scoring.
    stops = query_grid(y, sr)
    q = analyze(y, sr, stops, stretch)
    assert np.isfinite(q).all()
    t = stops/sr - LEAD
    a = np.interp(t, times, target)
    b = np.interp(t, times, fixed)
    last = t >= (len(y)/sr - LEAD - .30)
    moving = q[:, 2] > 0
    lines = q[:, 0] > 0
    available = np.isfinite(a) & np.isfinite(b)
    valid = available & moving
    eps = 1.e-7
    err = CENTS*np.log2(np.maximum(q[:, 2], eps) / a)
    err_b = CENTS*np.log2(np.maximum(q[:, 2], eps) / b)
    apart = abs(CENTS*np.log2(a/b)) > 2.0
    follows = valid & (abs(err) <= TOLERANCE)
    pursuit = follows & apart
    mismatch = valid & apart & (abs(err_b) < abs(err))
    over = valid & (np.minimum(abs(err), abs(err_b)) > 1) & (err*err_b > 0)
    settled = first_run(pursuit & (t >= end))
    ready = first_run(moving & (t >= start))
    lag = lambda i, ref: '' if i is None else round((t[i+2]-ref)*1000, 3)
    is_still = scene == 'still'
    no_id = scene == 'close' or is_still
    endpoint = int((last & pursuit).sum() >= .75*last.sum())
    # A fixed component at unison makes the historical closing endpoint non-identifying.
    row = dict(name=name, source=source, scene=scene, group=group, rate=sr, move_c=round(direction, 6),
               start_ms=round(start*1000, 3), end_ms=round(end*1000, 3),
               samples=len(y), pcm_sha256=sha(y.tobytes()), before_n=int(((t>=0) & (t<start)).sum()),
               before_pair=int((lines & (t>=0) & (t<start)).sum()),
               before_motion=int((moving & (t<start)).sum()), any_motion=int(moving.any()),
               n=int((t>=0).sum()), pair=int(lines.sum()), moving=int(moving.sum()),
               compared=int(valid.sum()), false_fixed=int(mismatch.sum()), outside=int(over.sum()),
               first_motion_ms=lag(ready, start), first_accurate_ms='' if no_id else lag(settled, end),
               last_n=int(last.sum()), last_pair=int((last & lines).sum()), last_motion=int((last & moving).sum()),
               last_ref=int((last & available).sum()), last_separated=int((last & apart & available).sum()),
               last_right=int((last & pursuit).sum()), last_wrong_line=int((last & mismatch).sum()),
               last_error_c=reduced(last & valid, abs(err)), last_eligible=int((last & apart & available).sum() >= .75*last.sum()),
               endpoint='' if no_id else endpoint)
    tr = []
    for j in np.flatnonzero(t>=0):
        vals = [t[j]*1000, a[j], b[j], *q[j]]
        tr.append([name]+[round(float(v), 6) if np.isfinite(v) else '' for v in vals])
    return row, tr, q


def old_signals():
    labels = rec.read(ARCHIVE/'duets-trials.csv')
    for i, case in enumerate(duets.jobs()):
        y, t, truth, _ = duets.render(case)
        assert len(labels[3*i:3*i+3])==3
        for r in labels[3*i:3*i+3]:
            assert r['pcm_sha256']==sha(y.tobytes()) and int(r['job'])==i
        yield (f'old-{i:03}', case['path'], y, case['rate'], t, truth, np.full_like(t, case['stationary_hz']),
               duets.START, duets.START+duets.TIME, case['move_c'], str(case['quiet_ratio']), 'legacy')


def fresh_signals(seed=935701):
    # Balanced fixed/moving relative amplitudes, both directions, varying phase, turn speed
    # and instrument register. Trajectories share the same waveforms up to the first change.
    rng = np.random.default_rng(seed)
    kind = 'stress' if seed == 935701 else 'holdout'
    for i in range(64):
        midi = (33, 41, 52, 59, 67, 74, 83, 89)[i//8]
        sr = (44100, 48000)[(i + i//4) % 2]
        ref = rng.uniform(390,490)
        f = ref*2**((midi-69)/12+rng.uniform(-50,50)/1200)
        moving_side = 1 if i%2 == 0 else -1
        spacing = rng.uniform(5,25)
        if i%4 < 2:
            gm, gf = .70, 1.
            strength = 'quieter'
        else:
            gm, gf = 1., .80
            strength = 'louder'
        group = ('upper-' if moving_side>0 else 'lower-')+strength
        start = rng.uniform(.63,1.10)
        end = start+rng.uniform(.12,.61)
        t = np.arange(round(sr*2.6))/sr
        k = np.arange(1,7)[:,None]
        B = rng.uniform(0, .00038, (2,1,1))
        ratio = k*np.sqrt((1+B*k**2)/(1+B))
        angle = rng.uniform(-np.pi, np.pi, (2,6,1))
        weights = rng.uniform(.5, 1.5, (2,6,1)) / k**1.2
        decay = rng.uniform(.55,1.35,(2,6,1))
        envelope = .095*weights*(1-np.exp(-t/.009))*np.exp(-decay*t)
        noise = rng.standard_normal(len(t))*10**(-74/20)
        reference = np.full_like(t, f)
        static = gf*np.sum(envelope[0]*np.sin(2*np.pi*f*ratio[0]*t+angle[0]), axis=0)
        delta = (5.,12.,20.,10.)[(i//4+i//8)%4]
        for scene, change in [('still',0.), ('open', moving_side*delta),
                              ('cross', -moving_side*(spacing+delta))]:
            truth = f*np.exp2((moving_side*spacing+np.interp(t,[start,end],[0.,change]))/1200)
            phase = np.r_[0., np.cumsum(np.pi*(truth[1:]+truth[:-1])/sr)]
            varied = gm*np.sum(envelope[1]*np.sin(ratio[1]*phase+angle[1]), axis=0)
            y = np.pad(static+varied+noise,(round(sr*LEAD),0)).astype('<f4')
            assert np.max(abs(y))<1.
            yield (f'{kind}-{i:02}-{scene}', scene, y,sr,t,truth,reference,start,end,change,group,kind)


def select_pairs(audio):
    locations = {r['id']:r['sha256'] for r in rec.read(audio/'sources.csv')}
    used = {locations[r['id']] for table in ['recorded-trials','composite-trials']
            for r in rec.read(ARCHIVE/(table+'.csv'))}
    groups = collections.defaultdict(list)
    for r in rec.read(audio/'catalog.csv'):
        if locations[r['id']] in used or r['review'] or float(r['available_ms']) < 1190:
            continue
        if not 40 <= int(r['midi']) <= 90:
            continue
        line = 1200*np.log2(float(r['line_hz'])/440)-100*(int(r['midi'])-69)
        if abs(line)<40:
            groups[r['family'],r['instrument'],int(r['midi'])].append(r)
    for family in sorted({k[0]for k in groups}):
        instruments = collections.Counter()
        registers = collections.Counter()
        for i in range(6):
            def rank(key):
                _, ins, midi = key
                return instruments[ins], registers[midi//12], sha(f'pair17/{ins}/{midi}'.encode())
            available = [k for k in groups if k[0]==family and len({
                locations[r['id']]for r in groups[k]if locations[r['id']]not in used}) >= 2]
            key = min(available,key=rank)
            _, ins, midi = key
            instruments[ins] += 1
            registers[midi//12] += 1
            pair = []
            for r in sorted(groups.pop(key),key=lambda x:sha(('source17/'+x['id']).encode())):
                if locations[r['id']] in used:
                    continue
                used.add(locations[r['id']])
                pair.append(r)
                if len(pair)==2:
                    break
            assert len(pair)==2
            yield i,pair


def real_source(audio, row, rate, base):
    # Isolated samples feed the scorer only. Agreement between two or more partials is required.
    raw,sr=rec.sf.read(audio/row['clip'])
    assert sha((audio/row['clip']).read_bytes())==row['clip_sha256']
    assert len(raw)*1./sr >= 1.689 and sr==int(row['sr'])
    raw=np.convolve(raw,firwin(193,.75*min(1.,rate/sr),window=('kaiser',8.6)),'same')
    orig=440*2**((int(row['midi'])-69)/12)
    ts,guide=rec.source_reference(raw,sr,row)
    up=resample_poly(raw,16,1,window=('kaiser',8.6))
    t=np.arange(round(DURATION*rate))/rate
    def make(turn):
        speed=(base/float(row['line_hz']))*np.exp2(turn/1200)
        mapped=np.r_[0.,np.cumsum(.5*(speed[1:]+speed[:-1]))]/rate
        coords=16*(int(row['onset_clip_sample']) + mapped*sr)
        i=np.floor(coords).astype(int)
        w=coords-i
        assert i[-1]+2<len(up)
        a,b,c,d=up[i-1],up[i],up[i+1],up[i+2]
        signal=b+.5*w*((c-a)+w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d)))
        reference=orig*np.exp2(np.interp(mapped,ts,guide,left=np.nan,right=np.nan)/1200)*speed
        return signal,reference
    return make,t


def recorded_signals(audio, roster):
    seen = []
    for i,(j,pair) in enumerate(select_pairs(audio)):
        a,b=pair
        seen.extend([a['id'],b['id']])
        sr=(44100,48000)[(i//2+i//6)%2]
        first = 440*2**((int(a['midi'])-69)/12 + (-37.1,23.6,-11.9,49.8,7.4,-30.6)[j]/1200)
        side=1 if i%2==0 else -1
        initial=first*2**(side*(9,19,26)[(j//2+i//6)%3]/1200)
        ga,gb=[(1.,.72),(.85,1.),(1.,1.)][(j//2+i//6)%3]
        start=(.38,.43,.48)[(j//2)%3]
        end=start+.18
        make,t=real_source(audio,a,sr,first)
        make_b,_=real_source(audio,b,sr,initial)
        static,guide=make(np.zeros_like(t))
        fixed,ref0=make_b(np.zeros_like(t))
        early=(t>=.08)&(t<.30)
        # Common gain for each pair is determined before the movement.
        fixed_gain=ga/max(1.e-5,np.sqrt(np.mean(static[early]**2)))
        moving_gain=gb/max(1.e-5,np.sqrt(np.mean(fixed[early]**2)))
        scale=.58/max(np.max(abs(fixed_gain*static))+np.max(abs(moving_gain*fixed)),1.e-5)
        roster.append(dict(pair=i,family=a['family'],instrument=a['instrument'],note=a['note'],fixed=a['id'],
                           moving=b['id'],ratio=gb/ga,carrier_hz=first,initial_hz=initial))
        for scene,step in [('still',0.),('open',side*12.)]:
            change=np.interp(t,[start,end],[0,step])
            moving,truth=make_b(change)
            values=scale*(fixed_gain*static+moving_gain*moving)
            assert max(abs(values))<1.
            y=np.pad(values,(round(sr*LEAD),0)).astype('<f4')
            yield (f'real-{i:02}-{scene}',scene,y,sr,t,truth,guide,start,end,step,a['family'],'recorded')
    assert len(seen)==len(set(seen))==96


def negatives():
    """A true single source undergoing AM or vibrato should not trigger two-source pursuit."""
    rng=np.random.default_rng(23981)
    for i in range(32):
        sr=(48000,44100)[i%2]
        t=np.arange(round(2.6*sr))/sr
        base=440*2**(rng.uniform(-3.0,1.9))
        k=np.arange(1,7)[:,None]
        phase=rng.uniform(0,2*np.pi,(6,1))
        envelope=.12/k**1.1*(1-np.exp(-t/.008))*np.exp(-t*.9)
        for scene in ['am','vibrato']:
            shift=0 if scene=='am' else 10
            freq=base*np.exp2(shift*np.sin(2*np.pi*5*t)/1200)
            modulation=(1.+.99*np.cos(2*np.pi*(.5+i%8*.7)*t))*.5 if scene=='am' else 1.
            integral=np.r_[0.,np.cumsum(np.pi*(freq[1:]+freq[:-1])/sr)]
            x=np.sum(envelope*np.sin(k*integral+phase),axis=0)*modulation
            y=np.pad(x,(round(LEAD*sr),0)).astype('<f4')
            yield (f'negative-{i:02}-{scene}','still',y,sr,t,freq,freq,.80,1.2,0.,scene,'single')


def summary(rows):
    out=[]
    for key in sorted(set((r['source'],r['scene']) for r in rows)):
        panel=[r for r in rows if (r['source'],r['scene'])==key]
        for label in ['all']+sorted({r['group']for r in panel}):
            s=[r for r in panel if r['group']==label or label=='all']
            total=lambda k:sum(r[k]for r in s)
            lags=[r['first_accurate_ms']for r in s if r['first_accurate_ms']!='']
            out.append(dict(source=key[0],scene=key[1],group=label,n=len(s),any_pair=sum(r['pair']>0 for r in s),
                            motion=total('any_motion'),early=sum(r['before_motion']>0 for r in s),
                            held_motion=sum(r['last_motion']>=.75*r['last_n'] for r in s),
                            eligible=total('last_eligible'),held_correct=sum(r['endpoint']==1 for r in s),
                            settled_n=len(lags),settled_median=round(float(np.median(lags)),3) if lags else '',
                            last_n=total('last_n'),last_motion=total('last_motion'),last_right=total('last_right'),
                            wrong_line=total('last_wrong_line'),all_outside=total('outside')))
    return out


def comparison(rows):
    # Collapse profiles to distinct inputs. Report baseline scores on the same temporal grid.
    byname={r['name']:r for r in rows}
    hist=collections.defaultdict(list)
    with gzip.open(ARCHIVE/'duets-hops.csv.gz','rt') as src:
        for r in csv.DictReader(src):
            if float(r['ms']) >= 2300:
                hist[(int(r['job']),r['mode'])].append(r)
    data=[]
    for index,case in enumerate(duets.jobs()):
        if case['path']!='open':
            continue
        name=f'old-{index:03}'
        r=byname[name]
        row=dict(name=name,ratio=r['group'],midi=case['midi'],reference=case['ref'],n=r['last_n'],
                 observer_hits=r['last_right'],observer_pass=r['endpoint'])
        for mode in ['standard','prostrong','basic']:
            s=hist[index,mode]
            assert len(s)==r['last_n']
            count=sum(abs(1200*np.log2(max(1.e-7,float(z['measured_hz']))/float(z['movable_hz'])))<=1 for z in s)
            row[mode+'_hits']=count
            row[mode+'_pass']=int(count>=.75*len(s))
        data.append(row)
    assert len(data)==36 and sum(r[m+'_pass'] for r in data for m in ['standard','prostrong','basic'])==10
    return data


def check_prefix(pcm,sr,q,stretch):
    stops=query_grid(pcm,sr)
    cut=round(.67*len(pcm))
    prefix=analyze(pcm[:cut], sr, stops[stops<=cut], stretch)
    np.testing.assert_allclose(prefix,q[stops<=cut],rtol=1.e-8,atol=1.e-8)


def run(audio,out,stretch):
    rows=[]
    roster=[]
    checks=0
    previous=None
    with (out/'frames.csv.gz').open('wb')as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0)as archive, io.TextIOWrapper(archive,newline='')as f:
        wr=csv.writer(f)
        wr.writerow('name ms move_hz fixed_hz lower_hz upper_hz pursuit_hz votes'.split())
        for panel in [old_signals(),fresh_signals(),fresh_signals(237981),recorded_signals(audio,roster),negatives()]:
            for i,args in enumerate(panel):
                row,tr,q=evaluate(*args, stretch)
                y,sr,start=args[2],args[3],args[7]
                if i%16==0:
                    check_prefix(y,sr,q,stretch)
                    checks+=1
                if args[1]=='still':
                    previous=q
                else:
                    before=query_grid(y,sr)/sr-LEAD < start
                    np.testing.assert_allclose(q[before],previous[before],rtol=1.e-8,atol=1.e-8)
                rows.append(row)
                wr.writerows(tr)
            print(rows[-1]['source'],len(rows),flush=True)
    assert len(rows)==108+192+192+96+64 and len({r['name']for r in rows})==len(rows)
    rec.csv_write(out/'roster.csv',roster)
    rec.csv_write(out/'trials.csv',rows)
    rec.csv_write(out/'summary.csv',summary(rows))
    rec.csv_write(out/'legacy-comparison.csv',comparison(rows))
    frozen=[HERE/f for f in ['run.py','observer.py']]+[OLD/'motion/duets.py',OLD/'motion/composite.py',
             DEV/'tests/motion9/recorded/run.py',ARCHIVE/'duets-trials.csv',ARCHIVE/'duets-hops.csv.gz',
             ARCHIVE/'recorded-trials.csv',ARCHIVE/'composite-trials.csv']
    meta=dict(stretch=stretch,numpy=np.__version__,scipy=scipy.__version__,prefix_checks=checks,paired_checks=sum(r['scene']!='still' for r in rows),
              rows=len(rows),inputs={str(k.relative_to(DEV)):sha(k.read_bytes())for k in frozen},
              references={k:sha((audio/k).read_bytes())for k in ['catalog.csv','sources.csv']})
    (out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for tag, flag in [('base', False), ('stretch', True)]:
        folder = args.out/tag
        folder.mkdir(exist_ok=True)
        run(args.audio, folder, flag)
    r = rec.read(args.out/'base/trials.csv')
    s = rec.read(args.out/'stretch/trials.csv')
    for a,b in zip(r,s, strict=True):
        assert a['pcm_sha256']==b['pcm_sha256'] and a['name']==b['name']
    assert (args.out/'base/roster.csv').read_bytes()==(args.out/'stretch/roster.csv').read_bytes()
