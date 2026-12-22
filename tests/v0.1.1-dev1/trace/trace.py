"""Check native frame parity and trace host-side MONO decisions in a temporary build."""
import argparse, csv, gzip, hashlib, io, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from probes import instrument

HERE=Path(__file__).resolve().parent
TESTS=HERE.parents[1]
sys.path.insert(0,str(TESTS))
from gemini.run_suites import core_sources, compile_core, FLAGS

def sha(data):
    return hashlib.sha256(data).hexdigest()

def build(app,work):
    src=app/'app/src/main/cpp'
    copy=work/'cpp'
    shutil.copytree(src,copy)
    fields=instrument(copy)
    cxx=os.getenv('CXX','g++')
    files=core_sources(src)
    plain=work/'plain'
    plain.mkdir()
    base=compile_core(cxx,src,files,plain,2)
    altered=[]
    # Recompile only the instrumented translation units for the second link.
    for i,f in enumerate(files):
        if (src/f).read_bytes()==(copy/f).read_bytes():
            altered.append(base[i])
        else:
            obj=work/f'probe{i}.o'
            subprocess.run([cxx,*FLAGS,f'-I{copy}','-c',copy/f,'-o',obj],check=True)
            altered.append(obj)
    template=(TESTS/'real/play.cpp').read_text()
    start=template.index('void emit(')
    end=template.index('void play(')
    source=template[:start]+'} // anonymous namespace\nvoid capture(const model110::Frame&, void*);\nnamespace {\n'
    source+=template[end:template.index('int main(')].replace('n, emit, nullptr','n, capture, nullptr').replace(
        '    std::puts("sample,tracked,hz,target_hz,clarity,rms");','')
    source+=(HERE/'driver.cpp').read_text()
    driver=work/'driver.cpp'
    driver.write_text(source)
    for target,incs,objects in [('original',[f'-I{src}'],base),
                                ('instrumented',['-DMONO_DEV_TRACE',f'-I{copy}'],altered)]:
        subprocess.run([cxx,*FLAGS,*incs,driver,*objects,'-pthread','-o',work/target],check=True)
    ident=dict(compiler=subprocess.check_output([cxx,'--version'],text=True).splitlines()[0],
               flags=FLAGS,driver_sha256=sha(source.encode()),probe_sha256=sha((HERE/'probes.py').read_bytes()),
               input_sha256={str(f.relative_to(src)):sha(f.read_bytes()) for f in sorted(src.rglob('*'))
                             if f.is_file() and f.suffix in {'.cpp','.hpp','.cmake'}})
    return fields,ident

PUBLIC='sequence sample center window rms rms_db peak_db clarity clipped muted mode active matched strings detection hz target_hz cents'.split()
for j in range(1,5):
    PUBLIC += [f'ring{j}_{k}' for k in 'detection order hz target_hz cents amplitude confidence phase'.split()]
# All Frame fields, including the inactive POLY slots, enter the parity check.
for j in range(1,9):
    PUBLIC += [f'string{j}_{k}' for k in 'detection hz target_hz cents'.split()]
ARCHIVE=TESTS.parent/'validation/v0.1.0'

def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))

