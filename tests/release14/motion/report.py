#!/usr/bin/env python3
"""Recompute the release 14 protection report from numerical archives alone."""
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
V13 = DEV/'validation/v013'
V12 = DEV/'validation/v012'
OLD = V13/'protection'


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
        return {k.replace('v011', 'v014').replace('v010', 'v013'):versions(v)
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
    """Only synthetic, beat and overlap traces reproduce the original compressed streams."""
    frozen = read(OLD/'motion/summary.json')
    run = read(OLD/'run.json')
    check((frozen['core_sha256'], frozen['play_sha256']) == (run['v013_core'], run['v013_play']), 'v013')
    for name, info in frozen['motion'].items():
        base = legacy.M9/(name+'009')
        if name == 'recorded':
            legacy.check_trace(OLD/'motion/recorded/frames.csv.gz', info)
            recorded = rows(HERE/'v013-recorded-trials.csv')
            paired = rows(OLD/'motion/recorded/paired-trials.csv')
            for before, confirmed in zip(recorded, paired, strict=True):
                for key in ('id','mode','path','sr','post_frames','late_frames'):
                    check(before[key] == confirmed[key], (key,before['id']))
                for key in ('post_missing','post_wrong','post_octave','post_double_octave',
                            'post_valid_pairs','late_pairs','settled_1c','midpoint_delay_ms','late_error_median_c'):
                    check(before[key] == confirmed[key+'_new'], (key,before['id']))
            continue
        check(info['identical_frame_csv'], name)
        legacy.check_trace(base/'frames.csv.gz', info)
        if name in ('synthetic','beat-holdout'):
            for key in ('trials.csv','rings.csv'):
                check(sha(base/key) == sha(OLD/'motion'/name/key), key)
    check(sha(HERE/'v013-recorded-trials.csv') ==
          'f6c6ec40297e047227eba93799d6a1188d4eb5ccc87a14bcecec9cd22c81035e', 'archived trials')


def motion(root, run):
    verify_reference()
    detail = read(root/'summary.json')
    check((detail['core_sha256'], detail['play_sha256']) == (run['v014_core'],run['v014_play']), root)
    for name in ('synthetic','beat-holdout','overlap'):
        check(read(root/name/'run.json')['core_sha256'] == run['v014_core'], name)
    check(read(root/'recorded/run.json')['play_sha256'] == run['v014_play'], 'recorded')
    result = dict(traces=detail['motion'])
    for name in ('synthetic','beat-holdout'):
        result[name] = versions(legacy.controlled(root/name,name,detail['motion'][name]))
    for name in ('overlap','recorded'):
        trace = detail['motion'][name]
        baseline = OLD/'motion/recorded' if name == 'recorded' else legacy.M9/'overlap009'
        path = baseline if trace['identical_frame_csv'] else root/name
        legacy.check_trace(path/'frames.csv.gz', trace)
    overlap = rows(root/'overlap/paired.csv')
    recorded = rows(root/'recorded/paired-summary.csv')[0]
    result.update(overlap={},recorded={},earlier_fields={})
    for suffix, version, folder in [('old','v013',OLD/'motion'),('new','v014',root)]:
        result['overlap'][version] = {k:sum(int(r[k+'_'+suffix]) for r in overlap) for k in
                                     ('successor_acquired','missing_frames','ghost_frames','late_new_frames')}
        counts = {k:int(recorded[k+'_'+suffix]) for k in
                  ('post_missing','post_wrong','post_octave','post_valid_pairs','settled_1c')}
        response = rows(folder/'recorded/response-summary.csv')[0]
        counts.update({k:float(response[k]) for k in
                       ('scaled_settled','scaled_settle_p50_ms','midpoint_3_frames','midpoint_3_p50_ms','midpoint_3_p90_ms')})
        result['recorded'][version] = counts
    for mode in legacy.MODES:
        d = root/'field'/mode
        data = detail['field'][mode].copy()
        events = rows(d/'events.csv')
        for prefix in ('baseline','candidate'):
            data[prefix+'_events'] = legacy.totals(events, f'{prefix}_near {prefix}_mismatch {prefix}_missing')
        for key in ('hit','first_ms','near','mismatch','missing'):
            data[key+'_changes'] = sum(r['baseline_'+key]!=r['candidate_'+key] for r in events)
        data['guitar_crossing_changes'] = sum(r['baseline_crossing_s']!=r['candidate_crossing_s']
                                              for r in rows(d/'guitar-crossings.csv'))
        data['ramp_sample_changes'] = sum(r['baseline_hz']!=r['candidate_hz'] for r in rows(d/'ramps.csv'))
        data['beat_valley_peak_c'] = {r['stream']:float(r['valley_peak_excursion_c'])
                                       for r in rows(d/'beat-candidate.csv')
                                       if r['stream'] in ('baseline','candidate') and r['band']=='mono'}
        steps = rows(d/'fine-steps.csv')
        data['fine_steps_88'] = {}
        for label in ('baseline','candidate'):
            scored = [r for r in steps if r['stream']==label and int(r['step'])!=0]
            data['fine_steps_88'][label] = dict(
                delays_ms=[int(float(r['midpoint_delay_ms'])) if r['midpoint_delay_ms'] else None for r in scored],
                errors_c=[float(r['abs_change_error_c']) if r['abs_change_error_c'] else None for r in scored],
                missing_frames=sum(int(r['missing']) for r in scored))
        result['earlier_fields'][mode] = data
    for name, fields in [('synthetic', ('midpoint_delay_ms','settle1c_ms')),
                         ('recorded', ('three_frame_midpoint_delay_ms','scaled_settle_delay_ms'))]:
        filename = 'response.csv' if name == 'recorded' else 'trials.csv'
        a = rows(OLD/'motion'/name/filename)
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
    for key in ('v013_core','v013_play','driver'):
        check(run[key] == read(OLD/'run.json')[key], key)
    panels = run['panels']
    result = {}
    if 'motion' in panels:
        result['motion'] = motion(out/'motion', run)
    if 'field89' in panels:
        d = out/'field89'
        metadata, = rows(d/'capture.csv')
        check((metadata['core_sha256'], metadata['driver_sha256']) ==
              (run['v014_core'], run['driver']), 'clip 89')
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
            check(info['play_sha256'] == run['v014_play'], label)
            check(info['pcm_manifest_sha256'] == read(OLD/sub/'identity.json')['pcm_manifest_sha256'], label)
            a,b = [rows(d/sub/'trials.csv') for d in (OLD,out)]
            group = legacy.by_group(a,b,'expected','output_sha256',
                                    'hit late_hit correct_frames wrong_frames missing_frames')
            result['thirds_'+label] = versions(group)
    if 'bass' in panels:
        for label, prefix in [('bass',''),('bass_entry','entry-')]:
            def generated(d, tag):
                return [r for r in rows(d/'bass'/(prefix+tag+'.csv')) if r['scene']!='field89']
            a,b = generated(OLD,'v013'), generated(out,'v014')
            result[label] = versions(legacy.by_group(a,b,'target','digest','acquired correct wrong missing'))
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results', type=Path)
    print(json.dumps(summary(p.parse_args().results), indent=2))
