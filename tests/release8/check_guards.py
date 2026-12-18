#!/usr/bin/env python3
"""Summarize v0.0.7 and v0.0.8 guards, retaining per-case changes for review."""
import argparse
import csv
import json
from pathlib import Path

from guards import BASE, rows

# The first k fields of each original CSV encode its trial identity.
PANELS = {
    'host/trials': (5, 315),
    'host/frames': (6, 6439),
    'host/limits': (5, 24),
    'host/transitions': (5, 36),
    'live-reference': (5, 8),
    'dynamics/trials': (6, 288),
    'dynamics/phase': (6, 108),
    'dynamics/gaps': (4, 22),
    'dynamics/recorded': (5, 56)
}


def write(path, fields, data):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)


def changes(out):
    totals = {}
    details = []
    for name, (size, n) in PANELS.items():
        def index(root):
            records = rows(root / (name + '.csv'))
            indexed = {tuple(r.values())[:size]:r for r in records}
            if len(records) != n or len(indexed) != n:
                raise RuntimeError('Unexpected record count in ' + name)
            return indexed
        before, after = index(BASE), index(out)
        if before.keys() != after.keys():
            raise ValueError('Trial identities differ in ' + name)
        totals[name] = dict(trials=n, changed=0)
        for key, b in before.items():
            a = after[key]
            if b.keys() != a.keys():
                raise ValueError('Columns differ in ' + name)
            totals[name]['changed'] += int(a != b)
            for field in a:
                if a[field] != b[field]:
                    details.append(dict(panel=name, trial='|'.join(key), field=field,
                                        v007=b[field], v008=a[field]))
    write(out / 'guard-changes.csv', ['panel','trial','field','v007','v008'], details)
    return totals


def summarize(root):
    daily = rows(root / 'host/trials.csv')
    host = root / 'host'
    live = rows(root / 'live-reference.csv')
    obs = [r for r in daily if r['status'] == 'OBS']
    suites = json.loads((host / 'suites/results.json').read_text())
    timing = [line for r in suites['suites'] for line in r['lines']
              if 'Single-Core CPU Occupancy' in line and line.startswith(('[PASS]', '[FAIL]'))]
    if (len(timing) != 1 or suites['suites_total'] != 20 or
        suites['active_checks_passed'] + suites['checks_failed'] != 250 or
        not suites['guarded_cutoff'] or len(obs) != 56):
        raise ValueError('Unexpected host suite layout')
    transitions = rows(host / 'transitions.csv')
    # The transition executable also checks for a return to the old note.
    # Retain its exit result along with the acquisition metrics.
    logs = (host / 'run.log').read_text()
    gaps = rows(root / 'dynamics/gaps.csv')
    dynamic = rows(root / 'dynamics/summary.csv')
    recorded = rows(root / 'dynamics/recorded.csv')
    summary = {
        'core_sha256':suites['core_lib_sha256'],
        'daily_passed':sum(r['status']=='PASS' for r in daily),
        'daily_failed':sum(r['status']=='FAIL' for r in daily),
        'observations':len(obs),
        'observation_wrong_frames':sum(int(r['wrong']) for r in obs),
        'observation_missing_frames':sum(int(r['missing']) for r in obs),
        'transition_guard_passed':'PASS 36 treble transitions' in logs,
        'transition_trials':len(transitions),
        'transition_first_ms_max':max(float(r['firstMs']) for r in transitions),
        'range_and_poly_passed':sum(r['status']=='PASS' for r in rows(host / 'limits.csv')),
        'live_reference_passed':sum(r['status']=='PASS' for r in live),
        'live_out_of_grid':sum(int(r['during_outside_grid']) for r in live),
        'live_wrong_after_restore':sum(int(r['after_wrong']) for r in live),
        'portable_jni_passed':suites['jni_portable']['passed'],
        'functional_passed':suites['active_checks_passed'] - int(timing[0].startswith('[PASS]')),
        'functional_failed':suites['checks_failed'] - int(timing[0].startswith('[FAIL]')),
        'timing':timing[0],
        'private_checks_skipped':suites['optional_fixture_checks_skipped'],
        'gaps_missing':sum(int(r['missing']) for r in gaps),
        'gaps_wrong':sum(int(r['wrong']) for r in gaps)
    }
    for mode in ('standard','strong'):
        panel = {r['group']:r for r in dynamic
                 if r['sr']=='48000' and r['ref']=='440' and r['mode']==mode}
        fields = ('trials','acquired','frames','continuous','missing','wrong','settled',
                  'median_settled_ms','median_phase_p95_abs_rad')
        motion = {k:float(panel['all'][k]) if k.startswith('median') else int(panel['all'][k])
                  for k in fields}
        motion['recorded_pairs_complete'] = sum(r['mode']==mode and r['late_valid_pairs']==r['late_n']
                                                for r in recorded)
        for scene in ('clear','decay','valley','strings'):
            lag = panel[scene+'/fine']['median_midpoint_delay_ms']
            motion[scene+'_fine_delay_ms'] = float(lag) if lag else None
            motion[scene+'_still_peak_c'] = round(float(panel[scene+'/still']['peak_abs_c']),6)
        summary[mode] = motion
    return summary


def main(out):
    if out.resolve() == BASE.resolve():
        raise ValueError('Choose a separate output directory')
    counts = changes(out)
    old, current = summarize(BASE), summarize(out)
    archive = current['core_sha256']
    edge = json.loads((out / 'edges/run.json').read_text())
    dynamic = json.loads((out / 'dynamics/run.json').read_text())
    if archive != edge['builds']['v008']['archive'] or archive != dynamic['core_archive_sha256']:
        raise ValueError('Core archives do not match across stages')
    report = dict(v007=old, v008=current, paired=counts)
    (out / 'guard-summary.json').write_text(json.dumps(report,indent=2) + '\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    main(parser.parse_args().out)
