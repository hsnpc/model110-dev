"""Freeze or rehydrate dev1 reference trajectories without storing audio or native objects."""
import argparse
from pathlib import Path

import numpy as np

from capture import read, save


def freeze(work, out):
    out.mkdir(exist_ok=True,parents=True)
    roster = read(work/'plan.csv')
    streams = read(work/'streams.csv')
    columns = []
    guide = {}
    for i,r in enumerate(roster):
        with np.load(work/(r['id']+'.npz'),allow_pickle=False) as traces:
            for key in traces.files:
                cents = traces[key][1]
                columns.append(cents)
                guide[f'{i}/{key}'] = len(columns)-1
    assert len(streams)==len(guide)
    sizes = np.array([len(y) for y in columns],dtype=np.int32)
    stream_order = [guide[f"{i}/{s['mode']}_{s['align']}_{s['path']}_{s['sign']}"]
                    for i,r in enumerate(roster) for s in streams if s['id']==r['id']]
    assert stream_order==list(range(len(columns)))
    np.savez_compressed(out/'dev1.npz', lengths=sizes, cents=np.concatenate(columns))


def restore(work,out,package):
    roster = read(package/'plan.csv')
    streams = read(package/'streams.csv')
    assert roster==read(work/'plan.csv')
    out.mkdir(exist_ok=True,parents=True)
    save(out/'plan.csv',roster)
    save(out/'build.csv',[{k:v for k,v in read(package/'builds.csv')[0].items() if k!='label'}])
    save(out/'streams.csv',[dict(id=s['id'],mode=s['mode'],align=s['align'],path=s['path'],
                                 sign=s['sign'],pad=s['pad'],pcm=s['pcm'],stream=s['dev1']) for s in streams])
    with np.load(package/'dev1.npz',allow_pickle=False) as data:
        frames = data['cents']
        sizes = data['lengths']
    assert len(streams)==len(sizes) and sum(sizes)==len(frames)
    offset=0
    index=0
    for r in roster:
        obs={}
        with np.load(work/(r['id']+'.npz'),allow_pickle=False) as f:
            for s in streams:
                if s['id']!=r['id']:
                    continue
                key = f"{s['mode']}_{s['align']}_{s['path']}_{s['sign']}"
                arr=f[key]
                n=int(sizes[index])
                assert len(arr[0])==n
                arr[1]=frames[offset:offset+n]
                obs[key]=arr
                offset+=n
                index+=1
        np.savez(out/(r['id']+'.npz'),**obs)
    assert index==len(streams) and offset==len(frames)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--package',type=Path,help='Restore a frozen reference for this capture.')
    args=parser.parse_args()
    if args.package:
        restore(args.work,args.out,args.package)
    else:
        freeze(args.work,args.out)
