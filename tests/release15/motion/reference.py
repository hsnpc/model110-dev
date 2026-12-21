#!/usr/bin/env python3
"""Verify the v0.0.14 numerical reference with live native replays."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import replay as pair
from replay import M, V, PROTECTED, check, read, rows, identity, sha, harp, intervals


def prove(a):
    meta = identity(a.app,a.build)
    check(meta['core_sha256']==pair.EXPECTED['core_sha256'],'v014 core')
    check(meta['play_sha256']==pair.EXPECTED['play_sha256'],'v014 driver')
    result={}
    for name in M.PANELS:
        entry=M.stamp(a.work/name/'frames.csv.gz')
        check(entry==M.stamp(pair.ref(name)/'frames.csv.gz'),name)
        result[name]=entry
    check(sha(a.work/'recorded/trials.csv')==sha(PROTECTED/'motion/recorded/trials.csv'),'recorded')
    capture=read(a.work/'intervals/capture.json')
    check(capture==read(V/'intervals/v014/capture.json'),'intervals')
    intervals.load(a.work/'intervals')
    result['intervals']=capture
    capture=read(a.work/'harp/v014.json')
    check(capture==read(V/'harp/v014.json'),'harp')
    check(M.stamp(a.work/'harp/v014.csv.gz')['sha256']==capture['frames_sha256'],'harp frames')
    result['harp']=capture
    result['core_sha256']=meta['core_sha256']
    result['play_sha256']=meta['play_sha256']
    M.save(a.out,result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('app','build','pcm3','audio','out'):
        p.add_argument('--'+k,required=True,type=lambda f: Path(f).resolve())
    a=p.parse_args()
    if not __debug__:
        p.error('Keep checks enabled')
    with TemporaryDirectory() as tmp:
        a.work=Path(tmp)
        def run(name):
            if name=='intervals':
                intervals.capture(a.build,a.app/'app/src/main/cpp',a.work/'intervals')
            elif name=='harp':
                harp.capture(a.app,a.build,a.pcm3,a.work/'harp','v014')
            else:
                pair.measure(name,a)
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(run,[*M.PANELS,'intervals','harp']))
        prove(a)
