#!/usr/bin/env python3
"""Recompute the release 13 protection report from numerical archives alone."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
R11 = DEV/'tests/release11'
V11 = DEV/'validation/v011'
V12 = DEV/'validation/v012'
OLD = V12/'protection'


def load(script):
    spec = importlib.util.spec_from_file_location(script.parent.name + '_' + script.stem, script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(condition, detail):
    if not condition:
        raise ValueError(str(detail))


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


legacy = load(R11/'protection/report.py')
read, rows = legacy.read, legacy.rows


def versions(value):
    """Update inherited report headings after verifying equivalent motion references."""
    if isinstance(value, dict):
        return {k.replace('v011', 'v013').replace('v010', 'v012'):versions(v)
                for k,v in value.items()}
    return value


def matched(old, new, key):
    pairs = [(x[key], y[key]) for x,y in zip(old, new, strict=True)]
    delta = [round(float(y)-float(x), 6) for x,y in pairs if x and y]
    return dict(gained=sum(not x and bool(y) for x,y in pairs),
                lost=sum(bool(x) and not y for x,y in pairs), matched=len(delta),
                median_delta_ms=median(delta) if delta else None,
                largest_delay_ms=max([0, *delta]), later_by_over_one_hop=sum(d>24 for d in delta),
                earlier_by_over_one_hop=sum(d< -24 for d in delta))


def verify_reference():
    """The frozen v012 motion traces reuse earlier CSVs. Never assume this for field data."""
    frozen = read(OLD/'motion/summary.json')
    run = read(OLD/'run.json')
    check((frozen['core_sha256'], frozen['play_sha256']) == (run['v012_core'], run['v012_play']), 'v012')
    for name, info in frozen['motion'].items():
        base = legacy.M9/(name+'009')
        check(info['identical_frame_csv'], name)
        legacy.check_trace(base/'frames.csv.gz', info)
        if name in ('synthetic','beat-holdout'):
            for key in ('trials.csv','rings.csv'):
                check(sha(base/key) == sha(OLD/'motion'/name/key), key)
    response = 'motion/recorded/response-summary.csv'
    check(sha(legacy.V10/response) == sha(OLD/response), response)


def motion(root, run):
    verify_reference()
    detail = read(root/'summary.json')
    check((detail['core_sha256'], detail['play_sha256']) == (run['v013_core'],run['v013_play']), root)
    for name in ('synthetic','beat-holdout','overlap'):
        check(read(root/name/'run.json')['core_sha256'] == run['v013_core'], name)
    check(read(root/'recorded/run.json')['play_sha256'] == run['v013_play'], 'recorded')
    result = versions(legacy.motion(root))
    for name, fields in [('synthetic', ('midpoint_delay_ms','settle1c_ms')),
                         ('recorded', ('three_frame_midpoint_delay_ms','scaled_settle_delay_ms'))]:
        filename = 'response.csv' if name == 'recorded' else 'trials.csv'
        a = rows(legacy.M9/(name+'009')/filename)
        b = rows(root/name/filename)
        keys = ['id','mode','path'] if name == 'recorded' else ['id']
        for x,y in zip(a,b,strict=True):
            check(all(x[k]==y[k] for k in keys), x['id'])
        result[name]['paired_delays'] = {k:matched(a,b,k) for k in fields}
    result['recorded']['frame_changes'] = read(root/'recorded/frame-integrity.json')
    for mode, data in result['earlier_fields'].items():
        d = root/'field'/mode
        anchors = rows(d/'events.csv')
        data['onsets'] = matched([{'ms':r['baseline_first_ms']} for r in anchors],
                                  [{'ms':r['candidate_first_ms']} for r in anchors], 'ms')
        data['valley_frames_88'] = {r['stream']:int(r['valley_active_n'])
                                     for r in rows(d/'beat-candidate.csv')
                                     if r['stream'] in ('baseline','candidate') and r['band']=='mono'}
    return result


def summary(out):
    run = read(out/'run.json')
    for key in ('v012_core','v012_play','driver'):
        check(run[key] == read(OLD/'run.json')[key], key)
    panels = run['panels']
    result = {}
    if 'motion' in panels:
        result['motion'] = motion(out/'motion', run)
    if 'field89' in panels:
        d = out/'field89'
        metadata, = rows(d/'capture.csv')
        check((metadata['core_sha256'], metadata['driver_sha256']) ==
              (run['v013_core'], run['driver']), 'clip 89')
        result['field89'] = {r['mode']:{k:int(v) for k,v in r.items() if k not in ('mode','role')}
                             for r in rows(d/'roles.csv') if r['role']=='all'}
        result['one_third_89'] = {r['mode']:[int(r[k]) for k in ('old_near','new_near','n')]
                                 for r in rows(d/'paired.csv') if r['window']=='one_third'}
    for name in ('beat3','output'):
        if name in panels:
            result[name] = read(out/name/'comparison.json')
    if 'transitions' in panels:
        result['transitions'] = read(out/'transitions/paired.json')
    if 'treble' in panels:
        result['treble'] = {r['control']:{k:int(v) for k,v in r.items() if k!='control' and v!=''}
                            for r in rows(out/'treble/summary.csv')}
    if 'thirds' in panels:
        for label in ('main','holdout'):
            sub = Path('thirds')/label
            info = read(out/sub/'identity.json')
            check(info['play_sha256'] == run['v013_play'], label)
            check(info['pcm_manifest_sha256'] == read(OLD/sub/'identity.json')['pcm_manifest_sha256'], label)
            a,b = [rows(d/sub/'trials.csv') for d in (OLD,out)]
            group = legacy.by_group(a,b,'expected','output_sha256',
                                    'hit late_hit correct_frames wrong_frames missing_frames')
            result['thirds_'+label] = versions(group)
    if 'bass' in panels:
        for label, prefix in [('bass',''),('bass_entry','entry-')]:
            def generated(d, tag):
                return [r for r in rows(d/'bass'/(prefix+tag+'.csv')) if r['scene']!='field89']
            a,b = generated(OLD,'v012'), generated(out,'v013')
            result[label] = versions(legacy.by_group(a,b,'target','digest','acquired correct wrong missing'))
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results', type=Path)
    print(json.dumps(summary(p.parse_args().results), indent=2))