def save(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def play(work,fields,path,sr,mode,a4,profile,route,target):
    args=[str(path),str(sr),mode,str(a4),profile,route,str(target)]
    def run(exe):
        r=subprocess.run([work/exe,*args],capture_output=True)
        if r.returncode:
            raise RuntimeError(f'{exe} failed: {r.stderr[-256:]!r}')
        return r
    ref=run('original')
    dev=run('instrumented')
    if ref.stderr or not ref.stdout or ref.stdout!=dev.stdout:
        raise RuntimeError(f'Output parity failed: {args}')
    combined=[]
    diag=csv.reader(io.StringIO(dev.stderr.decode()))
    for row,extra in zip(csv.reader(io.StringIO(ref.stdout.decode())),diag,strict=True):
        frame=dict(zip(PUBLIC,row,strict=True))
        if extra[0]!=frame['sample']:
            raise RuntimeError('Diagnostic desynchronization')
        frame.update(zip(fields,extra[1:],strict=True))
        if frame['analysis_sample'] and frame['analysis_sample']!=frame['sample']:
            raise RuntimeError('Stale diagnostic fields')
        combined.append(frame)
    return combined,sha(ref.stdout)

def controls():
    for note,base,a4,sr in [('A2',99.13,390,44100),('A4',442.18,440,48000),('A6',1952.5,490,48000)]:
        t=np.arange(int(2.2*sr))/sr
        for shape in ['reverse','dip','rise']:
            curve=[0,-20,12] if shape=='reverse' else [0,3,15]
            change=np.interp(t,[.86,1.1,1.39],curve)
            env=.03*np.clip((t-.24)*60,0,1)
            if shape=='dip':
                env*=1.0-.977*np.exp(-((t-1.28)/.083)**2)
            if shape=='rise':
                env*=.06+.94*np.clip((t-1.27)/.002,0,1)
            ph=np.cumsum(2*np.pi*base*np.exp2(change/1200)/sr)
            data=env*(np.sin(ph)+(.38*np.sin(2*ph)+.26*np.sin(3*ph+.43) if shape!='rise' else 0.))
            for mode in ['standard','prostrong','basicstrong']:
                for profile in ['auto','lock','preset','pickup']:
                    yield dict(group='synth',id=note,path=shape,base=base,stop=1.39,sr=sr,mode=mode,
                               a4=a4,profile=profile,route='direct',target=base),data.astype('<f4').tobytes()

def recorded(audio):
    import importlib.util
    spec=importlib.util.spec_from_file_location('legacy_motion',TESTS/'motion9/recorded/run.py')
    r=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    ids=read(ARCHIVE/'motion/rec/manifest.csv')
    trials={(z['id'],z['path'],z['mode']):z for z in read(ARCHIVE/'motion/rec/trials.csv')}
    for i,c in enumerate(ids):
        _,up,sr=r.load(c,audio)
        for path,curve in r.paths(c,i):
            if path=='control':
                continue
            data=r.render(up,sr,curve)[0].tobytes()
            for m in r.MODES:
                if sha(data)!=trials[c['id'],path,m]['pcm_sha256']:
                    raise RuntimeError('Legacy short PCM hash mismatch')
                yield dict(group='short',id=c['id'],path=path,base=440*2**((int(c['midi'])-69)/12),
                           stop=r.LEAD+curve[-2][0],sr=sr,mode='basicstrong' if m=='strong' else m,
                           a4=440,profile='auto',route='direct',target=0),data
    import soundfile as sf
    from scipy.signal import resample_poly
    from math import gcd
    catalog={z['id']:z for z in read(audio/'catalog.csv')}
    for j,z in enumerate(read(TESTS/'release18/prestudy/results/late-queue.csv')):
        sr=int(z['rate'])
        c=catalog[z['id']]
        path=audio/c['clip']
        if sha(path.read_bytes())!=c['clip_sha256']:
            raise RuntimeError('Changed tail input file')
        x,rate=sf.read(path)
        g=gcd(rate,sr)
        y=resample_poly(x,sr//g,rate//g,window=('kaiser',8.6))
        if z['route']=='mic':
            y*=10**(-42/20)
        yield dict(group='tail',id=c['id'],path=str(j),base=440*2**((int(c['midi'])-69)/12),
                   stop=0,sr=sr,mode='basicstrong' if z['mode']=='strong' else z['mode'],a4=440,
                   profile='auto',route=z['route'],target=0),y.astype('<f4').tobytes()

def measure(work,fields,ident,out,inputs,workers=1):
    out.mkdir(parents=True,exist_ok=True)
    summary=[]
    keys=['trial','after_ms']+PUBLIC[:50]+fields
    blob=io.StringIO()
    w=csv.DictWriter(blob,keys,lineterminator='\n',extrasaction='ignore')
    w.writeheader()
    def replay(item):
        case,data=item
        with tempfile.TemporaryDirectory(dir=work) as d:
            path=Path(d)/'test.f32'
            path.write_bytes(data)
            frames,digest=play(work,fields,path,*(case[k] for k in ('sr','mode','a4','profile','route','target')))
        return case,sha(data),frames,digest
    def results():
        from itertools import islice
        stream=iter(inputs)
        with ThreadPoolExecutor(workers) as pool:
            while batch:=list(islice(stream,workers*8)):
                yield from pool.map(replay,batch)
    for j,(case,pcm_digest,frames,digest) in enumerate(results()):
        n=sum(bool(f['analysis_sample']) for f in frames)
        if not n and case['group']=='synth':
            raise RuntimeError('Synthetic trace missed all MONO probes')
        def count(key):
            return sum(float(f[key] or 0)!=0 for f in frames)
        for f in frames:
            w.writerow(dict(trial=j,after_ms=round(1000*(int(f['sample'])/case['sr']-case['stop']),4),**f))
        row=dict(trial=j,**case,pcm_sha256=pcm_digest,matched_output_sha256=digest,hops=len(frames),
                 analysed=n,tracked=sum(f['detection']=='1' for f in frames),
                 limits=sum(bool(f['raw_c']) and f['raw_c']!=f['limited_c'] for f in frames),
                 rearm=count('rearm'),common_null=count('common_null'),checked=count('carrier_stage'),
                 against_motion=count('against_motion'),landing=count('landing_c'),
                 dip=count('dip_applied_hz'),motion=count('motion_applied_hz'))
        summary.append(row)
        if j%100==99:
            print('verified',j+1,flush=True)
    if not summary:
        raise RuntimeError('No input cases')
    save(out/'streams.csv',summary)
    (out/'frames.csv.gz').write_bytes(gzip.compress(blob.getvalue().encode(),compresslevel=5,mtime=0))
    ident.update(identical_streams=len(summary),matched_frames=sum(z['hops'] for z in summary),
                 probes=fields,public_columns=PUBLIC,numpy=np.__version__)
    (out/'build.json').write_text(json.dumps(ident,indent=2)+'\n')
    print('Parity passed for',ident['matched_frames'],'frames on',ident['identical_streams'],'streams.')

def main():
    from itertools import chain
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--audio',type=Path,help='Add the short and decay recordings')
    group.add_argument('--pcm',type=Path,help='Trace one headerless mono float32 stream instead')
    p.add_argument('--workers',type=int,default=1,choices=[1,2])
    p.add_argument('--rate',type=int,default=48000)
    p.add_argument('--mode',choices=['standard','basicstrong','prostrong'],default='standard')
    p.add_argument('--profile',choices=['auto','preset','pickup','lock'],default='auto')
    p.add_argument('--route',choices=['direct','mic'],default='direct')
    p.add_argument('--a4',type=float,default=440)
    p.add_argument('--target',type=float,default=440)
    p.add_argument('--stop',type=float,default=0.,help='Seconds into custom PCM')
    a=p.parse_args()
    cases=controls()
    if a.audio:
        cases=chain(cases,recorded(a.audio))
    if a.pcm:
        cases=[(dict(group='external',id='custom',path='custom',base=a.target,stop=a.stop,sr=a.rate,
                     mode=a.mode,a4=a.a4,profile=a.profile,route=a.route,target=a.target),a.pcm.read_bytes())]
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        fields,ident=build(a.app.resolve(),work)
        measure(work,fields,ident,a.out,cases,a.workers)

if __name__=='__main__': main()
