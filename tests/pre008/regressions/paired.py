#!/usr/bin/env python3
"""Reconstruct paired MONO failure runs from archived direct-input publication frames."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from itertools import groupby, zip_longest
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
DEFAULT_DEV = (HERE.parents[3] if HERE.parents[1].name == "tests" else HERE.parents[1]) / 'InstrumentTuner110_Dev'
MODES = ('standard','strong')
OCT = 'duDU'
WRONG = OCT + 'x'
VERS = ('v006','v007')


def read(path):
    with path.open(encoding='utf-8', newline='') as fp:
        return list(csv.DictReader(fp))


def write(path, rows):
    if not rows:
        raise ValueError('No records to write')
    with path.open('w', encoding='utf-8', newline='') as fp:
        writer = csv.DictWriter(fp, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def index(path, cols):
    rows = read(path)
    mapping = {tuple(r[k] for k in cols): r for r in rows}
    if len(rows) != len(mapping):
        raise ValueError('Duplicate trial in ' + str(path))
    return mapping


def stream(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as fp:
        for k, group in groupby(csv.DictReader(fp), lambda r:(r['case'],r['mode'])):
            yield k, list(group)


def longest(text, alphabet, same=False):
    count = best = 0
    previous = ''
    for char in text:
        if char not in alphabet:
            count = 0
        elif same and char != previous:
            count = 1
        else:
            count += 1
        best = max(best, count)
        previous = char
    return best


def stats(track):
    # A stable acquisition or a run of errors does not exclude the other.
    m = dict(stable=int('+++' in track), no_output=int(set(track)=={'-'}),
             all_correct=int(set(track)=={'+'}), monitored_frames=len(track))
    m['correct_frames'] = track.count('+')
    m['missing_frames'] = track.count('-')
    for name, alphabet in [('wrong', WRONG), ('octave', OCT)]:
        hits = sum(c in alphabet for c in track)
        run = longest(track, alphabet)
        m[name + '_frames'] = hits
        m[name + '_any'] = int(hits>0)
        m[name + '_one_total'] = int(hits==1)
        m[name + '_multiple_isolated'] = int(hits>=2 and run==1)
        m[name + '_longest_two'] = int(run==2)
        m[name + '_persistent'] = int(run>=3)
        assert sum(m[name+'_'+s] for s in ('one_total','multiple_isolated','longest_two','persistent')) == int(hits>0)
    m['octave_same_persistent'] = int(longest(track, OCT, True)>=3)
    return m


def extract(row, frames):
    track = ''.join(f['status'] for f in frames)
    times = tuple(float(f['ms']) for f in frames)
    assert track == row['track'] and set(track)<=set('+-'+WRONG)
    assert all(0<=t<500 for t in times) and all(a<b for a,b in zip(times,times[1:]))
    start = next(i for i,t in enumerate(times) if t>=200)
    late = track[start:]
    assert len(late) == int(row['late_frames'])
    full = stats(track)
    end = stats(late)
    for field, key in [('stable','stable'),('no_output','no_output'),('wrong_any','any_wrong'),('octave_any','octave')]:
        assert full[field] == int(row[key]), (row['case'], field)
    assert end['all_correct'] == int(row['late_full'])
    hz = [float(f['hz']) for f in frames]
    target = float(row['aim_hz'])
    assert all(math.isfinite(x) and (x>0)==(mark!='-') for x,mark in zip(hz,track))
    # Use just the longest contiguous run of WRONG frames. Split an exact tie by earliest start.
    start_bad = end_bad = last_good = 0
    for i, mark in enumerate(track):
        if mark in WRONG:
            if i+1-last_good > end_bad-start_bad:
                start_bad,end_bad = last_good,i+1
        else:
            last_good=i+1
    ratios = [x/target for x in hz[start_bad:end_bad]]
    extra = dict(track=track, late_track=late, wrong_run=end_bad-start_bad,
                 octave_run=longest(track,OCT), same_octave_run=longest(track,OCT,True),
                 late_wrong_run=longest(late,WRONG), late_octave_run=longest(late,OCT),
                 wrong_start_ms=times[start_bad] if ratios else '',
                 wrong_last_ms=times[end_bad-1] if ratios else '',
                 wrong_min_ratio=round(min(ratios),4) if ratios else '',
                 wrong_median_ratio=round(median(ratios),4) if ratios else '',
                 wrong_max_ratio=round(max(ratios),4) if ratios else '')
    return times, full, end, extra


def measure(dev):
    paths = [dev/'validation/range', dev/'validation/v007/range']
    catalogs = [index(d/'catalog.csv',['id']) for d in paths]
    assert catalogs[0] == catalogs[1]
    catalog = catalogs[0]
    trials = [index(d/'native/trials.csv',['case','mode']) for d in paths]
    assert trials[0].keys() == trials[1].keys()
    assert len(catalog)==3247 and len(trials[0])==6494
    counts = defaultdict(Counter)
    seen = set()
    nframes = 0
    paired = []
    for a,b in zip_longest(*(stream(d/'native/frames.csv.gz') for d in paths)):
        if not a or not b or a[0]!=b[0] or a[0] in seen:
            raise ValueError('Mismatched frame groups')
        key = a[0]
        seen.add(key)
        left,right = [m[key] for m in trials]
        for col in 'case id mode rate a4 lock delay_ms level_db suite aim_hz ratio_c shift'.split():
            assert left[col]==right[col]
        assert left['suite']=='native' and left['rate']=='48000' and float(left['a4'])==440.
        meta = catalog[left['id'],]
        t0,m0,l0,e0 = extract(left,a[1])
        t1,m1,l1,e1 = extract(right,b[1])
        assert t0==t1
        nframes+=len(t0)
        if meta['review']:
            continue
        mode=left['mode']
        for window, pre, post in [('full',m0,m1),('late',l0,l1)]:
            counts[mode,window,'trials']['n']+=1
            for k,x in pre.items():
                y=post[k]
                c=counts[mode,window,k]
                c['v006']+=x
                c['v007']+=y
                if not k.endswith('_frames'):
                    c['added']+=int(y>x)
                    c['removed']+=int(y<x)
        reasons=[]
        if m0['stable']>m1['stable']:reasons.append('lost_acquisition')
        if l0['wrong_persistent']<l1['wrong_persistent']:reasons.append('new_late_wrong_run')
        if m0['octave_persistent']<m1['octave_persistent']:reasons.append('new_octave_run')
        if m0['octave_same_persistent']<m1['octave_same_persistent']:reasons.append('new_same_octave_run')
        if m0['wrong_persistent']<m1['wrong_persistent']:reasons.append('new_wrong_run')
        info = dict(case=left['case'],id=left['id'],mode=mode,source=meta['source'],
                    family=meta['family'],instrument=meta['instrument'],note=meta['note'],
                    midi=meta['midi'],dynamic=meta['dynamic'],aim_hz=left['aim_hz'],
                    nominal_line_db=meta['line_db_relative'],nominal_delta_c=meta['ref_delta_c'])
        flags = dict(p0='|'.join(reasons),gain=int(m1['stable']>m0['stable']),
                     clean_gain=int(m1['stable']>m0['stable'] and not m1['wrong_any']),
                     continuous_gain=int(l1['all_correct']>l0['all_correct']),
                     retained_clean=int(all(int(r['clean']) and int(r['late_full']) for r in (left,right))))
        for name, data, row in zip(VERS,(e0,e1),(left,right)):
            info.update({name+'_'+k:row[k] for k in 'stable no_output late_full first_hit_ms'.split()})
            info.update({name+'_'+k:v for k,v in data.items()})
        paired.append(dict(**flags,**info))
    assert seen == set(trials[0]) and len(paired)==6382 and nframes==136274
    summary = []
    for (mode,w,k),c in sorted(counts.items()):
        if k=='trials':continue
        n=counts[mode,w,'trials']['n']
        assert n==3191
        qty=k.endswith('_frames')
        if not qty:assert c['added']-c['removed']==c['v007']-c['v006']
        summary.append(dict(mode=mode,window=w,unit='frames' if qty else 'trials',metric=k,
                            total_trials=n,v006=c['v006'],v007=c['v007'],delta=c['v007']-c['v006'],
                            added='' if qty else c['added'],removed='' if qty else c['removed']))
    return summary, paired


def pair_controls(rows):
    risks=[r for r in rows if r['p0']]
    controls=[r for r in rows if not r['p0'] and (r['clean_gain'] or r['retained_clean'])]
    used=set()
    def distance(a,b):
        cls=0 if a['instrument']==b['instrument'] else (1 if a['family']==b['family'] else 2)
        return (cls, -b['clean_gain'], abs(int(a['midi'])-int(b['midi'])), b['case'])
    out=[]
    for r in risks:
        pool=[c for c in controls if c['mode']==r['mode'] and c['id']!=r['id']]
        c=min(pool,key=lambda c:distance(r,c))
        used.add((c['id'],c['mode']))
        out.append(dict(**r,control_case=c['case'],control_mode=c['mode'],
                        match=['instrument','family','other'][distance(r,c)[0]],
                        control_role='clean_gain' if c['clean_gain'] else 'retained_clean',
                        control_note=c['note'],control_instrument=c['instrument'],
                        control_v006_track=c['v006_track'],control_v007_track=c['v007_track']))
    out.sort(key=lambda r:(r['mode'], 'lost_acquisition' not in r['p0'], -r['v007_late_wrong_run'],r['case']))
    keep=[r for r in rows if r['gain'] or (r['id'],r['mode']) in used]
    return out,keep


def report(summary, risks, controls):
    entries = {(r['mode'],r['window'],r['metric']):r for r in summary}
    keys={(r['id'],r['mode']) for r in risks+controls}
    overlap=len(risks)+len(controls)-len(keys)
    lines = ['# Where the v0.0.7 MONO score hides sustained errors', '',
             'The counts compare v0.0.6 → v0.0.7 on the same 3,191 screened recordings per mode at 48 kHz and A4 = 440 Hz. Both versions contain 136,274 published frames across all 3,247 clips and both modes. The comparison verifies identical trial keys, frame timestamps, complete status strings and original event flags before applying the same 56 exclusions.', '',
             '## Native input scorecard', '',
             '| Event | Standard | Strong | Standard newly present / gone | Strong newly present / gone |',
             '|---|---:|---:|---:|---:|']
    for group,name,label in [
        ('full','stable','Acquired in 0–500 ms'),
        ('full','no_output','No pitch'),
        ('full','wrong_any','Any wrong'),
        ('full','wrong_one_total','Exactly one wrong frame'),
        ('full','wrong_multiple_isolated','Several isolated, no adjacent wrong frames'),
        ('full','wrong_longest_two','Longest wrong run of two'),
        ('full','wrong_persistent','Wrong run of three or more'),
        ('full','octave_any','Any octave'),
        ('full','octave_one_total','Exactly one octave frame'),
        ('full','octave_persistent','Octave run of three or more'),
        ('full','octave_same_persistent','Same octave direction and displacement for three or more'),
        ('late','wrong_persistent','Late wrong run of three or more'),
        ('late','octave_persistent','Late octave run of three or more'),
        ('late','all_correct','All late frames correct'),
        ('full','wrong_frames','Wrong frames of 67,011'),
        ('full','octave_frames','Octave frames of 67,011'),
        ('late','wrong_frames','Late wrong frames of 38,292'),
        ('late','octave_frames','Late octave frames of 38,292')]:
        pair = [entries[m,group,name] for m in MODES]
        delta = [f"{r['v006']:,} → {r['v007']:,}" for r in pair]
        events = [f"{r['added']} / {r['removed']}" if r['added']!='' else '—' for r in pair]
        lines.append('| '+' | '.join([label,*delta,*events])+' |')
    lines.extend(['','Results are trial counts except for frame rows. The full interval is [0, 500) ms. Late means [200, 500) ms. Both are relative to the archived onset estimate. A late run must contain three frames inside the late interval. The three-frame threshold mirrors the acquisition rule and is a screening choice. It does not imply a particular Android display duration. A correct or untracked frame breaks a wrong run. Adjacent wrong frames can include different pitches. The same-octave variant requires consecutive identical octave codes. Octave errors also count as wrong. Correct runs and wrong runs can coexist in a trial.','',
             '## First comparisons', '',
             'Strong produced fewer trials with any error and more wrong frames overall. Its 39 newly persistent wrong cases outweighed the 31 fixed cases. Standard reduced the total while introducing 11 persistent wrong runs. Review these events next to clean gains before relaxing or tightening a gate. Always track no-output events and late coverage so suppressing a pitch cannot count as a clean recovery.','',
             f"The [priority list](priority.csv) contains {len(risks)} mode-specific trials across {len({r['id'] for r in risks})} recordings. The P0 selection is the union of lost acquisitions and new runs of three consecutive wrong, late wrong, octave or same-octave frames. Selection tracks threshold crossings. An already persistent error that becomes longer may be missed. Both mode rows are retained when both qualify. This diagnostic queue is selected on errors. Use the full panel for release rates.",'',
             'Each priority row names one related control in the same mode. Matching first favors the same instrument label, then the same family. Within each class, a newly clean acquisition takes precedence over an unchanged clean case with full late coverage. Nearest MIDI key and then case ID break ties. Several rows may use the same control. [Protection cases](protect.csv) retain every acquisition gain, including mixed results and any overlap with the priority list, plus all selected controls. A result marked clean has no wrong frame. Early missing frames are allowed.', '',
             f"Protection covers {len(controls)} trials including {sum(r['gain'] for r in controls)} recovered acquisitions. The two lists share {overlap} cases with both a gain and a new risk. Merge by (case, mode) for {len(keys)} unique comparisons across {len({k[0] for k in keys})} recordings. The largest priority groups are pitched percussion in Strong and bowed strings in Standard.",'',
             '| Recording and mode | Median wrong ratio | Related control |', '|---|---:|---|'])
    for name, mode in [('orch_organloud_081_loud_5ac10b','standard'),('orch_sviolinvib_055_p_c52d8e','standard'),('orch_violaenspizz_048_v2_429885','standard'),('iop_viola_arco_sulc_pp_c3b3_054','strong'),('orch_harp_079_mf_f2004d','strong'),('orch_marimba_048_loud_bfad3b','strong'),('plk_gla_081_036','strong'),('orch_glockenspiel_084_single_635f89','strong')]:
        match = next(r for r in risks if r['id']==name and r['mode']==mode)
        lines.append(f"| `{name}` {mode} | {match['v007_wrong_median_ratio']:.3f}× | `{match['control_case'][4:]}` |")
    glass = [r['v007_wrong_median_ratio'] for r in risks if r['mode']=='strong' and r['instrument']=='WaterGlass' and 'new_late_wrong_run' in r['p0']]
    lines.extend(['',f'The {len(glass)} newly persistent late Strong WaterGlass errors have ratios from {min(glass):.2f}× to {max(glass):.2f}×. A rule that only checks exact integer multiples would miss this cluster. Compare the strength and persistence of a possible lower fundamental against the selected upper line. Also test weak or missing fundamentals and genuine new high notes before changing the winner.', '',
                  '## Reading the tables','',
                  'The ratio is the published frequency divided by the nominal labelled frequency for the longest uninterrupted wrong run, using the earliest tied run. The CSV also gives its minimum and maximum. A median can hide a change within a run. Times are the first and last frame timestamps. Nominal spectral evidence comes from the reference catalogue and does not establish an independent ground-truth pitch. Vibrato, ambiguous labels, missing fundamentals, tuning offsets and inharmonicity all limit interpretation. These are source recordings with a simulated native input profile. There is no phone microphone path in this analysis.','',
                  'In each archived frame string, `+` means within 50 cents of the label, `-` means no pitch, `d/u` mark one octave down/up, `D/U` mark two octaves down/up, and `x` is another error. The octave tolerance is under 100 cents from each octave displacement. [Summary data](summary.csv) include absolute frame counts and both directions of trial changes.', '',
                  '## Reproduction','',
                  'Place the v0.0.7 Dev folder beside the pre-work folder. Run from the regressions directory with Python 3.10 or newer. Only the standard library is required. The script reads the archived native frame streams and never launches the tuner.', '',
                  '~~~sh','python3 paired.py --out replay','~~~','',
                  'Use `--dev /path/to/InstrumentTuner110_Dev` to override the sibling default. Inputs and their SHA-256 digests appear in [inputs.json](inputs.json). The application is unchanged.',''])
    return '\n'.join(lines)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dev',type=Path,default=DEFAULT_DEV)
    ap.add_argument('--out',type=Path,default=HERE)
    args=ap.parse_args()
    summary, paired = measure(args.dev)
    risks,controls=pair_controls(paired)
    args.out.mkdir(exist_ok=True,parents=True)
    for filename,data in [('summary.csv',summary),('priority.csv',risks),('protect.csv',controls)]:
        write(args.out/filename, data)
    paths=[p+'/'+s for p in ('validation/range','validation/v007/range') for s in ('catalog.csv','native/trials.csv','native/frames.csv.gz')]
    info = {path:hashlib.sha256((args.dev/path).read_bytes()).hexdigest() for path in paths}
    (args.out/'inputs.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    (args.out/'README.md').write_text(report(summary,risks,controls),encoding='utf-8')
    print(f'{len(risks)} priority trials and {len(controls)} controls including gains')


if __name__=='__main__':
    main()
