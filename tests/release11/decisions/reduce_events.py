"""Reduce volatile event logs to the predeclared transition neighborhoods."""
from collections import defaultdict
import csv
import math


STAGES = ('analyseMidrange', 'mergeShortWindow', 'mergeLongWindow', 'mergeSubBass',
          'updatePersistence', 'suppressOvertones', 'verifyTreble', 'reconcileResonance',
          'preSeries', 'preOverride', 'hmmInput')


def near(hz, target):
    return hz > 0 and target > 0 and abs(1200 * math.log2(hz / target)) <= 50


def table(out, name, rows):
    with (out / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def reduce_frame(index, observations, guides, detail, bands, candidates, seeds):
    by_key = defaultdict(list)
    for tag, *values in observations:
        by_key[tag].append([float(v) for v in values])
    def fields(key, names):
        names = names.split()
        record = by_key[key][0] if by_key[key] else [''] * len(names)
        if len(record) != len(names):
            raise ValueError(f'Malformed event {key}')
        return dict(zip(names, record))
    if not by_key['bands'] or not by_key['published']:
        raise ValueError('Frame missing from native callback')
    data = dict(index)
    for name, names in (
        ('entry', 'prior_hz prior_hops pll_hz pll_conf pll_tracks'),
        ('proposed', 'proposed_hz proposed_hops'),
        ('retained', 'retained_hz retained_hops'),
        ('fit', 'order fitted_peaks predicted_hz withheld_hz error_cents'),
        ('preview', 'tested_hz preview_won preview_hz'),
        ('write', 'suppress_hz suppress_hops suppress_amp'),
        ('flags', 'legato_state onset blank hard_pluck semitone_switch treble_restrike'),
        ('winner', 'won winner_hz winner_score active_hz'),
        ('loop', 'filtered_hz'),
        ('selected', 'selected_hz'),
        ('series', 'recovery_order recovery_main_hz recovery_slow_hz recovery_support recovery_estimate_hz'),
        ('published', 'tracked hz target_hz clarity')):
        data.update(fields(name, names))
    data['guide_suppressed_hops'] = max((int(hops) for hz, hops in by_key['suppressed']
                                        if near(hz, guides[0])), default=0)
    detail.append(data)
    names = ' '.join(f'h{k}_{name}' for k in range(1,5) for name in ('status','hz','phase_rad','confidence'))
    bands.append({**index, **fields('bands', names)})
    if index['relative_hop'] not in (-1, 0, 1, 3, 7, 10):
        return
    for guide in filter(None, guides):
        last = None
        for stage in STAGES:
            options = [row for row in by_key[stage] if near(row[1], guide)]
            best = max(options, key=lambda row: row[2]) if options else None
            if best == last and stage not in ('preSeries', 'preOverride', 'hmmInput'):
                continue
            last = best
            values = best if best else ['']*6
            candidates.append({**index, 'guide_hz': guide, 'stage': stage,
                               **dict(zip(('state', 'hz', 'score', 'clarity', 'short', 'sub'), values))})
        if index['relative_hop'] == 0:
            for tag, *values in observations:
                if tag not in ('score', 'gate'):
                    continue
                args = list(map(float, values))
                if not near(args[1], guide) and not (tag == 'score' and near(args[2], guide)):
                    continue
                if tag == 'gate':
                    args = args[:2] + ['', '', '', int(args[2])]
                else:
                    args.append('')
                seeds.append({**index, 'guide_hz': guide,
                              **dict(zip(('bin_hz','seed_hz','refined_hz','score','clarity','rejection_line'), args))})


def write(out, rows, checks, events, hop, rate):
    detail, bands, candidates, seeds = [], [], [], []
    for clip, group in events.items():
        for label, center, *guides in group:
            for offset in range(-2, 14):
                for version, results in checks.items():
                    rec = results[clip]
                    sample = center + offset*hop
                    video = (sample - rec['padding'])/rate + rec['audio_origin_s']
                    index = dict(event=label, version=version, clip=clip, pad=rec['padding'],
                                 relative_hop=offset, input_sample=sample, video_s=round(video, 6))
                    reduce_frame(index, rows[version, clip][sample], guides,
                                 detail, bands, candidates, seeds)
    for name, data in [('decisions', detail), ('harmonics', bands), ('states', candidates), ('scoring', seeds)]:
        table(out, name + '.csv', data)
        print(name, len(data), 'records')
