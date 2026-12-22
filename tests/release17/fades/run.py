"""Replay a frozen real-instrument panel on the native library."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from render import DEV, HERE, MODES, generate, read, sha


def prepare_driver(app,core,temp):
    cxx=os.environ.get('CXX','g++')
    original=(DEV/'tests/real/play.cpp').read_text()
    source=temp/'probe.cpp'
    source.write_text(original[:original.index('void play(')]+'\n}  // namespace\n'+
                      (HERE/'driver.cpp').read_text())
    dst=temp/'fades'
    subprocess.run([cxx,'-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(app/'app/src/main/cpp'),source,core,'-pthread','-o',dst],check=True)
    return dst,source


def run(args):
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    args.build.mkdir(parents=True,exist_ok=True)
    pcm=args.build/'pcm'
    pcm.mkdir(exist_ok=True)
    digest=sha(args.core)
    if args.name=='v016':
        known=json.loads((DEV/'validation/v016/range/binary-digests.json').read_text())
        assert digest==known['v016']['core.a']
    exe,src=prepare_driver(args.app,args.core,args.build)
    if not args.cached: generate(args.audio,pcm)
    rows=read(pcm/'inputs.csv')
    inputs=out/'inputs.csv'
    if inputs.exists():
        assert sha(inputs)==sha(pcm/'inputs.csv'), 'Input set changed'
    else:
        inputs.write_bytes((pcm/'inputs.csv').read_bytes())
    def play(r):
        path=pcm/(r['job']+'.f32')
        assert sha(path)==r['pcm_sha256']
        modes=MODES if r['scene'] in ('C0','C8') else MODES[:3]
        commands=''.join(f"{i} {r['rate']} {int(r['route']=='mic')} {r['ref']} {r['next_ref']} {r['switch_sample']}\t{path}\n" for i in range(len(modes)))
        blocks=subprocess.check_output([exe],input=commands,text=True).rstrip().split('\n\n')
        assert len(blocks)==len(modes)
        for block in blocks: assert block.startswith('sample,tracked,hz,target_hz,clarity,rms\n')
        return [{'job':r['job'],'mode':m,'stream_sha256':sha256(b.encode()).hexdigest(),'block':b}
                for m,b in zip(modes,blocks)]
    with ThreadPoolExecutor(args.jobs) as pool:
        raw=[r for group in pool.map(play,rows) for r in group]
    assert len(raw)==1872
    path=args.build/(args.name+'-raw.json.gz')
    path.write_bytes(gzip.compress(json.dumps(raw).encode(),mtime=0))
    manifest=dict(core=digest,driver=sha(src),binary=sha(exe),inputs=sha(inputs),
                  hashes=sha256(''.join(r['stream_sha256'] for r in raw).encode()).hexdigest(),
                  clips=len({r['id'] for r in rows}|{r['partner']for r in rows if r['partner']}),
                  configurations=len(rows),trials=len(raw))
    assert manifest['clips']==100
    (out/(args.name+'.json')).write_text(json.dumps(manifest,indent=2)+'\n')
    print(manifest)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--app',type=Path,required=True)
    p.add_argument('--core',type=Path,required=True)
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--name',choices=['v016','v017'],required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--cached',action='store_true')
    run(p.parse_args())
