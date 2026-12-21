"""Run the v0.0.16 extreme-bass and target-boundary stress panel."""
import argparse
from pathlib import Path
import csv, hashlib, io, json, subprocess
import numpy as np
import soundfile as sf
from scipy import signal
from fractions import Fraction

HERE = Path(__file__).resolve().parent
SOURCES = ('meta_021_2', 'kw_021_H', 'iowa_bass_arco_ff_sulc_c1', 'iowa_bass_pizz_ff_sulc_c1',
           'plk_bas_028_001', 'iowa_tuba_ff_c1', 'orch_organloud_036_loud_655578',
           'iowa_bassoon_ff_bb1', 'orch_marimba_041_loud_c5cb5c', 'plk_acc_047_001')
RATES = (44100, 48000)
PROFILES = ('standard', 'prostrong', 'basic', 'pickup')
KEYS = 'C0 C#0 D0 D#0 E0 F0 F#0 G0 G#0'.split()
MODES = ('raw', 'hp', 'no1', 'no123')
REFS = (390, 440, 490)
PAD = 0.25
DURATION = 1.
MAIN = r"""
int main() {
    int sr, profile;
    double ref, target;
    std::string path, route;
    while (std::cin >> sr >> ref >> profile >> route >> target) {
        if (std::cin.get() != '\t' || !std::getline(std::cin, path)) return 4;
        model110::Config config;
        config.sampleRate = sr;
        config.referenceHz = ref;
        config.inputProfile = profile == 3 ? model110::InputProfile::pickup : model110::InputProfile::mic;
        config.noiseSuppression = (profile==1 || profile==2) ? model110::NoiseSuppression::strong
                                                           : model110::NoiseSuppression::standard;
        config.gateDbfs = profile==2 ? -68. : -66.;
        if (route=="preset") {
            config.stringCount = 2;
            config.targetsHz[0] = target;
            config.targetsHz[1] = target * (target < 100 ? 2 : 0.5);
            config.monoSnapRangeCents = 120.;
        } else if (route=="lock") {
            config.lockedTargetHz = target;
            config.monoSnapRangeCents = 120.;
        }
        play(path, config, false);
        std::putchar('\n');
    }
    return std::cin.eof() ? 0 : 3;
}
"""
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,rows):
    with path.open('w', newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
def ratio(cents):
    return 2.0**(cents/1200)
def source(a,row):
    path=a.audio/row['clip']
    assert sha(path)==row['clip_sha256']
    x,sr=sf.read(path)
    assert x.ndim==1 and sr==int(row['sr']) and not row['review']
    guide=440*2**((int(row['midi'])-69)/12)*ratio(float(row['ref_delta_c']))
    return x,sr,int(row['onset_clip_sample']),guide
def transpose(src,sr,aim,preserve):
    x,rate,start,guide=src
    r=aim/guide
    if preserve:
        # Keep the recorded duration. Onset alignment is approximate for this secondary stress panel.
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-threads','1','-filter_threads','1',
             '-f','f32le','-ar',str(rate),'-ac','1','-i','-','-filter:a',f'rubberband=pitch={r}',
             '-ar',str(sr),'-f','f32le','-']
        raw=subprocess.check_output(cmd,input=x.astype('<f4').tobytes())
        y=np.frombuffer(raw,'<f4').astype(float)
        on=round(start*sr/rate)
        offset=0.
    else:
        f=Fraction(sr/(rate*r)).limit_denominator(4096)
        up,dn=f.numerator,f.denominator
        offset=1200*np.log2(sr*dn/(rate*up*r))
        assert abs(offset)<.05
        y=signal.resample_poly(x,up,dn,window=('kaiser',8.6))
        on=round(start*up/dn)
    return y,on,offset
def shape(x,on,sr,aim,mode):
    # Normalize only before frequency-selective attenuation. The removed bass energy stays lost.
    i=round(sr*PAD)
    j=round(sr*DURATION)
    x=x*(.05/np.max(np.abs(x[on-i:on+j])))
    if mode=='hp':
        y=signal.sosfilt(signal.butter(2,85,fs=sr,btype='highpass',output='sos'),x)
    elif mode=='no1' or mode=='no123' or mode.startswith('cut'):
        # Suppress bins with a half-cosine crossover placed between harmonics.
        n=3 if mode=='no123' else 1
        floor=0 if mode.startswith('no') else 10**(-int(mode[3:])/20)
        spec=np.fft.rfft(x)
        u=(np.fft.rfftfreq(len(x),1/sr)/aim-n-.25)/.5
        spec*=floor+(1-floor)*.5*(1-np.cos(np.pi*np.clip(u,0,1)))
        y=np.fft.irfft(spec,n=len(x))
    else:y=x
    assert on>=i and 0<on<len(y)
    return np.pad(y[on-i:on+j],(0,max(0,on+j-len(y))))
