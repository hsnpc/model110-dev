#!/usr/bin/env python3
"""Release 10 regression against the frozen v0.0.9 tuning and field panels."""
import argparse
import csv
import gzip
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

DEV = Path(__file__).resolve().parents[3]
TEST = DEV/'tests/motion9'
SYN, REC, FIELD = (TEST/name for name in ('synthetic', 'recorded', 'field'))
BASE = DEV/'validation/v009'
MOTION, OLD = BASE/'motion', BASE/'field'
PANELS = {'synthetic':546, 'beat-holdout':60, 'overlap':32, 'recorded':738}
LEGACY_CORE = 'be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def read(path):
    return json.loads(path.read_text())


def run(script, *args):
    subprocess.run([sys.executable, script, *map(str, args)], check=True)


def check(ok, hint):
    if not ok:
        raise ValueError(str(hint))


def stamp(path):
    with gzip.open(path, 'rb') as f:
        raw = f.read()
    return dict(frames=raw.count(b'\n')-1, sha256=hashlib.sha256(raw).hexdigest())


def verify(args):
    """Check every input and baseline file before an optional new replay."""
    result = {'core_sha256':LEGACY_CORE, 'motion':{}, 'field':{}}
    check(read(BASE/'build.json')['core_sha256'] == LEGACY_CORE, 'baseline build')
    for name, count in PANELS.items():
        d = MOTION/(name+'009')
        meta = read(d/'run.json')
        trials = rows(d/'trials.csv')
        check(len(trials) == count, d)
        info = stamp(d/'frames.csv.gz')
        info['trials'] = count
        if name == 'recorded':
            check(meta['manifest_sha256'] == sha(REC/'manifest.csv') == sha(d/'manifest.csv'), name)
            check(meta['generator_sha256'] == sha(REC/'run.py'), name)
            clips = rows(REC/'manifest.csv')
            check(len(clips) == meta['clips'] == 82, name)
            for r in clips:
                check(sha(args.audio/r['clip']) == r['clip_sha256'], r['id'])
            check(info['frames'] == sum(int(t['post_frames']) for t in trials) == 23616, name)
            info.update(clips=len(clips), manifest_sha256=meta['manifest_sha256'],
                        play_sha256=meta['play_sha256'])
        else:
            check(len({r['id'] for r in trials}) == meta['trials'] == count, name)
            check(meta['core_sha256'] == LEGACY_CORE, name)
            check(meta['driver_sha256'] == sha(SYN/'probe.cpp'), name)
            generator = 'overlap.py' if name == 'overlap' else 'run.py'
            check(meta['generator_sha256'] == sha(SYN/generator), name)
            if name == 'beat-holdout':
                check(meta['holdout_generator_sha256'] == sha(SYN/'beat_holdout.py'), name)
            if name != 'overlap':
                check(len(rows(d/'rings.csv')) == 4*count, name)
                check(sum(int(t['rows']) for t in trials) == info['frames'], name)
        if name == 'recorded':
            info['observations'] = {
                key:sum(int(t[key]) for t in trials) for key in (
                    'post_missing','post_wrong','post_octave','post_valid_pairs','settled_1c')}
            info['observations']['crossed'] = sum(bool(t['midpoint_delay_ms']) for t in trials)
            info['strict'] = rows(d/'response-summary.csv')[0]
        elif name == 'overlap':
            info['observations'] = {key:sum(int(t[key]) for t in trials) for key in (
                'successor_acquired','missing_frames','ghost_frames','late_new_frames')}
        else:
            info['observations'] = {key:sum(int(t[key]) for t in trials) for key in (
                'acquired','late_missing','late_outside50','late_ghost')}
        result['motion'][name] = info
    manifest = rows(OLD/'manifest.csv')
    check(len(manifest) == 6, 'field manifest')
    for r in manifest:
        pcm = args.pcm/(r['clip']+'.f32')
        check(pcm.stat().st_size == int(r['pcm_bytes']) and sha(pcm) == r['pcm_sha256'], pcm)
    export = OLD/'replay/009'
    field = result['field']
    field['pcm_verified'] = len(manifest)
    field['manifest_sha256'] = sha(OLD/'manifest.csv')
    field['traces'] = {p.name:sha(p) for p in sorted(export.glob('*.csv'))}
    check(len(field['traces']) == 18, '12 field streams and 6 band streams expected')
    field['frames'] = sum(len(rows(p)) for p in export.glob('*.csv') if '-bands' not in p.name)
    check(field['frames'] == 90786, 'field frame count')
    if args.old_build:
        check(sha(args.old_build/'core.a') == LEGACY_CORE, 'use the matching v009 archive')
        check(sha(args.old_build/'play') == result['motion']['recorded']['play_sha256'], 'play')
        check(sha(DEV/'tests/real/play.cpp') == read(BASE/'build.json')['driver_sha256'], 'driver')
        check(args.old_app is not None, 'use --old-app with --old-build')
        src = args.old_app/'app/src/main/cpp'
        for rel, digest in read(MOTION/'synthetic009/run.json')['sources'].items():
            check(sha(src/rel) == digest, rel)
        replay = args.work/'baseline-field'
        if not args.reuse_field:
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                list(pool.map(lambda ids: play_field(args, ids, args.old_build, args.old_app, replay),
                              [(88,85),(87,41),(84,86)]))
        match = {name:sha(replay/name) == value for name,value in field['traces'].items()}
        field['replay_core_sha256'] = sha(args.old_build/'core.a')
        field['replay_driver_sha256'] = sha(DEV/'tests/real/play.cpp')
        field['replayed_files_matching'] = sum(match.values())
        field['mismatch'] = [name for name,ok in match.items() if not ok]
        check(all(match.values()), field['mismatch'])
    args.out.mkdir(exist_ok=True, parents=True)
    save(args.out/'baseline.json', result)
    print('Checked historical motion manifests, trial counts, field PCM and trace sizes.', flush=True)


