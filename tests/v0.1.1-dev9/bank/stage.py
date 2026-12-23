"""Identify dev8 inputs that can reach a localized MONO change before the first divergence."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp, os, time, tempfile, gzip, hashlib
from reference import batches, CORE
scratch=Path(os.environ['SCRATCH'])
dev=Path(__file__).resolve().parents[3]
base=scratch/'next/base/bank'
pcm=scratch/'next/lab/pcm'
app=Path(os.environ['APP8'])/'app/src/main/cpp'
build=scratch/'base/native'
work=scratch/'stage'
work.mkdir(exist_ok=True)
def sha(blob): return hashlib.sha256(blob).hexdigest()
def compile_observer():
    src=(app/'mono/settling.cpp').read_text()
    a='        // A fast reversal can finish during either step of this run.'
    b='    const double gate = hop.baseGate;\n    if (!hop.hardPluckOnset && noteTrackHops_ >= 24'
    c='        shift = std::clamp(0.65 * root.offset, -0.95, 0.95);'
    assert src.count(a)==src.count(b)==src.count(c)==1
    flag="""    if (!continuing && motionOutputHz_ <= 0.0 && hop.turnSupported && !hop.hardPluckOnset &&
        noteTrackHops_ >= 15 && guide * n >= 5.0 * input_.rate_ && std::abs(lag) < 3.0 &&
        std::abs(monoKalman_.vel) >= 5.0 && (repluckClampHops_ > 0 || hop.onsetActive)) {
        touched |= 2u;
        if (repluckClampHops_ > 0) touched |= 4u;
        if (hop.onsetActive) touched |= 8u;
        if (lag * monoKalman_.vel < 0.) touched |= 16u;
    }
"""
    src='unsigned touched=0;\n'+src.replace(a,'        touched |= 1u;\n'+a).replace(c,'        touched |= 32u;\n'+c).replace(b,flag+b)
    (work/'observer.cpp').write_text(src)
    h=(dev/'tests/v0.1.1-dev2/reversals/jobs.cpp').read_text().replace('../../real/play.cpp',str(dev/'tests/real/play.cpp'))
    pin='        play(file, c, stage == "mic");'
    assert h.count(pin)==1
    (work/'driver.cpp').write_text('extern unsigned touched;\n'+h.replace(pin,'        touched=0;\n'+pin+'\n        std::fprintf(stderr,"%u\\n",touched);'))
    assert sha((build/'core.a').read_bytes())==CORE
    sp.run(['g++','-O3','-std=c++17','-I'+str(app),work/'observer.cpp',work/'driver.cpp',build/'core.a','-pthread','-o',work/'driver'],check=True)

def execute(exe, rows):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        inputs=[]
        for i,r in enumerate(rows):
            name=pcm/'{id}-{rate}-{route}'.format(**r)
            if int(r['pad']):
                buf=bytes(4*int(r['pad']))+name.read_bytes()
                name=Path(tmp)/str(i)
                name.write_bytes(buf)
            mode='basic' if r['mode']=='strong' else r['mode']
            inputs.append(f"{r['rate']} 440 {mode} {r['route']}\t{name}\n")
        run=sp.run([exe],input=''.join(inputs).encode(),capture_output=True,check=True)
    blocks=run.stdout.strip().split(b'\n\n')
    assert len(rows)==len(blocks)
    return blocks,run.stderr

def analyze(job):
    name,rows=job
    path=work/name
    if path.exists():return list(gzip.decompress(path.read_bytes())[1:1+len(rows)])
    if (work/'stop').exists():return []
    blocks,raw=execute(work/'driver',rows)
    flags=bytes(map(int,raw.splitlines()))
    assert len(flags)==len(rows) and all(sha(b)==r['sha'] for b,r in zip(blocks,rows))
    data=bytes([len(flags)])+flags+b'\n\n'.join(blocks)
    path.with_suffix('.tmp').write_bytes(gzip.compress(data,1,mtime=0))
    path.with_suffix('.tmp').rename(path)
    return list(flags)

if __name__=='__main__':
    compile_observer()
    start=time.monotonic()
    jobs=list(batches(base/'runs.csv.gz'))
    if 'STAGE_BATCHES' in os.environ:
        jobs=jobs[:int(os.environ['STAGE_BATCHES'])]
    n=0
    bits=[0]*6
    with ThreadPoolExecutor(int(os.getenv('JOBS',5))) as ex:
        for results in ex.map(analyze,jobs):
            n+=len(results)
            for i in range(6):bits[i]+=sum((x>>i)&1 for x in results)
            if results and n%500<20:print(n,bits,round(time.monotonic()-start,1),flush=True)
    print(n,bits,round(time.monotonic()-start,1),flush=True)
