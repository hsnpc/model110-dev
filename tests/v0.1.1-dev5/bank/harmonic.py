"""Fixed source-stratified checks of all four native harmonic records."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess

from reference import CORE, read, write, content_hash
from rings import player, parse, sha


def choose(table):
    subsets=defaultdict(lambda:defaultdict(list))
    by_id=defaultdict(list)
    for row in read(table):
        if (row['panel'],row['rate'],row['route'])!=('native','48000','mic'):
            continue
        by_id[row['id']].append(row)
        if row['mode']=='standard':
            subsets[row['family']][row['band']].append(row)
    assert len(subsets)==8
    selected=[]
    for family,bands in sorted(subsets.items()):
        for rows in bands.values():
            rows.sort(key=lambda r:sha256(('bank5-harmonics/'+r['id']).encode()).digest())
        # Alternate registers and avoid repeated recordings from the same master.
        files=set()
        while len(files)<16:
            before=len(files)
            for _,rows in sorted(bands.items()):
                while rows and rows[-1]['upstream'] in files:
                    rows.pop()
                if rows and len(files)<16:
                    item=rows.pop()
                    files.add(item['upstream'])
                    tracks=by_id[item['id']]
                    assert len(tracks)==3
                    selected.extend(tracks)
            assert len(files)>before
    assert len(selected)==384
    return selected


def run(args):
    base=args.stage=='dev4'
    root=args.root
    folder=root/('fixed-'+args.stage)
    folder.mkdir(parents=True,exist_ok=True)
    table=(root/'base/bank' if base else root/'results')/'runs.csv.gz'
    test=choose(table)
    if not base:
        prior=list(read(root/'fixed-dev4/records.csv'))
    core=content_hash(args.core)
    if base:
        assert core==CORE
    program=player(args.app,args.core,folder)

    def one(row):
        path=root/'lab/pcm'/(row['id']+'-48000-mic')
        assert row['pad']=='0'
        mono,records=parse(subprocess.check_output([program,row['rate'],row['mode'],path,'mic']),row['sha'])
        assert len(records)==len(mono)
        item={k:row[k] for k in 'family band id upstream mode'.split()}
        item.update(callbacks=len(records),tracked=sum(x[1]==b'1' for x in mono))
        item.update(mono=row['sha'],rings=sha(b'\n'.join(records)))
        return item
    with ThreadPoolExecutor(args.jobs) as pool:
        data=list(pool.map(one,test))
    write(folder/'records.csv',data)
    print(args.stage,core,len(data),sum(v['callbacks'] for v in data),flush=True)
    if base:
        return
    pairs=[]
    for ref,new in zip(prior,data,strict=True):
        tags='family band id upstream mode'.split()
        assert all(ref[k]==new[k] for k in tags)
        result={k:new[k] for k in tags}
        for k in ('callbacks','tracked','mono','rings'):
            result['dev4_'+k]=ref[k]
            result['dev5_'+k]=new[k]
        result.update(changed_rings=int(ref['rings']!=new['rings']))
        pairs.append(result)
    print('Differing harmonic streams',sum(p['changed_rings'] for p in pairs),flush=True)
    write(root/'compact/fixed-harmonics.csv',pairs)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('root','app','core'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--stage',choices=('dev4','dev5'),required=True)
    p.add_argument('--jobs',type=int,default=1)
    run(p.parse_args())
