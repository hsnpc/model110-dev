"""Count real pitch opportunities before handoff, at tracker input, and after selection."""
from pathlib import Path
import argparse
from collections import Counter
import hashlib
import io
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "field"))
from capture import PADS, HOP, RATE, SOURCES, check, save, read
from score import LABELS, longest, strike

MODES = ('standard', 'basic')
# Match each statement exactly once. Patching temporary translation units
# keeps diagnostic IO completely outside the shipped library.
def instrument(cpp, build, work):
    sources = []
    for name in ['selection', 'mono_engine']:
        source = (cpp / 'mono' / (name + '.cpp')).read_text()
        def insert(before, after):
            nonlocal source
            check(source.count(before) == 1, 'Source change at ' + before)
            source = source.replace(before, after)
        trace = r"""
    const auto record = [&](char stage) {
        std::fprintf(stderr, "%llu %c", static_cast<unsigned long long>(ctx_.sequence_), stage);
        for (const auto& c : hop.stateObs)
            if (c.valid) std::fprintf(stderr, " %.17g", c.hz);
        std::fputc('\n', stderr);
    };
"""
        if name == 'selection':
            insert('    checkSparseAttack(hop);', trace + """
    record('J');
    checkSparseAttack(hop);
    record('K');""")
            insert('    const bool effOnsetForHmm =', "    record('L');\n    const bool effOnsetForHmm =")
            start = '    if (!win.valid) {'
            insert(start, r"""    std::fprintf(stderr, "%llu W %.17g\n",
        static_cast<unsigned long long>(ctx_.sequence_), win.valid ? win.hz : 0.0);
""" + start)
        else:
            insert('    analyseMidrange(hop, nsdf);', trace + '    analyseMidrange(hop, nsdf);')
            for stage, call in zip('ABCDGH', ['analyseMidrange(hop, nsdf);',
                    'mergeShortWindow(hop, bootShort);', 'mergeLongWindow(hop, result, nsdf);',
                    'mergeSubBass(hop);','verifyTreble(hop);', 'reconcileResonance(hop, nsdf);']):
                insert(call, call + " record('" + stage + "');")
        f = work / (name + '.cpp')
        f.write_text('#include <cstdio>\n' + source)
        sources.append(f)
    exe = work / 'trace'
    subprocess.run([os.getenv('CXX','g++'), '-O3', '-std=c++17', '-I'+str(cpp),
                    HERE.parents[1]/'real/play.cpp', *sources, build/'core.a',
                    '-pthread', '-o', exe], check=True)
    return exe


def run(a):
    pcm = a.pcm.read_bytes()
    check(hashlib.sha256(pcm).hexdigest()==SOURCES['2607']['pcm_sha256'], 'Wrong audio')
    a.out.mkdir(parents=True, exist_ok=True)
    events, manifest = [], []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        exe = instrument(a.app / 'app/src/main/cpp', a.build, work)
        inp = work/'take.f32'
        for pad in PADS:
            inp.write_bytes(bytes(pad*4) + pcm)
            for mode in MODES:
                args = ['48000','standard' if mode=='standard' else 'strong',inp,'mic']
                result = subprocess.run([exe, *args], capture_output=True, check=True)
                if a.previous:
                    other = (a.previous / f'7-13-{mode[0]}{pad}.csv').read_bytes()
                else:
                    other = subprocess.check_output([a.build/'play', *args])
                check(other == result.stdout,'Trace perturbed output')
                raw = np.loadtxt(io.BytesIO(other), delimiter=',', skiprows=1)
                manifest.append(dict(version=a.version,mode=mode,pad=pad,hops=len(raw),
                    sha256=hashlib.sha256(other).hexdigest()))
                t = (raw[:,0] - pad + SOURCES['2607']['clock_offsets'][0][1])/RATE
                check(np.array_equal(raw[:,0],(np.arange(len(raw))+1)*HOP), 'Hop mismatch')
                stages = {k:[[] for _ in t] for k in 'ABCDGHJKLW'}
                for line in result.stderr.decode().splitlines():
                    n,k,*values = line.split()
                    stages[k][int(n)-1]=list(map(float,values))
                for i, r in enumerate(LABELS):
                    if int(r['repeat']) or not int(r['certain']):continue
                    f = float(r['guide_hz'])
                    u = float(r['onset_s'])
                    v = min(u+.5, float(r['next_s']))
                    l,h = np.searchsorted(t, [u,v])
                    q = strike(t,raw,i)
                    row = dict(version=a.version,mode=mode,pad=pad,idx=r['idx'],onset_s=u,
                        note=r['note'],strict=q['strict'],reverted=q['reverted'],
                        wrong=q['wrong'],blank=q['blank'])
                    for key, table in stages.items():
                        flags = np.array([any(abs(1200*np.log2(max(x,.001)/f))<=50 for x in ls)
                                          for ls in table[l:h]])
                        row[key] = int(flags.sum())
                        row[key+'_run'] = longest(flags)
                        row[key+'_ms'] = round(1000*(t[l+np.argmax(flags)]-u),2) if flags.any() else ''
                    events.append(row)
                print(a.version,mode,pad,flush=True)
    save(a.out/(a.version+'-trials.csv'),events)
    save(a.out/(a.version+'-streams.csv'),manifest)


def summarize(root):
    totals=[]
    for v in ('v013','v014'):
        meta = read(root/(v+'-streams.csv'))
        events = read(root/(v+'-trials.csv'))
        for mode in MODES:
            case = [r for r in events if r['mode']==mode]
            check(len(case)==len(set((r['pad'],r['idx'])for r in case))==630,'Strike count')
            check(len([r for r in meta if r['mode']==mode])==9, 'Trace count')
            n=Counter()
            for r in case:
                if int(r['strict']): key='hit'
                elif not int(r['L']): key='absent'
                elif int(r['L_run'])<3: key='brief'
                elif int(r['W_run'])<3: key='lost_selection'
                else: key='lost_output'
                n[key]+=1
            totals.append(dict(version=v,mode=mode,**{k:n[k] for k in
                 ('hit','absent','brief','lost_selection','lost_output')},
                 sparse_additions=sum(int(r['K'])>int(r['J']) for r in case),
                 previous_returns=sum(int(r['reverted']) for r in case)))
    return totals


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['app','build','pcm','previous']:
        ap.add_argument('--'+key,type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--version',choices=('v013','v014'))
    ap.add_argument('--verify',action='store_true')
    args=ap.parse_args()
    if args.version:run(args)
    else:
        rows=summarize(args.out)
        path=args.out/'summary.csv'
        if args.verify:check([{k:str(v)for k,v in r.items()}for r in rows]==read(path),'Gate totals')
        else:save(path,rows)
        for r in rows: print(r)
