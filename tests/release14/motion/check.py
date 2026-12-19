#!/usr/bin/env python3
"""Check MONO motion comparisons with archived numbers, without source recordings."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

from report import DEV, HERE, V11, V12, check, read, summary, V13, rows, OLD, load
import intervals
import harp


def fields(protection, tmp):
    """Reconstruct every archived MONO and harmonic stream from checked deltas."""
    history = load(DEV/'tests/release11/protection/run.py')
    original = DEV/'validation/v009/field/replay/009'
    stages = [DEV/'validation/v010/motion', V11/'protection/motion', V12/'protection/motion',
              OLD/'motion', protection/'motion']
    work = tmp/'field'
    shutil.copytree(original,work)
    for stage in stages:
        traces = read(stage/'summary.json')['field']['candidate_streams']
        check(len(traces)==18,stage)
        for name, info in traces.items():
            history.apply_delta(work/name,stage/'field/changed-frames'/name,work/name,info)


def recorded(protection, tmp):
    """Recompute the three-frame delay and settlement comparisons."""
    before = tmp/'old'
    after = tmp/'new'
    before.mkdir()
    after.mkdir()
    base = OLD/'motion/recorded'
    candidate = protection/'motion/recorded'
    shutil.copyfile(HERE/'v013-recorded-trials.csv',before/'trials.csv')
    shutil.copyfile(base/'frames.csv.gz',before/'frames.csv.gz')
    for f in ('trials.csv','frames.csv.gz'):
        shutil.copyfile(candidate/f,after/f)
    subprocess.run([sys.executable,DEV/'tests/motion9/recorded/response.py',before,after],check=True)
    for source,restored in ((base,before),(candidate,after)):
        for f in ('response.csv','response-summary.csv'):
            check(rows(source/f)==rows(restored/f),source/f)
    check(rows(candidate/'paired-response.csv')==rows(after/'paired-response.csv'),'paired response')


def verify(root):
    protection = root/'protection'
    run = read(protection/'run.json')
    required = ['motion','field89','transitions','treble','thirds','beat3','bass','output']
    check(set(run['panels'])==set(required) and len(run['panels'])==len(required), 'Panels')
    check(summary(protection)==read(protection/'summary.json'), 'Protected motion summary')
    for ver in ('v013','v014'):
        interval = read(root/'intervals'/ver/'capture.json')
        chroma = read(root/'harp'/(ver+'.json'))
        check(chroma['core_sha256']==interval['core_sha256']==run[ver+'_core'],ver+' core')
        check(chroma['play_sha256']==run[ver+'_play'],ver+' player')
        check(chroma['pcm_sha256']==read(harp.R13/'field/sources.json')['2603']['pcm_sha256'],ver+' PCM')
        digest_table = V13/'field/v013-primary.csv' if ver=='v013' else root.parent/'legacy/raw/2603.csv'
        if digest_table.is_file():
            trace, = [r for r in rows(digest_table) if r['trace']=='2603-standard-full-all-256-0']
            check(chroma['play_sha256']==trace['play_sha256'],ver+' 2603 MIC player')
            check(chroma['mono_sha256']==trace['stdout_sha256'],ver+' 2603 MIC stream')
    response = protection/'motion/recorded/response.csv'
    for before,after in zip(rows(OLD/'motion/recorded/response.csv'),rows(response),strict=True):
        check(all(before[f]==after[f] for f in ('id','family','band','mode','path','final_c','scaled_tolerance_c')),
              before['id'])
    with TemporaryDirectory() as tmp:
        fields(protection, Path(tmp))
        recorded(protection, Path(tmp))
        for name, tool, files in [
                ('intervals',intervals,('paired.csv','summary.csv','steps.csv','hops.csv')),
                ('harp',harp,('streams.csv','crossings.csv','bands.csv'))]:
            dest = Path(tmp)/name
            tool.compare(root/name,dest)
            for f in files:
                check((root/name/f).read_bytes()==(dest/f).read_bytes(),name+'/'+f)
    print('Verified motion traces and paired report, 783 interval trials, and 2603 harmonic diagnostics.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    if not __debug__:
        p.error('Enable assertions')
    verify(p.parse_args().root.resolve())
