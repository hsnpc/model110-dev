"""Compute paired response and beat checks. The principal scores are conditional on the supplied sources."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
from collections import defaultdict
import numpy as np

DEV = Path(__file__).resolve().parents[3]
FROZEN = DEV/'validation/v015/motion'
PRIOR = DEV/'validation/v009/motion'
OLD_PANELS = ('synthetic','beat-holdout','recorded','overlap')
EXTRA = ('composite','duets','shapes')
SIZES = dict(composite=864,duets=324,shapes=360)


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open('w',newline='') as f:
        sink = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        sink.writeheader()
        sink.writerows(rows)


def total(rows, key):
    return sum(int(r[key]) for r in rows)


def stat(rows, key, pct=50):
    values = [float(r[key]) for r in rows if r[key]]
    return round(float(np.percentile(values,pct)),3) if values else ''


def valleys(folder, panel):
    source = {r['id']:r for r in read(FROZEN/panel/'trials.csv')}
    physical = panel=='beat-holdout'
    if physical:
        bounds = {r['id']:[float(r[k]) for k in ['physical_low_c','physical_high_c']]
                  for r in read(FROZEN/panel/'physical_bounds.csv')}
    grouped = defaultdict(list)
    with gzip.open(folder/'frames.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            src = source[r['id']]
            if float(r['ms'])<650 or float(r['min_partial_envelope'])>.2 or src['motion']!='still':
                continue
            if not physical and int(src['ambiguous_reference']):
                continue
            value = float(r['measured_c']) if r['measured_c'] else np.nan
            if physical:
                lo,hi = bounds[r['id']]
                err = max(lo-value,value-hi,0.)
            else:
                err = abs(value-float(r['reference_c']))
            grouped[src['mode']].append(err)
    result = {}
    for mode, values in grouped.items():
        x = np.asarray(values)
        result[mode] = dict(frames=len(x),missing=int(np.isnan(x).sum()),
                            over_half=int(sum(x>.5)),over1=int(sum(x>1)),over5=int(sum(x>5)),
                            max_error_c=round(float(np.nanmax(x)),6))
    return result


def replay_check(root,out,tag):
    old = json.loads((FROZEN/'summary.json').read_text())
    metrics = {}
    for panel in OLD_PANELS:
        src = root/panel
        base = FROZEN/panel if panel=='recorded' else PRIOR/(panel+'009')
        if panel in ('synthetic','beat-holdout'):
            assert read(src/'plan.csv')==read(base/'plan.csv')
        if panel=='recorded':
            keys = ('id','mode','path','pcm_sha256')
            for a,b in zip(read(src/'trials.csv'),read(base/'trials.csv'),strict=True):
                assert all(a[k]==b[k] for k in keys)
        with gzip.open(src/'frames.csv.gz','rb') as f:
            raw=f.read()
        sha = hashlib.sha256(raw).hexdigest()
        frames = raw.count(b'\n')-1
        assert frames==old[panel]['trace']['frames']
        same = sha==old[panel]['trace']['sha256']
        assert same or tag=='v016'
        if not same:
            shutil.copyfile(src/'frames.csv.gz',out/(panel+'-frames.csv.gz'))
        metrics[panel] = dict(frames=frames,sha256=sha,equal_archive=same)
        if panel in ('synthetic','beat-holdout'):
            metrics[panel]['valleys'] = valleys(src,panel)
    summary = read(root/'recorded/response-summary.csv')[0]
    assert summary['group']=='all'
    metrics['recorded']['response'] = summary
    metrics['overlap']['successors'] = total(read(root/'overlap/trials.csv'),'successor_acquired')
    metrics['legacy_core'] = json.loads((root/'synthetic/run.json').read_text())['core_sha256']
    for panel in EXTRA:
        data = root/panel
        meta = json.loads((data/'identity.json').read_text())
        assert meta['core']==metrics['legacy_core']
        metrics[panel]=meta
        for k in ('hops.csv.gz','trials.csv'):
            shutil.copyfile(data/k,out/(panel+'-'+k))
    for k in ('response.csv','response-summary.csv','trials.csv'):
        shutil.copyfile(root/'recorded'/k,out/('recorded-'+k))
    return metrics


def summarize(panel,rows):
    groups = defaultdict(list)
    for row in rows:
        path = row['path']
        if panel=='composite':
            label = path if path in ('dry','fixed') else 'moving'
        else:
            label = path if panel=='duets' else ('still' if path=='rest' else 'moving')
        for group,key in [('all','all'),('mode',row['mode']),('path',path)]:
            groups[(label,group,key)].append(row)
        if panel=='shapes':
            groups[(label,'vib',row['vib'])].append(row)
        if panel=='composite':
            for group in ('family','reference','band'):
                groups[(label,group,row[group])].append(row)
    summary = []
    for (label,group,key),part in sorted(groups.items()):
        cols = ['post_frames','off','octave','blank','valid_pairs','valley_frames','valley_paired',
                'valley_off','valley_blank','valley_over5_vs_dry'] if panel=='composite' else [
                    'held_upper','opening_eligible','inside_late','upper_late','late_n','late_outside',
                    'late_blank','valley_n','valley_outside','valley_blank']
        if panel=='shapes':
            cols = ['late_n','unavailable','late_over5','blank','wrong','settled']
        item = dict(scene=label,group=group,level=key,n=len(part),**{k:total(part,k) for k in cols})
        target = [r for r in part if r['cross_ms']]
        item.update(cross=len(target),early=sum(float(r['cross_ms'])<0 for r in target),
                    p50_ms=stat(target,'cross_ms'),p90_ms=stat(target,'cross_ms',90))
        if panel=='composite':
            item['settled']=sum(bool(r['settle_ms']) for r in part)
        if panel=='shapes':
            item['pause_n'] = sum(r['paused_on_target']!='' for r in part)
            item['pause_ok'] = sum(r['paused_on_target']=='1' for r in part)
        summary.append(item)
    return summary


def paired(dest,panel,write=True):
    base,cand = (read(dest/tag/(panel+'-trials.csv')) for tag in ('v015','v016'))
    records = []
    changed = []
    keys = ['id','path','mode','reference','off_c','sr','change_c','pcm_sha256'] if panel=='composite' else [
            'job','mode','path','midi','rate','ref','offset_c','move_c','pcm_sha256']
    if panel=='shapes':
        keys = ['job','mode','path','midi','rate','reference','direction','vib','pcm_sha256']
    for x,y in zip(base,cand,strict=True):
        assert all(x[k]==y[k] for k in keys)
        eq = x['stream_sha256']==y['stream_sha256']
        assert not eq or (x==y) or panel=="composite"
        if x!=y:
            changed.append({**{k:x[k] for k in keys},**{k+'_'+tag:r[k] for r,tag in ((x,'15'),(y,'16'))
                                                       for k in x if k not in keys}})
        records.append((x,y))
    if changed and write:
        save(dest/(panel+'-changed.csv'),changed)
    summary = dict(streams=len(records),changed=sum(a["stream_sha256"]!=b["stream_sha256"] for a,b in records),changed_rows=len(changed))
    for col in (('cross_ms','settle_ms') if panel=='composite' else ('cross_ms',)):
        summary[col] = dict(gain=sum(bool(b[col]) and not a[col] for a,b in records),
                            loss=sum(bool(a[col]) and not b[col] for a,b in records),
                            slower=sum(float(b[col])>float(a[col]) for a,b in records if b[col] and a[col]),
                            faster=sum(float(b[col])<float(a[col]) for a,b in records if b[col] and a[col]))
    return summary


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scratch',type=Path,required=True)
    p.add_argument('--tag',choices=['v015','v016'],required=True)
    p.add_argument('--out',type=Path,required=True)
    a = p.parse_args()
    out = a.out/a.tag
    out.mkdir(parents=True,exist_ok=True)
    metrics = replay_check(a.scratch,out,a.tag)
    for panel in EXTRA:
        rows = read(out/(panel+'-trials.csv'))
        assert len(rows)==SIZES[panel]
        table = summarize(panel,rows)
        save(out/(panel+'-summary.csv'),table)
        metrics[panel]['summary'] = [r for r in table if r['group']=='all']
        if a.tag=='v016':
            metrics[panel]['paired']=paired(a.out,panel)
    (out/'summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(metrics,indent=2))