def play_field(args, ids, build, app, out):
    run(FIELD/'replay.py', '--manifest', OLD/'manifest.csv', '--pcm', args.pcm,
        '--build', build, '--cpp', app/'app/src/main/cpp', '--out', out, '--bands',
        '--clips', *ids)


def replay(args):
    w = args.work
    check(not any((w/p).exists() for p in [*PANELS,'field']), 'choose a fresh working directory')
    save(w/'candidate.json', {'core_sha256':sha(args.build/'core.a'),
                              'play_sha256':sha(args.build/'play'),
                              'driver_sha256':sha(DEV/'tests/real/play.cpp')})
    def job(name):
        if isinstance(name, tuple):
            play_field(args, name, args.build, args.app, w/'field')
        elif name == 'recorded':
            run(REC/'run.py', '--corpus', args.audio, '--play', args.build/'play', '--out', w/name)
        else:
            script = {'synthetic':'run.py','beat-holdout':'beat_holdout.py','overlap':'overlap.py'}[name]
            run(SYN/script, '--app-root', args.app, '--core-lib', args.build/'core.a', '--out', w/name)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(job, ['synthetic','recorded',(88,85),(87,41),(84,86),'beat-holdout','overlap']))


def field_comparison(args, temp):
    # The original evaluator selects "008" by name. Map it to 009 only in
    # this disposable directory, keeping both previous releases untouched.
    proxy = temp/'field'
    (proxy/'replay').mkdir(parents=True)
    for item in ('manifest.csv','reference','replay/ui'):
        (proxy/item).symlink_to(OLD/item)
    (proxy/'replay/008').symlink_to(OLD/'replay/009')
    out = args.out/'field'
    source = args.work/'field'
    run(FIELD/'compare.py', '--root', proxy, '--candidate', source, '--out', out)
    summary = {}
    for mode in ['standard', 'strong']:
        d = out/mode
        events = rows(d/'events.csv')
        continuity = rows(d/'continuity.csv')
        check(len(events) == 428 and len(continuity) == 6, mode)
        stats = {key:sum(int(t[key]) for t in continuity) for key in (
            'n_frames','baseline_active','candidate_active','lost_active','gained_active',
            'candidate_changed_ge50c','candidate_changed_ge600c','baseline_correct_anchor_frames',
            'candidate_correct_anchor_frames','old_correct_anchor_untracked','old_correct_anchor_replaced',
            'gained_correct_anchor_frames')}
        stats.update(anchors=len(events), baseline_acquired=sum(int(t['baseline_hit']) for t in events),
                     candidate_acquired=sum(int(t['candidate_hit']) for t in events),
                     gained=sum(t['baseline_hit'] < t['candidate_hit'] for t in events),
                     lost=sum(t['baseline_hit'] > t['candidate_hit'] for t in events))
        frozen = read(OLD/'final-summary.json')[mode]
        for k in ('active','correct_anchor_frames','acquired'):
            check(stats['baseline_'+k] == frozen['candidate_'+k], k)
        check(stats['n_frames'] == frozen['n_frames'], mode)
        summary[mode] = stats
    changed = {}
    for old in sorted((OLD/'replay/009').glob('*.csv')):
        candidate = source/old.name
        old_data = old.read_bytes().splitlines()
        new_data = candidate.read_bytes().splitlines()
        check(len(old_data) == len(new_data) and old_data[0] == new_data[0], old.name)
        changes = []
        for i,(a,b) in enumerate(zip(old_data, new_data)):
            check(a.partition(b',')[0] == b.partition(b',')[0], (old.name,i))
            if a != b:
                changes.append(b)
        changed[old.name] = dict(changed_frames=len(changes), sha256=sha(candidate))
        if changes:
            delta = out/'changed-frames'
            delta.mkdir(exist_ok=True)
            (delta/old.name).write_bytes(b'\n'.join([old_data[0]] + changes) + b'\n')
    summary['candidate_streams'] = changed
    save(out/'summary.json', summary)
    return summary


