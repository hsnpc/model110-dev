"""Paired outcome diagnostics on the controlled motion archives."""
import argparse
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import sys

import numpy as np

from source import D, num, read, save
sys.path.insert(0,str(D/'tests/release18/controls'))
import occupancy

BASE = D/'validation/v0.1.0/motion'
PRE = D/'validation/v018/motion/v017'
SHORT = D/'validation/v017/motion'


def key(z):
    return z['id'],z['mode'],z['path']


def short(folder, prefix=''):
    trials,frames,response = [folder/(prefix+f) for f in ('trials.csv','frames.csv.gz','response.csv')]
    original = occupancy.measure(trials,frames,response)
    groups = defaultdict(list)
    with gzip.open(frames,'rt') as f:
        for r in csv.DictReader(f):
            groups[key(r)].append(r)
    out = []
    for t,r in zip(read(trials),read(response),strict=True):
        assert key(t)==key(r)
        a = original[occupancy.key(r)]
        late = groups.pop(key(t))[-a['samples']:]
        e = np.array([float(x['warped_c'])-float(x['control_mapped_c'])-float(x['expected_c'])
                      if int(x['paired']) else np.nan for x in late])
        tol = float(r['scaled_tolerance_c'])
        hit = abs(e)<=tol
        starts = np.flatnonzero(hit[2:]&hit[1:-1]&hit[:-2])
        assert bool(len(starts))==a['hit3']
        after = e[starts[0]+3:] if len(starts) else e[:0]
        miss = abs(after)>tol
        loss = int(np.any(miss[2:]&miss[1:-1]&miss[:-2]))
        row = {k:r[k] for k in ('id','family','band','mode','path')}
        row.update(amp=r['final_c'],limit_c=tol,hit3=a['hit3'],held=a['held'],held_1=a['held_1'],
                   held_5=a['held_5'],last3=a['last3'],later_loss=loss,end_paired=a['valid'],
                   settle_ms=r['scaled_settle_delay_ms'],end_n=a['samples'],end_ok=a['near'],
                   end_blank=sum(not x['warped_c'] for x in late),end_over5=a['late_over5'],
                   pcm_sha256=t['pcm_sha256'],max_c=num(np.nanmax(abs(e))) if a['valid'] else '')
        out.append(row)
    assert len(out)==738 and not groups
    return out


def long(folder):
    rows = []
    for r,v in zip(read(folder/'trials.csv'),read(folder/'inputs.csv'),strict=True):
        assert key(r)==key(v)
        if float(r['amp']):
            rows.append(dict(r,pcm_sha256=v['pcm_sha256'],band=v['band']))
    assert len(rows)==1980
    return rows


def delta(a,b):
    if a=='' or b=='':
        return ''
    return num(float(b)-float(a))


def trials(out,name,a,b):
    changes = []
    for x,y in zip(a,b,strict=True):
        assert key(x)==key(y) and x['pcm_sha256']==y['pcm_sha256']
        assert float(x['limit_c'])==float(y['limit_c']) and int(x['end_n'])==int(y['end_n'])
        r = {k:y[k] for k in ('id','family','band','mode','path','amp','limit_c')}
        for k in ('held','hit3','held_1','held_5','later_loss','last3','settle_ms','end_ok','end_paired',
                  'end_blank','end_over5','max_c','available','crossed','midpoint_ms','back5','jumps5','end_off',
                  'err_100','err_300','err_600'):
            if k in x:
                r[k+'_17'] = x[k]
                r[k] = y[k]
        r['arrival_delta_ms'] = delta(x['settle_ms'],y['settle_ms'])
        if 'midpoint_ms' in x:
            r['midpoint_delta_ms'] = delta(x['midpoint_ms'],y['midpoint_ms'])
        r['arrived_not_held'] = int(y['hit3'])-int(y['held'])
        r['gained'] = int(int(y['held'])>int(x['held']))
        r['lost'] = int(int(y['held'])<int(x['held']))
        r['hit_gain'] = int(int(y['hit3'])>int(x['hit3']))
        r['hit_loss'] = int(int(y['hit3'])<int(x['hit3']))
        r['loss_gain'] = int(int(y['later_loss'])>int(x['later_loss']))
        r['loss_cleared'] = int(int(y['later_loss'])<int(x['later_loss']))
        r['end_n'] = int(y['end_n'])
        changes.append(r)
    save(out/(name+'-paired.csv'),changes)
    return changes


def quantile(vals,q):
    return num(np.percentile(vals,q)) if vals else ''


