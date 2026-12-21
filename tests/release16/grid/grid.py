"""Source-balanced off-grid checks of the native MONO core. Run with assertions."""
import argparse, csv, gzip, hashlib, io, json, math, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.signal import resample_poly, firwin, fftconvolve
from scipy.ndimage import map_coordinates
import soundfile as sf

HERE = Path(__file__).resolve().parent
TESTS = HERE.parents[1]
MODES = ('standard','prostrong','basic')
SHIFT = dict(fine=(.5,1,2,3,5), regular=(10,20,30,40), edge=(48,49,49.9,50,50.1,51,52),
             wide=(65,80,100,150,200))
REFS = (390,415,432,440,442,466,490)

def sha(x):
    return hashlib.sha256(x if isinstance(x,bytes) else x.read_bytes()).hexdigest()

def dump(path, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def load(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def compile_driver(a):
    # Keep release 6 gain simulation, frame capture, and input block size intact.
    driver=(TESTS/'real/play.cpp').read_text().split('int main(')[0]+r'''
int main() try {
    int m, rate;
    double ref;
    std::string path;
    while(std::cin >> m >> rate >> ref) {
        if (std::cin.get() != '\t' || !std::getline(std::cin,path))
            throw std::runtime_error("bad job");
        model110::Config c;
        c.sampleRate=rate;
        c.mode=model110::Mode::mono;
        c.inputProfile=model110::InputProfile::mic;
        c.noiseSuppression=m ? model110::NoiseSuppression::strong : model110::NoiseSuppression::standard;
        c.gateDbfs=m==2 ? -68.0 : -66.0;
        c.responseMode=model110::ResponseMode::standard;
        c.referenceHz=ref;
        c.stringCount=0;
        c.lockedTargetHz=0;
        c.monoSnapRangeCents=0;
        play(path,c,true);
        std::putchar('\n');
    }
    return std::cin.eof()?0:2;
} catch(const std::exception& e) {
    std::fprintf(stderr,"%s\n",e.what());
    return 1;
}
'''
    source=a.work/'grid.cpp'
    source.write_text(driver)
    exe=a.work/'grid'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I',
                    a.app/'app/src/main/cpp',source,a.core,'-pthread','-o',exe],check=True)
    return exe

def source(c,root):
    p=root/c['clip']
    assert sha(p)==c['clip_sha256']
    x,s=sf.read(p)
    assert s==int(c['sr']) and x.ndim==1
    return x,s,int(c['onset_clip_sample'])

def guide(c,root):
    x,s,at=source(c,root)
    key=440*2**((int(c['midi'])-69)/12)
    def line(begin,end):
        y=x[at+round(begin*s):at+round(end*s)]
        n=131072
        spec=np.abs(np.fft.rfft(np.hanning(len(y))*y,n))
        j=round(.95*key*n/s)
        j+=np.argmax(spec[j:round(1.05*key*n/s)])
        l,z,r=np.log(np.maximum(spec[j-1:j+2],1e-25))
        return (j+.5*(l-r)/(l-2*z+r))*s/n
    f=line(.08,.40)
    drift=max(abs(1200*math.log2(line(b,e)/f)) for b,e in ((.08,.25),(.23,.40)))
    return f,drift,1200*math.log2(f/key)

def choose(root):
    rows=load(root/'catalog.csv')
    keep=[r for r in rows if not r['review'] and float(r['available_ms'])>650 and
          43<=int(r['midi'])<=102 and float(r['prominence_db'])>=21 and
          float(r['line_db_relative'])>=-12 and abs(float(r['ref_delta_c']))<22]
    selected=[]
    for family in sorted({r['family'] for r in keep}):
        used=set()
        for lo,hi in ((43,60),(61,78),(79,102)):
            def key(r):
                dist=max(0,lo-int(r['midi']),int(r['midi'])-hi)
                return (dist,r['instrument'] in used,sha(('016-grid-'+r['id']).encode()))
            for c in sorted((r for r in keep if r['family']==family and r['id'] not in used),key=key):
                f,drift,delta=guide(c,root)
                if drift<8 and abs(delta)<25:
                    used.update((c['instrument'],c['id']))
                    selected.append(dict(id=c['id'],family=family,instrument=c['instrument'],midi=c['midi'],
                                         guide_hz=f,drift_c=round(drift,5),offset_c=round(delta,5),
                                         sha256=c['clip_sha256']))
                    break
            else:
                raise ValueError(family)
    assert len(selected)==24
    return selected

