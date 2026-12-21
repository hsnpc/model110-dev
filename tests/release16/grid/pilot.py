"""Offline experiment on v015 HMM binning. This variant is not a release core."""
import argparse, gzip, json, shutil, subprocess
from pathlib import Path
from types import SimpleNamespace
from grid import compile_driver, replay, sha
from score import aggregate, dump, load, measured, paired, references, score

def simulate(a):
    a.work.mkdir(exist_ok=True,parents=True)
    baseline=json.loads((a.out/'v015-metadata.json').read_text())
    assert sha(a.core)==baseline['core']
    assert sha(a.out/'plan.csv')==baseline['plan']
    for f in ('plan.csv','sources.csv'):
        shutil.copy(a.out/f,a.work/f)
    jobs=load(a.out/'plan.csv')
    for r in jobs:
        x=a.cache/(r['case']+'.f32')
        assert sha(x)==r['sha256']
    source=a.app/'app/src/main/cpp'
    native=(source/'mono/mono_engine.cpp').read_text()
    initial='std::log2(std::max(1.0, hz) / ctx_.config_.referenceHz)'
    clamp='std::clamp(midi, firstChromaticMidi, lastChromaticMidi) - 7'
    assert native.count(initial)==native.count(clamp)==1
    trial=native.replace(initial,'std::log2(std::max(1.0, hz) / 440.0)').replace(
        clamp,'std::clamp(midi - 7, 1, CausalPitchHmm::kMaxVoices)')
    unit=a.work/'engine.cpp'
    unit.write_text(trial)
    compile_driver(a)
    exe=a.work/'pilot'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I',source,
                   a.work/'grid.cpp',unit,a.core,'-pthread','-o',exe],check=True)
    replay(SimpleNamespace(out=a.work,tag='pilot-hmm',core=a.core,work=a.cache),exe,jobs)
    shutil.copy(a.work/'pilot-hmm-frames.csv.gz',a.out/'pilot-hmm-frames.csv.gz')

def analyze(root):
    plan=load(root/'plan.csv')
    tables=[]
    blocks=[]
    for variant in ('v015','pilot-hmm'):
        f=load(root/(variant+'-frames.csv.gz'))
        rows=score(plan,f)
        measured(rows,load(root/'render-audit.csv'))
        references(rows,f,plan)
        tables.append(rows)
        blocks.append(f)
    dump(root/'pilot-hmm-summary.csv',aggregate(tables[1]))
    dump(root/'pilot-hmm-paired.csv',paired(*tables))
    print('Trials with any Hz change',sum(a['hz']!=b['hz'] for a,b in zip(*blocks)))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('app','core','cache','work','out'):
        p.add_argument('--'+name,type=Path,required=name=='out')
    a=p.parse_args()
    if a.app: simulate(a)
    analyze(a.out)
