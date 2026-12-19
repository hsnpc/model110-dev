#!/usr/bin/env python3
"""Replay a fixed diagnostic subset while preserving full-panel schedules."""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path
import run
from compare import compare,describe,write
from response import evaluate,summarize

# A deliberately biased diagnostic subset based on baseline stalls and easy
# control examples. The complete 82-source panel remains the release test.
IDS=(
    'ext_diatonicharmonica_096_be593dbd',
    'plk_eg_074_093',
    'iop_marimba_yarn_ff_c3b3_048',
    'orch_harp_089_mf_7cf4c0',
    'iowa_piano_mf_b6',
    'orch_sviolinvib_064_f_418512',
    'ext_saxello_087_b36b10ae',
    'orch_tubasus_034_v2_044f31',
    'orch_organquiet_084_quiet_16c391',
    'ext_psalteryarco_088_4cfc6773',
    'iop_bassclarinet_pp_c4b4_065',
    'iowa_piano_mf_f1',
)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus',type=Path,required=True)
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--play',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--ids',nargs='+',default=IDS)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    full=run.read(args.baseline/'manifest.csv')
    ids=set(args.ids)
    chosen=[r for r in full if r['id'] in ids]
    assert len(chosen)==len(ids),sorted(ids-set(r['id'] for r in chosen))
    order={r['id']:i for i,r in enumerate(full)}
    source=args.out/'baseline'
    candidate=args.out/'candidate'
    source.mkdir(exist_ok=True)
    candidate.mkdir(exist_ok=True)
    manifest=source/'manifest.csv'
    write(manifest,chosen)
    write(source/'trials.csv',[r for r in run.read(args.baseline/'trials.csv') if r['id'] in ids])
    with gzip.open(args.baseline/'frames.csv.gz','rt') as a,gzip.open(source/'frames.csv.gz','wt',newline='') as b:
        reader=csv.DictReader(a)
        writer=csv.DictWriter(b,fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(r for r in reader if r['id'] in ids)
    # The generator's full-manifest checks are fulfilled by the original
    # baseline manifest. We intentionally narrow the set here, but keep
    # original clip indices for amplitude/direction/reversal scheduling.
    assert run.manifest(args.corpus)==full
    paths=run.paths
    run.manifest=lambda _:chosen
    run.paths=lambda r,_:paths(r,order[r['id']])
    sys.argv=[str(Path(run.__file__)),'--corpus',str(args.corpus),'--play',str(args.play),
              '--manifest',str(manifest),'--out',str(candidate)]
    run.main()
    (args.out/'subset.json').write_text(json.dumps(dict(ids=[r['id'] for r in chosen],
             full_manifest_sha256=run.digest(args.baseline/'manifest.csv'),quick_sha256=run.digest(Path(__file__))),indent=2)+'\n')
    summ,rows=compare(source,candidate)
    write(candidate/'paired-summary.csv',summ)
    write(candidate/'paired-trials.csv',rows)
    for a in (source,candidate):
        write(a/'summary.csv',describe(run.read(a/'trials.csv')))
        write(a/'response-summary.csv',summarize(evaluate(a)))
    print(json.dumps(next(r for r in summ if r['group']=='all'),indent=2))

if __name__=='__main__':main()
