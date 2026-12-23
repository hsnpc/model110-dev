"""Replay one mirrored build or compare the two sets of captured streams."""
from pathlib import Path
import argparse
import sys
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]/'v0.1.1-dev6'))
import reflection as ref

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['dev6','dev7','score'], required=True)
    for k in ['app', 'core', 'audio', 'base', 'work', 'out']:
        parser.add_argument('--'+k, type=Path)
    parser.add_argument('--jobs',type=int,default=2)
    args = parser.parse_args()
    ref.settle.c.END = ref.settle.END
    if args.mode == 'score':
        args.out.mkdir(parents=True, exist_ok=True)
        ref.compare(args)
        return
    args.app5 = args.app6 = args.app
    args.core5 = args.core6 = args.core
    # The archived candidate slot is used separately for each capture.
    args.candidate_only = True
    target = args.work / ('dev5' if args.mode=='dev6' else 'dev6')
    if target.name=='dev5' and (args.work/'dev6').exists():
        raise ValueError('Capture dev6 in an empty directory before capturing dev7.')
    ref.capture(args)
    if target.name=='dev5':
        (args.work/'dev6').rename(target)
if __name__=='__main__':
    main()