def generate(a):
    catalog={q['id']:q for q in read(a.audio/'catalog.csv')}
    rows=[]
    def put(panel,id_,fam,key,ref,sr,cents,kind,err,pcm,routes=('auto',)):
        assert len(pcm)==round((DURATION+PAD)*sr) and np.isfinite(pcm).all() and max(abs(pcm.min()),abs(pcm.max()))<=.999
        data=pcm.astype('<f4').tobytes()
        file=f'{len(rows):04}.f32'
        (a.work/file).write_bytes(data)
        label=ref*2**((key-69)/12)
        aim=label*ratio(cents+err)
        for route in routes:
            rows.append(dict(file=file,panel=panel,id=id_,family=fam,midi=key,ref=ref,sr=sr,
                             cents=cents,shape=kind,render_error_c=round(float(err),6),route=route,
                             label=label,aim=aim,pcm_sha256=hashlib.sha256(data).hexdigest()))
    for sid in SOURCES:
        row=catalog[sid]
        src=source(a,row)
        for k in range(9):
            # Rotate the reference and rate within each key, holding each clip/key pair constant across treatments.
            ref=REFS[(k+SOURCES.index(sid))%3]
            sr=RATES[(k+SOURCES.index(sid))%2]
            key=12+k
            cents=(0,-19,13)[(k+SOURCES.index(sid)//3)%3]
            aim=ref*2**((key-69)/12)*ratio(cents)
            for preserve in ([False,True] if k in (0,4,8) else [False]):
                y,on,err=transpose(src,sr,aim,preserve)
                modes=('raw',) if preserve else MODES+(('cut10','cut20','cut40') if k==0 else ())
                for mode in modes:
                    pcm=shape(y,on,sr,aim,mode)
                    put('fixed_time' if preserve else 'varispeed',sid,row['family'],key,ref,sr,cents,mode,err,pcm)
    for ref in REFS:
        sr=48000
        t=np.arange(round(sr*(PAD+DURATION)))/sr-PAD
        env=np.clip(t/.012,0,1)
        for key in (12,108):
            for cents in (-60,-55,0,55,60):
                hz=ref*2**((key-69)/12)*ratio(cents)
                phi=2*np.pi*hz*t
                for kind in (('root','series','no1','no123') if key==12 else ('root','series')):
                    orders={'root':[1],'series':range(1,11),'no1':range(2,11),'no123':range(4,11)}[kind]
                    z=sum(np.cos(phi*h+h**2*.4)/np.sqrt(h) for h in orders if hz*h<sr*.45)
                    put('boundary','synthetic','control',key,ref,sr,cents,kind,0.,.05*env*z,
                        ('auto','preset','lock') if kind=='series' else ('auto',))
    save(a.work/'fixtures.csv',rows)
    return rows

def build(a):
    player=(HERE.parents[1]/'real/play.cpp').read_text()
    src=a.work/'batch.cpp'
    src.write_text(player[:player.index('int main(')]+MAIN)
    cpp=a.app/'app/src/main/cpp'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I',cpp,src,a.core,'-pthread','-o',a.work/'batch'],check=True)
def evaluate(spec,profile,trace):
    data=np.loadtxt(io.StringIO(trace),delimiter=',',skiprows=1)
    sr=int(spec['sr'])
    mask=data[:,0]>=round(sr*PAD)
    t=(data[mask,0]-round(sr*PAD))*1000/sr
    f=data[mask,2]
    assert 40<=len(t)<=43 and np.isfinite(data).all()
    cents=1200*np.log2(np.maximum(.001,f)/float(spec['aim']))
    blank=f==0
    good=np.abs(cents)<=50
    octv=np.abs(np.abs(cents)-1200)<=50
    harm=(~blank)&(~good)&(~octv)
    near=(good[2:]&good[1:-1]&good[:-2])
    def streak(m):return int(any(m[2:]&m[1:-1]&m[:-2]))
    delay=round(t[2:][near][0],4) if near.any() else ''
    good_late=good&(t>=500)
    return dict(**spec,profile=profile,hit500=int(delay!='' and delay<500),hit1000=int(delay!=''),third_ms=delay,
                blank_only=int(blank.all()),off3=streak(octv|harm),octave3=streak(octv),
                blank_n=int(blank.sum()),near_n=int(good.sum()),off_n=int((octv|harm).sum()),
                median_late_matched_c=round(float(np.median(np.abs(cents[good_late]))),4) if good_late.any() else '',
                track=''.join(np.select([blank,good,octv],['-','+','O'],default='x')),
                output_sha256=hashlib.sha256(trace.encode()).hexdigest())
def run(a,rows):
    build(a)
    from concurrent.futures import ThreadPoolExecutor
    def batch(i):
        jobs=[]
        for r in rows[i:i+8]:
            p=a.work/r['file']
            assert sha(p)==r['pcm_sha256']
            for prof in PROFILES:
                jobs.append((r,prof,f"{r['sr']} {r['ref']} {PROFILES.index(prof)} {r['route']} {r['label']}\t{p}\n"))
        block=subprocess.check_output([a.work/'batch'],text=True,input=''.join(j[2] for j in jobs))
        traces=block.rstrip().split('\n\n')
        assert len(traces)==len(jobs)
        return [evaluate(r,prof,s)for (r,prof,_),s in zip(jobs,traces)]
    out=[]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for j,data in enumerate(pool.map(batch,range(0,len(rows),8))):
            out.extend(data)
            if j%5==0:print(f'{len(out)} / {len(rows)*4}',flush=True)
    save(a.out/(a.version+'.csv'),out)
    (a.out/(a.version+'.json')).write_text(json.dumps(dict(core=sha(a.core),driver=sha(a.work/'batch'),trials=len(out),
        samples=len(rows),ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('app','core','audio','work','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--version',choices=('v015','v016'),required=True)
    p.add_argument('--jobs',type=int,default=1)
    a=p.parse_args()
    a.work.mkdir(exist_ok=True,parents=True)
    a.out.mkdir(exist_ok=True,parents=True)
    rows=generate(a) if a.version=='v015' else read(a.work/'fixtures.csv')
    run(a,rows)
