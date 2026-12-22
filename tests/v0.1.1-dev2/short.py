"""Pair the 738 recorded trials. Keep the frozen dry control and endpoint masks visible."""
import csv
import gzip
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'v0.1.1-dev1/field'))
import controlled as c

BASE = c.BASE/'rec'
FROZEN = DEV/'validation/v0.1.1-dev1/field/short-paired.csv'
END = dict(fine=.55, medium=.52, late=.79, wide=.52, reverse=.8)
KEYS = ('hit3', 'held', 'held_1', 'held_5', 'later_loss', 'last3', 'end_paired',
        'end_ok', 'end_blank', 'end_over5', 'max_c', 'settle_ms')
ADD = ('spectral_n', 'spectral_blank', 'spectral_1', 'spectral_5', 'spectral_50')
POST = ('post_missing','post_wrong','post_octave','post_double_octave')
def groups(folder):
    out = defaultdict(list)
    with gzip.open(folder/'frames.csv.gz','rt') as f:
        for z in csv.DictReader(f):
            out[c.key(z)].append(z)
    return out

def audit(folder):
    return c.occupancy.measure(*(folder/f for f in ('trials.csv','frames.csv.gz','response.csv')))

def val(r,k):
    return float(r[k]) if r[k] else np.nan

def quantile(rows,q):
    return round(float(np.percentile(rows,q)),3) if rows else ''

def compare(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    left, right = c.short(BASE), c.short(folder)
    dry, test = groups(BASE), groups(folder)
    occ0, occ1 = audit(BASE), audit(folder)
    old = c.read(FROZEN)
    a, b = c.read(BASE/'trials.csv'), c.read(folder/'trials.csv')
    hist = c.read(BASE/'manifest.csv')
    assert hist == c.read(folder/'manifest.csv') and len(hist)==82
    trials = []
    for x,y,z,u,v in zip(left,right,old,a,b,strict=True):
        key = c.key(y)
        assert all(c.key(t)==key for t in (x,z,u,v))
        assert x['pcm_sha256']==y['pcm_sha256']
        assert x['limit_c']==y['limit_c'] and x['end_n']==y['end_n']
        r={k:y[k] for k in ('id','family','band','mode','path','amp','limit_c','end_n','pcm_sha256')}
        r['changed'] = r['changed_controls'] = r['new_back5'] = r['new_over5'] = 0
        seq = []
        for p,q in zip(dry.pop(key),test.pop(key),strict=True):
            for k in p:
                if k not in ('warped_c','control_mapped_c','paired'):
                    assert p[k]==q[k], (key,k)
            r['changed'] += p['warped_c']!=q['warped_c']
            r['changed_controls'] += p['control_mapped_c']!=q['control_mapped_c']
            assert bool(p['warped_c'])==bool(q['warped_c'])
            # Only use the frozen reference for step and crossing comparisons.
            target=val(p,'expected_c')
            ctrl=val(p,'control_mapped_c')
            y0,y1=val(p,'warped_c'),val(q,'warped_c')
            if abs(ctrl)>50 or max(abs(y0-target),abs(y1-target))>50:
                ctrl=np.nan
            seq.append((val(p,'t_s'),y0-ctrl-target,y1-ctrl-target))
        t,l,h = np.asarray(seq).T
        r['new_over5'] = int(np.count_nonzero(((abs(l)<=5)&(abs(h)>5))[-y['end_n']:]))
        late = t >= END[key[-1]]
        s = np.sign(float(y['amp']))
        r['new_back5'] = int(np.any(late[:-1] & (abs(h[:-1])<=5) & (s*h[1:] < -5) &
                               (np.diff(s*h)<-5) & (np.diff(s*l)>=-5) & (abs(h[:-1])+.5<abs(l[:-1]))))
        for k in KEYS:
            assert (x[k]=='' and not z[k]) or float(x[k])==float(z[k]), (k,key)
            r[k+'_17'],r[k+'_1'],r[k+'_2'] = z[k+'_17'],x[k],y[k]
        for k in ADD:
            r[k+'_1'],r[k+'_2']=occ0[c.occupancy.key(u)][k],occ1[c.occupancy.key(v)][k]
        for k in POST:
            r[k+'_1'],r[k+'_2']=u[k],v[k]
        r['delay_ms'] = c.delta(x['settle_ms'],y['settle_ms'])
        trials.append(r)
    assert not dry and not test
    c.save(out/'paired.csv',trials)
    assert not sum(r['changed_controls'] for r in trials), 'Rescore using the frozen control'
    totals=[]
    for by in ('all','mode','family','band','path'):
        for value in (['all'] if by=='all' else sorted(set(r[by] for r in trials))):
            rows=[r for r in trials if by=='all' or r[by]==value]
            row=dict(by=by,value=value,n=len(rows),sources=len({r['id'] for r in rows}),
                     changed=sum(bool(r['changed']) for r in rows),changed_frames=sum(r['changed'] for r in rows),
                     new_back5=sum(r['new_back5'] for r in rows),new_over5=sum(r['new_over5'] for r in rows))
            for k in KEYS[:-2]+ADD+POST:
                a,b=np.array([(int(r[k+'_1']),int(r[k+'_2'])) for r in rows]).T
                if k in KEYS: row[k+'_17']=sum(int(r[k+'_17']) for r in rows)
                row[k+'_1'],row[k+'_2']=a.sum(),b.sum()
                row[k+'_up'],row[k+'_down']=sum(b>a),sum(b<a)
            shifts=[float(z['delay_ms']) for z in rows if z['delay_ms']!='']
            row.update(common=len(shifts),earlier=sum(s<0 for s in shifts),later=sum(s>0 for s in shifts),
                       shift_p50=quantile(shifts,50),shift_p90=quantile(shifts,90))
            totals.append(row)
    c.save(out/'summary.csv',totals)
    print(totals[0])

if __name__ == '__main__':
    compare(*map(Path,sys.argv[1:]))