def score(args):
    w, out = args.work, args.out
    out.mkdir(parents=True, exist_ok=True)
    core, play = sha(args.build/'core.a'), sha(args.build/'play')
    provenance = read(w/'candidate.json')
    check(provenance == {'core_sha256':core, 'play_sha256':play,
                         'driver_sha256':sha(DEV/'tests/real/play.cpp')}, 'Build changed during replay')
    check(not any((out/p).exists() for p in [*PANELS,'field']), 'choose a fresh result directory')
    result = dict(**provenance,motion={})
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        for name, count in PANELS.items():
            old, new = temp/name, w/name
            # Legacy scorers write summary files next to both input streams.
            shutil.copytree(MOTION/(name+'009'), old)
            d = out/name
            d.mkdir(exist_ok=True)
            if name == 'synthetic':
                run(SYN/'score.py', old, new, '--out', d)
            elif name == 'beat-holdout':
                run(SYN/'beat_holdout.py', '--compare', old, new, '--out', d)
            elif name == 'overlap':
                run(SYN/'overlap.py', '--compare', old, new, '--out', d/'paired.csv')
            else:
                run(REC/'compare.py', old, new)
                run(REC/'response.py', old, new)
                for f in ('paired-trials.csv','paired-summary.csv','paired-response.csv',
                          'frame-integrity.json','response-summary.csv','summary.csv'):
                    shutil.copyfile(new/f,d/f)
            check(len(rows(new/'trials.csv')) == count, name)
            meta = read(new/'run.json')
            if name == 'recorded':
                check(meta['play_sha256'] == play, name)
            else:
                check(meta['core_sha256'] == core, name)
                if name != 'overlap':
                    check(sha(new/'plan.csv') == sha(old/'plan.csv'), name)
            shutil.copyfile(new/'run.json',d/'run.json')
            a,b = (stamp(p/'frames.csv.gz') for p in (old,new))
            check(a['frames'] == b['frames'], name)
            result['motion'][name] = dict(trials=count,identical_frame_csv=a==b,**b)
            if a != b:
                shutil.copyfile(new/'frames.csv.gz', d/'frames.csv.gz')
        result['field'] = field_comparison(args, temp)
    save(out/'summary.json', result)
    print(json.dumps(result['motion'],indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['verify','replay','score','all'])
    for key in ('app','build','audio','pcm','work','out','old-app','old-build'):
        parser.add_argument('--'+key, type=lambda path:Path(path).resolve(), required=key in ['work','out','audio','pcm'])
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--reuse-field', action='store_true', help='Check a previously regenerated v009 baseline-field folder')
    args = parser.parse_args()
    if args.action != 'verify' and not (args.app and args.build):
        parser.error('Candidate replay requires --app and --build.')
    if not __debug__:
        parser.error('Run without -O to keep the original input checks.')
    args.work.mkdir(exist_ok=True, parents=True)
    verify(args)
    if args.action in ('all','replay'):
        replay(args)
    if args.action in ('all','score'):
        score(args)
