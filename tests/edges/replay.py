#!/usr/bin/env python3
"""Run the original 1,432 boundary trials against an unmodified production core."""
import argparse
import csv
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

import edge

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root',required=True,type=Path)
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--core-lib',required=True,type=Path)
    ap.add_argument('--jobs',type=int,default=1)
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        stock=work/'stock'
        current=work/'v007'
        stock.mkdir()
        current.mkdir()
        with (edge.HERE/'results/trials.csv').open() as fh:
            rows=[{k:v for k,v in r.items() if k!='variant'} for r in csv.DictReader(fh) if r['variant']=='stock']
        n=0
        for group,count in edge.GROUPS.items():
            edge.write(stock/(group+'.csv'),rows[n:n+count])
            n+=count
        assert len(rows)==n
        (current/'src').symlink_to((args.app_root/'app/src/main/cpp').resolve(),target_is_directory=True)
        (current/'core.a').symlink_to(args.core_lib.resolve())
        exe=edge.link(current)
        def run(group):
            with (current/(group+'.csv')).open('w') as out:
                subprocess.run([exe,group],check=True,stdout=out)
            print(group,flush=True)
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            list(pool.map(run,edge.GROUPS))
        edge.BUILDS=['stock','v007']
        edge.compare(work,args.out,dict(stock=dict(trials=edge.sha(edge.HERE/'results/trials.csv')),
                                        v007=dict(archive=edge.sha(args.core_lib))))
if __name__=='__main__':
    main()
