"""Measure host thread cost and deadline crossings on the paired 48 kHz replay."""
import argparse, csv, hashlib, subprocess, tempfile, gzip, io
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent


def gain(pcm, tmp):
    data = (HERE.parents[1]/'real/play.cpp').read_text()
    stub = data[:data.index('void emit(')] + """}
int main(int argc, char** argv) {
    if (argc != 2) return 1;
    std::ifstream in(argv[1],std::ios::binary);
    float pcm[256], g=15.5f;
    int hold=0;
    while (in.read(reinterpret_cast<char*>(pcm),sizeof(pcm))) {
        float peak=0;
        for (float v: pcm) peak=std::max(peak,std::abs(v));
        g=applySmoothPreGainBlock(pcm,256,g,15.5f,peak,hold);
        if (std::fwrite(pcm,sizeof(pcm),1,stdout)!=1) return 2;
    }
}
"""
    (tmp/'gain.cpp').write_text(stub)
    info, = csv.DictReader((HERE.parents[1]/'release12/kalimba/inputs.csv').open())
    assert hashlib.sha256(pcm.read_bytes()).hexdigest()==info['pcm_sha256']
    assert pcm.stat().st_size % 1024 == 0


def measure(a):
    a.out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        gain(a.pcm, tmp)
        for name, app, build in [('v012', a.old, a.left), ('v013', a.new, a.right)]:
            flags = ['g++', '-std=c++17', '-O3', '-I'+str(app/'app/src/main/cpp')]
            subprocess.run([*flags, HERE.parents[1]/'release12/cost/cost.cpp', build/'core.a', '-pthread','-o',tmp/name], check=True)
        subprocess.run([*flags, tmp/'gain.cpp','-o', tmp/'gain'], check=True)
        f = tmp/'gained.f32'
        with f.open('wb') as out:
            subprocess.run([tmp/'gain', a.pcm], stdout=out, check=True)
        assert f.stat().st_size == a.pcm.stat().st_size
        jobs = [('standard','v012'),('standard','v013'),('strong','v013'),('strong','v012')]
        if a.reverse:
            jobs.reverse()
        for i,(mode, version) in enumerate(jobs):
            result = subprocess.check_output([tmp/version, str(int(mode=='strong')), f])
            (a.out/f'{version}-{mode}.csv.gz').write_bytes(gzip.compress(result,mtime=0))
            print(mode, version, flush=True)


def summarize(source, out):
    data = []
    for p in sorted(source.glob('v01?-*.csv.gz')):
        version, mode = p.name.split('.')[0].split('-')
        t = np.loadtxt(io.BytesIO(gzip.decompress(p.read_bytes())),delimiter=',',skiprows=1)
        assert len(t)==4058 and np.array_equal(t[:,0],1+np.arange(len(t)))
        cpu, wall, allocations, size = t[:,1:].T
        limit = 1000 * 1144 / 48000
        data.append(dict(version=version,mode=mode,hops=len(cpu),mono_bytes=int(size[0]),
                         new_calls=int(allocations.sum()),thread_mean_ms=round(cpu.mean(),4),
                         thread_median_ms=round(np.median(cpu),4),thread_p95_ms=round(np.percentile(cpu,95),4),
                         thread_p99_ms=round(np.percentile(cpu,99),4),thread_max_ms=round(cpu.max(),4),
                         thread_over=int((cpu>limit).sum()),wall_over=int((wall>limit).sum())))
    assert len(data)==4
    out.mkdir(exist_ok=True,parents=True)
    with (out/'summary.csv').open('w',newline='') as dst:
        w=csv.DictWriter(dst,fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('old','new','left','right','pcm','rescore'):
        p.add_argument('--'+key,type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--reverse',action='store_true',help='Measure in reverse order')
    args=p.parse_args()
    if not args.rescore:
        measure(args)
    summarize(args.rescore or args.out, args.out)
