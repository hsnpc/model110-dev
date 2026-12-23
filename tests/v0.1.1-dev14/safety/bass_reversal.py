"""Rebuild the unconfirmed bass-turn trial and trace same-guide partial evidence.

Only temporary copies of the native archive and settling.cpp are modified.
Instrumented output must match the corresponding clean driver's complete output.
"""
import argparse
import csv
import hashlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import numpy as np

DEV = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(DEV/'tests'/name) for name in (
    'v0.1.1-dev1/beats','v0.1.1-dev12/safety','release18/motion','gemini')]
import render
import unisons
import panel
from run_suites import core_sources, FLAGS

TURN = '    if (high - low >= 0.65) return 0.0;'
END = '    return 0.20 * sum;'
OLD = '    return high - low < 0.65 ? 0.20 * sum : 0.0;'
MARKER = r'''    if (high - low < 0.65) {
        std::fprintf(stderr, "%llu,%.17g,%.17g,%.17g,%.17g",
            static_cast<unsigned long long>(input.end_/n), hz, gate, vel, 0.20*sum);
        for (unsigned k = 3; k <= 6; ++k) {
            for (unsigned age : {1u, 0u}) {
                const auto a = localSlope(input, input.end_ - age*n, hz*k, 2*n);
                std::fprintf(stderr, ",%.17g,%.17g,%.17g", a.level/gate, a.offset, a.spread);
            }
        }
        std::fprintf(stderr, "\n");
    }
'''
PASS = r'''    std::fprintf(stderr, "pass,%llu\n",
        static_cast<unsigned long long>(input.end_/n));
'''
sha = lambda x: hashlib.sha256(x).hexdigest()


def build(app, core, directory, trial, trace):
    cpp = app/'app/src/main/cpp'
    name = 'mono/settling.cpp'
    src = (cpp/name).read_text()
    start = src.index(TURN, src.index('static double bassReversal('))
    end = src.index(END, start)
    block = OLD if trial else src[start:end]+END
    if trace:
        passed = ('    if (high - low < 0.65) {\n'+PASS+'    }\n'+OLD if trial
                  else src[start:end]+PASS+END)
        block = MARKER+passed
    src = src[:start]+block+src[end+len(END):]
    directory.mkdir(parents=True)
    lib = directory/'core.a'
    shutil.copyfile(core, lib)
    if trace or trial:
        source = directory/'settling.cpp'
        source.write_text(('#include <cstdio>\n' if trace else '')+src)
        obj = directory/('core_%d.o'%core_sources(cpp).index(name))
        subprocess.run([os.getenv('CXX','g++'),*FLAGS,'-I'+str(cpp),'-c',source,'-o',obj],check=True)
        subprocess.run([os.getenv('AR','ar'),'rcs',lib,obj],check=True)
    return render.c.driver(app,lib,directory),sha(lib.read_bytes())


def signals(bank):
    seed,scene = divmod(1752//3,len(render.SCENES))
    nr,path,anchor = render.SCENES[scene]
    row = dict(list(render.seeds())[seed],strings=nr,path=path,anchor=anchor)
    yield 'pair_1752',row,render.render(row)[0]
    row, = (r for r in unisons.schedule() if r['scene']==11)
    yield 'unison_11',row,unisons.sound(row,'fixed')[0]
    panel.c.END = panel.END
    row, = (r for r in panel.sources(bank) if r['id']=='iop_tuba_mf_c2b2_041')
    item, = (z for z in panel.rec.read(bank/'catalog.csv') if z['id']==row['id'])
    for key,pcm,nominal,*_ in panel.prepare(bank,item,dict(row,amount=-row['amount'])):
        if key in ('quick','reverse'):
            yield row['id']+'_'+key,dict(row,hz=nominal),pcm


def replay(drivers, row, mode, pcm):
    results = []
    for exe,core in drivers:
        result = subprocess.run([exe,str(row['rate']),str(row['ref']),mode,'mic'],
                                input=pcm,capture_output=True,check=True)
        results.append(result)
    assert results[0].stdout==results[1].stdout
    out = np.loadtxt(io.BytesIO(results[0].stdout),delimiter=',')
    seen,passed = {},set()
    for line in results[1].stderr.decode().splitlines():
        data = line.split(',')
        if data[0]=='pass':
            passed.add(int(data[1]))
        else:
            seen[int(data[0])] = np.array(list(map(float,data[1:])))
    return out,seen,passed,sha(results[0].stdout)


def run(app, core, bank, out, directory):
    candidates = {arm:[build(app,core,directory/(arm+str(i)),arm=='trial',i==1)
                       for i in (0,1)] for arm in ('trial','final')}
    markers,checks = [],[]
    for name,row,pcm in signals(bank):
        for mode in render.c.MODES:
            data = {arm:replay(drivers,row,mode,pcm.tobytes()) for arm,drivers in candidates.items()}
            old, hits, accepted, old_hash = data['trial']
            final, current, confirmed, final_hash = data['final']
            assert hits.keys()==current.keys()==accepted
            assert all(np.array_equal(hits[n],current[n]) for n in hits)
            assert np.array_equal(np.delete(old,2,axis=1), np.delete(final,2,axis=1))
            checks.append(dict(signal=name, mode=mode,hz=row['hz'],rate=row['rate'],
                reference=row['ref'],pcm_sha256=sha(pcm.tobytes()),frames=len(old),
                trial_candidates=len(hits),final_confirmed=len(confirmed),
                changed_pitch_frames=int(np.sum(old[:,2]!=final[:,2])),
                trial_output=old_hash,final_output=final_hash,
                trial_core=candidates['trial'][0][1],final_core=candidates['final'][0][1]))
            for hop,values in hits.items():
                hz,gate,vel,offset = values[:4]
                levels = values[4:].reshape(4,2,3)
                prior,now = levels[:,0,:],levels[:,1,:]
                same = prior[:,1]*vel>0
                assert (hop in confirmed)==bool(np.all(same & (prior[:,0]>=1) & (prior[:,2]<=1.2)))
                a,b = old[hop-1],final[hop-1]
                assert a[0]==hop*old[0,0] and a[1]==1 and b[1]==1
                q = dict(signal=name,mode=mode,hop=hop,guide_hz=hz,gate=gate,velocity=vel,
                         adjustment_before_clamp_c=offset,trial_accepted=1,final_accepted=int(hop in confirmed),
                         trial_hz=a[2],final_hz=b[2],final_minus_trial_c=1200*np.log2(b[2]/a[2]),
                         min_previous_level_over_gate=prior[:,0].min(),
                         min_current_level_over_gate=now[:,0].min(),
                         max_previous_spread_c=prior[:,2].max(),max_current_spread_c=now[:,2].max(),
                         direction_conflict_orders=' '.join(str(i+3) for i in np.flatnonzero(~same)))
                for t,x in [('previous',prior),('current',now)]:
                    for i,(level,cents,spread) in enumerate(x,3):
                        q.update({f'{t}_{i}f_level_over_gate':level, f'{t}_{i}f_offset_c':cents,
                                  f'{t}_{i}f_spread_c':spread})
                markers.append(q)
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('bass-signals',checks),('bass-markers',markers)]:
        with (out/(name+'.csv')).open('w') as fp:
            writer = csv.DictWriter(fp,list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    print('signals',len(checks),'trial candidates',len(markers),
          'final accepted',sum(r['final_accepted'] for r in markers))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ('app','core','audio','out'):
        parser.add_argument('--'+flag,type=Path,required=True)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        run(args.app.resolve(),args.core.resolve(),args.audio,args.out,Path(folder))