def summary(panel,rows):
    groups = defaultdict(list)
    for r in rows:
        for group,name in [('all','all'),('family',r['family']),('mode',r['mode']),('path',r['path']),
                           ('band',r['band']),('direction','up' if float(r['amp'])>0 else 'down'),
                           ('size_c',str(abs(float(r['amp']))))]:
            groups[group,name].append(r)
    result = []
    for (group,name),part in sorted(groups.items()):
        row = dict(panel=panel,group=group,name=name,n=len(part),sources=len({x['id'] for x in part}))
        for k in ('hit3_17','hit3','held_17','held','held_1','held_5','gained','lost','hit_gain','hit_loss',
                  'arrived_not_held','last3','later_loss_17','later_loss','loss_gain','loss_cleared',
                  'end_n','end_paired','end_blank','end_ok','end_over5','available','crossed','back5','jumps5','end_off'):
            row[k] = sum(int(x[k]) for x in part) if k in part[0] else ''
        for k in ('settle_ms','arrival_delta_ms','midpoint_ms','midpoint_delta_ms','err_100','err_300','err_600'):
            vals = [float(r[k]) for r in part if r.get(k,'')!='']
            row[k+'_n'] = len(vals) if k in part[0] else ''
            if k.startswith('err'):
                vals = [abs(x) for x in vals]
                k = k+'_abs_c'
            row[k+'_p50'] = quantile(vals,50)
            row[k+'_p90'] = quantile(vals,90)
            if 'delta' in k:
                row[k+'_earlier'] = sum(x<0 for x in vals) if k in part[0] else ''
                row[k+'_later'] = sum(x>0 for x in vals) if k in part[0] else ''
                row[k+'_max'] = max(vals) if vals else ''
        result.append(row)
    return result


def phases(src,out,data):
    # Only replays with the full numerical output can yield a new phase table.
    if (src/'long/phase.csv').exists():
        entries = read(src/'long/phase.csv')
        save(out/'phase-input.csv',entries)
    else:
        entries = read(data/'phase-input.csv')
    labels = {r['id']:r['family'] for r in read(src/'long/panel.csv')}
    groups = defaultdict(list)
    assert len(entries)==2772*4
    for row in entries:
        if row['path'] in ('fixed','dry'):
            continue
        family = labels[row['id']]
        cohort = 'generated' if family=='Generated' else 'recorded'
        for group,level in [('all','all'),('family',family),('path',row['path']),('mode',row['mode'])]:
            groups[cohort,group,level,row['order']].append(row)
    result = []
    for (cohort,group,name,h),part in sorted(groups.items()):
        size = sum(int(x['pairs']) for x in part)
        result.append(dict(source=cohort,group=group,name=name,order=h,runs=len(part),
            active=sum(int(x['active']) for x in part),pairs=size,gt90deg=sum(int(x['gt90deg']) for x in part),
            mean_residual_deg=num(np.degrees(sum(float(x['error_rad']) for x in part)/size)) if size else ''))
    save(out/'phase.csv',result)


def main(args):
    args.out.mkdir(parents=True,exist_ok=True)
    if not args.candidate:
        assert gzip.decompress((BASE/'rec/frames.csv.gz').read_bytes())==gzip.decompress((args.replay/'rec/frames.csv.gz').read_bytes())
        for k in ['rec/trials.csv','rec/response.csv','long/inputs.csv','long/trials.csv']:
            assert read(BASE/k)==read(args.replay/k), k
    s = trials(args.out,'short',short(SHORT,'recorded-'),short(args.replay/'rec'))
    l = trials(args.out,'long',long(PRE),long(args.replay/'long'))
    res = summary('short',s)
    for name,gen in [('long',False),('generated',True)]:
        res.extend(summary(name,[x for x in l if (x['family']=='Generated')==gen]))
    save(args.out/'controlled.csv',res)
    for r in res:
        if r['group']=='all':
            print(r['panel'],r['n'],r['held_17'],r['held'],r['arrived_not_held'],r['later_loss'])
            if not args.candidate:
                assert (r['hit3'],r['held'])=={'short':(394,82),'long':(856,231),'generated':(531,340)}[r['panel']]
    if args.candidate and not (args.replay/'long/phase.csv').exists():
        raise ValueError('Candidate phase.csv is required')
    phases(args.replay,args.out,args.data)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay',type=Path,default=BASE)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--data',type=Path,default=D/'validation/v0.1.1-dev1/field')
    parser.add_argument('--candidate',action='store_true')
    main(parser.parse_args())
