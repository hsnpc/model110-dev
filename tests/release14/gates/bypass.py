"""Reproduce one-at-a-time v0.0.13 diagnostics in a temporary directory."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'field'))
from capture import PADS, RATE, SOURCES, check, save, read
from score import LABELS, strike

MODES = ('standard', 'basic')
VARIANTS = ('reference', 'distance735', 'skip988', 'skip1008', 'skip1076')


def compile_case(app, build, path, variant):
    if variant == 'reference':
        return build/'play'
    cpp = app/'app/src/main/cpp'
    file = 'attack.cpp' if variant == 'distance735' else 'scoring.cpp'
    code = (cpp/'mono'/file).read_text()
    if file == 'attack.cpp':
        check(code.count('distance > 620.0') == 1, 'Unexpected reference source')
        code = code.replace('distance > 620.0','distance > 735.0')
    else:
        index = int(variant[4:]) - 1
        lines = code.splitlines()
        check('continue;' in lines[index], 'Reference line moved')
        lines[index] = lines[index].replace('continue;', '(void)0;')
        code = '\n'.join(lines) + '\n'
    unit = path/file
    unit.write_text(code)
    program = path/variant
    subprocess.run([os.getenv('CXX','g++'), '-O3','-std=c++17','-I'+str(cpp),
                    HERE.parents[1]/'real/play.cpp', unit, build/'core.a',
                    '-pthread', '-o', program],check=True)
    return program


def score(get):
    rows = []
    for mode in MODES:
        for variant in VARIANTS:
            for pad in PADS:
                data = np.loadtxt(io.BytesIO(get(mode,variant,pad)),delimiter=',',skiprows=1)
                t = (data[:,0]-pad+SOURCES['2607']['clock_offsets'][0][1])/RATE
                for i, r in enumerate(LABELS):
                    if int(r['repeat']) or not int(r['certain']):continue
                    q = strike(t,data,i)
                    rows.append(dict(mode=mode,variant=variant,pad=pad,idx=r['idx'],note=r['note'],
                        **{k:q[k] for k in ['strict','reverted','wrong','previous','blank','octave','divisor']}))
    return rows


def totals(rows):
    out = []
    for mode in MODES:
        ref = {}
        for variant in VARIANTS:
            part = [r for r in rows if (r['mode'],r['variant'])==(mode,variant)]
            scores = {(int(r['idx']),int(r['pad'])):int(r['strict'])for r in part}
            check(len(part)==len(scores)==630, 'Incorrect trial count')
            if variant=='reference':ref=scores
            out.append(dict(mode=mode,variant=variant,hits=sum(scores.values()),
                gained=sum(v>ref[k]for k,v in scores.items()),lost=sum(v<ref[k]for k,v in scores.items()),
                **{k:sum(int(r[k])for r in part)for k in ['reverted','wrong','previous','blank','octave','divisor']}))
    return out


def main(a):
    data, summary = a.out/'bypass-trials.csv', a.out/'bypass.csv'
    if a.verify:
        check([{k:str(v) for k,v in r.items()} for r in totals(read(data))]==read(summary),'Inconsistent totals')
        return
    pcm=a.pcm.read_bytes()
    check(hashlib.sha256(pcm).hexdigest()==SOURCES['2607']['pcm_sha256'],'Unexpected input')
    a.out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d)
        programs={v:compile_case(a.app,a.build,dest,v)for v in VARIANTS}

        def run(mode, variant, pad):
            f = dest/'take.f32'
            f.write_bytes(bytes(pad*4)+pcm)
            return subprocess.check_output([programs[variant],'48000',
                'strong' if mode=='basic' else 'standard',f,'mic'])
        results=score(run)
        save(data,results)
        save(summary,totals(results))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ['app','build','pcm','out']:
        p.add_argument('--'+arg,type=Path)
    p.add_argument('--verify',action='store_true')
    main(p.parse_args())
