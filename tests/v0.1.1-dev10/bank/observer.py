"""Measure dev9 low-register phase disagreements without modifying the project."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp, os, time, tempfile, gzip, hashlib
from collections import Counter, defaultdict
from reference import batches, CORE, write
scratch=Path(os.environ['SCRATCH'])
dev=Path(__file__).resolve().parents[3]
base=scratch/'next/base/bank'
pcm=scratch/'next/lab/pcm'
app=Path(os.environ['APP9'])/'app/src/main/cpp'
build=scratch/'base/native'
work=scratch/'stage'
work.mkdir(exist_ok=True)
def sha(blob): return hashlib.sha256(blob).hexdigest()
def compile_observer():
    src=(app/'mono/strobe.cpp').read_text()
    a='    // Clear catch-up latch immediately once monoKalman_'
    assert src.count(a)==1
    flag="""    if(noteTrackHops_ >= 14) {
        const bool bass = prelimTarget * input_.hop_ < 3*input_.rate_;
        if (repluckClampHops_ || (!phaseAgrees && onsetActive)) touched |= 1u;
        if (!phaseAgrees && onsetActive) touched |= 2u;
        if (bass) touched |= 4u;
        if (hasValidLock && std::abs(lockCents-medCents)>8.0) {
            touched |= 8u;
            if (bass) touched |= 16u;
            if (bass && phaseAgrees) touched |= 32u;
            if (bass && prelimTarget < 68.0) touched |= 64u;
            if (bass && prelimTarget < 68.0 && phaseAgrees) touched |= 128u;
        }
    }
"""
    src='unsigned touched=0;\n'+src.replace(a,flag+a)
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
    blocks,raw=execute(work/'driver',rows)
    flags=bytes(map(int,raw.splitlines()))
    assert len(flags)==len(rows) and all(sha(b)==r['sha'] for b,r in zip(blocks,rows))
    data=bytes([len(flags)])+flags
    path.with_suffix('.tmp').write_bytes(gzip.compress(data,1,mtime=0))
    path.with_suffix('.tmp').rename(path)
    return list(flags)


def summarize(jobs):
    bygroup = defaultdict(Counter)
    rows = []
    labels = ['held','rise','low','gap','low_gap','agreed_low_gap','bass_gap','agreed_bass_gap']
    for name, selected in jobs:
        obs = gzip.decompress((work/name).read_bytes())
        assert obs[0] == len(selected)
        for r, mask in zip(selected, obs[1:], strict=True):
            vals = {k: int(bool((1 << i) & mask)) for i,k in enumerate(labels)}
            vals['bass_gap_without_agreed'] = int(vals['bass_gap'] and not vals['agreed_bass_gap'])
            meta = {k:r[k] for k in ['panel','id','family','instrument','rate','route','mode','pad']}
            rows.append(meta | vals)
            group = [('total','all'),('register','A0-B1' if r['band']=='A0-B1' else 'C2-B2')]
            for key, value in group + [(k, r[k]) for k in ['family','instrument','rate','route','mode','panel']]:
                bygroup[key, value].update(Counter(starts=1, **vals))
    assert len(rows) == 11520
    summary = [dict(axis=k, value=v, **c) for (k,v),c in sorted(bygroup.items())]
    write(scratch/'next/compact/dev9-low-gaps.csv',summary)
    write(scratch/'dev9-low-streams.csv',rows)
    print(summary[-1])


def selected():
    for name, rows in batches(base/'runs.csv.gz'):
        bass = [r for r in rows if r['band']=='A0-B1' or r['note'].endswith('2')]
        if bass:
            yield name, bass


if __name__=='__main__':
    assert not any(work.glob('*.gz')), 'Use a fresh observer directory'
    compile_observer()
    jobs = list(selected())
    start = time.monotonic()
    n = 0
    with ThreadPoolExecutor(int(os.getenv('JOBS', 4))) as ex:
        for results in ex.map(analyze, jobs):
            n += len(results)
            if n%500 < 20:
                print(n, round(time.monotonic()-start, 1), flush=True)
    summarize(jobs)