def render(x,s,at,rate,ratio):
    # Center a symmetric low-pass filter before speeding up, then interpolate
    # an oversampled source at the exact analytic ratio.
    if rate/ratio<s:
        b=firwin(161,.95*rate/(s*ratio),window=('kaiser',8.6))
        x=fftconvolve(x,b,mode='same')
    y=resample_poly(x,4,1,window=('kaiser',8.6))
    pos=4*(at+(np.arange(rate)-rate//2)*s*ratio/rate)
    out=map_coordinates(y,[pos],order=3,mode='constant',cval=0.)
    return (out/max(1.,np.max(np.abs(out))/.999)).astype('<f4')

def plan(a):
    chosen=choose(a.audio)
    dump(a.out/'sources.csv',chosen)
    catalog={r['id']:r for r in load(a.audio/'catalog.csv')}
    jobs=[]
    def add(c,kind,rate,ref,det,aim,pcm):
        path=a.work/f'{len(jobs)}.f32'
        data=pcm.tobytes()
        if not path.exists() or sha(path)!=sha(data):
            path.write_bytes(data)
        jobs.append(dict(case=len(jobs),kind=kind,id=c['id'],family=c['family'],rate=rate,
                         ref=ref,detune_c=det,aim_hz=aim,sha256=sha(data)))
    for i,c in enumerate(chosen):
        x,s,at=source(catalog[c['id']],a.audio)
        f=c['guide_hz']
        rate=(44100,48000)[i%2]
        pcm=render(x,s,at,rate,1)
        refs=range(390,491) if i%3==1 else REFS
        for ref in refs:
            add(c,'held',rate,ref,'',f,pcm)
        ref=(390,440,490)[(i%3+i//3)%3]
        key=ref*2**((int(c['midi'])-69)/12)
        cases=[('on',0)]
        for kind,mags in SHIFT.items():
            for j,d in enumerate(mags):
                if j%3==i%3:
                    cases.extend(((kind,-d),(kind,d)))
        rng=np.random.default_rng(110016+i)
        cases.extend(('random',round(float(v),6)) for v in rng.uniform(-200,200,4))
        for kind,d in cases:
            aim=key*2**(d/1200)
            add(c,kind,rate,ref,d,aim,render(x,s,at,rate,aim/f))
    for i,(rate,ref,midi) in enumerate(((44100,390,45),(48000,440,69),(48000,442,88),(44100,490,103))):
        c=dict(id=f'control_{i}',family='Synthetic')
        t=(np.arange(rate)-rate//2)/rate
        env=np.clip(t/.008,0,1)*.01
        for d in (0,*[v for ds in SHIFT.values() for m in ds for v in (-m,m)]):
            aim=ref*2**((midi-69)/12+d/1200)
            w=2*np.pi*aim*t
            wave=env*(np.sin(w)+.36*np.sin(2*w+.31)+.14*np.sin(3*w-.18))
            add(c,'synth',rate,ref,d,aim,wave.astype('<f4'))
    dump(a.out/'plan.csv',jobs)
    return jobs

def replay(a,exe,jobs):
    def group_rows(start):
        rows=[]
        group=jobs[start:start+24]
        req=''.join(f"{m} {q['rate']} {q['ref']}\t{a.work}/{q['case']}.f32\n" for q in group for m in range(3))
        raw=subprocess.run([exe],input=req,check=True,text=True,capture_output=True).stdout
        chunks=raw.strip().split('\n\n')
        assert len(chunks)==len(group)*3
        for k,chunk in enumerate(chunks):
            q=group[k//3]
            v=np.loadtxt(io.StringIO(chunk),delimiter=',',skiprows=1)
            assert v.shape[1]==6 and np.all(np.isfinite(v)) and np.all((v[:,2]>0)==v[:,1])
            rate=int(q['rate'])
            w=v[v[:,0]>=rate//2]
            assert len(w)>=20
            rows.append(dict(case=q['case'],mode=MODES[k%3],native_sha256=sha(chunk.encode()),
                        times=' '.join(str(int(t)) for t in w[:,0]),
                        hz=' '.join(str(float(t)) for t in w[:,2]),
                        target=' '.join(str(float(t)) for t in w[:,3])))
        if start%120==0:
            print(start,len(jobs),flush=True)
        return rows
    with ThreadPoolExecutor(max_workers=getattr(a,'workers',1)) as workers:
        rows=[row for batch in workers.map(group_rows,range(0,len(jobs),24)) for row in batch]
    path=a.out/(a.tag+'-frames.csv')
    dump(path,rows)
    path.with_suffix('.csv.gz').write_bytes(gzip.compress(path.read_bytes(),mtime=0))
    path.unlink()
    (a.out/(a.tag+'-metadata.json')).write_text(json.dumps(dict(core=sha(a.core),driver=sha(exe),
         plan=sha(a.out/'plan.csv'),sources=sha(a.out/'sources.csv'),trials=len(rows)),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('audio','app','work','out','core'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--tag',required=True,choices=('v015','v016'))
    p.add_argument('--workers',type=int,default=1)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    a.work.mkdir(exist_ok=True,parents=True)
    exe=compile_driver(a)
    if a.tag=='v015' or not (a.work/'0.f32').exists():
        jobs=plan(a)
    else:
        jobs=load(a.out/'plan.csv')
    assert all(sha(a.work/f"{q['case']}.f32")==q['sha256'] for q in jobs)
    if a.tag=='v016':
        old=json.loads((a.out/'v015-metadata.json').read_text())
        assert old['plan']==sha(a.out/'plan.csv') and old['sources']==sha(a.out/'sources.csv')
    replay(a,exe,jobs)
