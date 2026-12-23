"""Screen dev10 publications on a temporary build. The production drivers are separate."""
import os,sys,hashlib,gzip,time,subprocess as sp,tempfile,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
tests=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(tests/'v0.1.1-dev10/bank'))
from reference import batches,REF
work=Path(os.environ['SCRATCH'])/'prepass'
work.mkdir(exist_ok=True)
root=work.parent/'next'
pcm=root/'lab/pcm'
app=Path(os.environ['APP10'])/'app/src/main/cpp'
core=Path(os.environ['CORE10'])
assert hashlib.sha256(core.read_bytes()).hexdigest()==json.loads((REF.parent.parent/'v0.1.1-dev10/bank/coverage.json').read_text())['dev10_core']
def build():
    s=(app/'mono/strobe.cpp').read_text()
    t=(app/'mono/mono_engine.cpp').read_text()
    s='unsigned touched=0;\n'+s
    t='extern unsigned touched;\n'+t
    def mark(src,target,flag):
        assert src.count(target)==1
        return src.replace(target,flag+'\n    '+target)
    s=mark(s,'    const auto previous = partialEstimate_;','    touched |= 1;')
    s=mark(s,'        partialEstimate_ = {input_.end_', '        touched |= split ? 2 : 4;')
    s=mark(s,'        const double anchor = extending ?','        touched |= 8;')
    s=mark(s,'        if (count >= 4) consider(0.55', '        touched |= 16;')
    t=mark(t,'        published.mono = tracked(partialEstimate_.hz,', '        touched |= partialEstimate_.split ? 32 : 64;')
    (work/'s.cpp').write_text(s)
    (work/'t.cpp').write_text(t)
    h=(tests/'v0.1.1-dev2/reversals/jobs.cpp').read_text().replace('../../real/play.cpp',str(tests/'real/play.cpp'))
    pin='        play(file, c, stage == "mic");'
    assert h.count(pin)==1
    (work/'driver.cpp').write_text('extern unsigned touched;\n'+h.replace(pin,'        touched=0;\n'+pin+'\n        std::fprintf(stderr,"%u\\n",touched);'))
    sp.run(['g++','-O3','-std=c++17','-I'+str(app),work/'s.cpp',work/'t.cpp',work/'driver.cpp',core,'-pthread','-o',work/'driver'],check=True)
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


def sha(block):
    return hashlib.sha256(block).hexdigest()
def process(job):
    if (work/'stop').exists() or (work/job[0]).exists():return []
    return analyze(job)
if __name__=='__main__':
    build()
    jobs=list(batches(root/'base/bank/runs.csv.gz'))
    if len(sys.argv)>1:
        from reference import read
        requested={r["batch"] for r in read(Path(sys.argv[1]))}
        jobs=[j for j in jobs if j[0] in requested]
    t=time.monotonic()
    n=0
    with ThreadPoolExecutor(int(os.getenv('JOBS',4))) as pool:
        for x in pool.map(process,jobs):
            if not x:continue
            n+=len(x)
            if n%500<20 or any(z&126 for z in x):print(n,round(time.monotonic()-t,1),x,flush=True)
    print(n,'screened')
