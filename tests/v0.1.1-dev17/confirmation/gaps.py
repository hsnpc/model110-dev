"""Component test. Prescribe only carrier gap and entry velocity at the actual root gate.

These are NOT natural carrier trajectories. Every other signal and qualification
uses the real analysis, current phase tracks and fresh spectral estimates.
"""
from confirm_inputs import *
from math import pi
import pandas as pd

PREFIX=[1.15,1.72,2.35,3.12,4.05,5.0,5.98,6.88,7.58,7.94,7.999]
PROFILES={
 'fade':PREFIX+[8.001,8.18,8.31,8.4,8.45]+[8.47]*15+[8.22,7.6,6.5,5.2,4.,2.8,1.5,.4],
 'next':PREFIX+[8.001,7.999,7.58,6.75,5.5,4.25,3.,2.,1.,.4],
 'through':PREFIX+[8.001,8.24,8.9,9.8,10.8,11.8,12.9,14,15,16,17,18,18.5,19,19.5,20,20.5,21,22,23,24],
 'return':PREFIX+[8.001,8.35,9.2,9.85,10.,9.85,9.2,8.35,8.001,7.999,7.82,7.2,6.3,5.2,4.,2.8,1.5,.4],
}
PROBE=r"""
        {
            const auto index=static_cast<int>(input_.end_/input_.hop_)-40;
            if(index>=0 && index<static_cast<int>(test_gaps.size())) {
                const double gap=test_gaps[index];
                const double carrier=hop.turnCandidateHz*std::exp2(-gap/1200.);
                const auto saveVel=monoKalman_.vel;
                const auto saveCarrier=lastMonoHz_;
                lastMonoHz_=carrier;
                monoKalman_.vel=index==0?std::copysign(11.,-gap):
                   (test_gaps[index-1]-gap)*input_.rate_/input_.hop_;
                published.mono=tracked(carrier,published.mono.targetHz);
                reconcileRoot(published.mono,hop);
                std::fprintf(stderr,"%d,%llu,%.17g,%.17g,%.17g,%.17g,%.17g\n",
                    index,static_cast<unsigned long long>(input_.inputSamples_),
                    cents(hop.turnCandidateHz,carrier),cents(published.mono.hz,carrier),
                    carrier,published.mono.hz,hop.turnCandidateHz);
                monoKalman_.vel=saveVel;
                lastMonoHz_=saveCarrier;
            } else {
                reconcileRoot(published.mono,hop);
            }
        }
"""


def build(ver):
    origin = '16' if len(sys.argv)>2 else ver
    root=Path(os.environ['APP'+origin])/'app/src/main/cpp'
    extra=[Path(sys.argv[2])] if len(sys.argv)>2 else []
    old=(root/'mono/mono_engine.cpp').read_text()
    needle='        reconcileRoot(published.mono, hop);'
    assert old.count(needle)==1
    h='#include <cstdio>\n#include <vector>\nextern std::vector<double> test_gaps;\n'
    src=CACHE/('gap'+ver+'.cpp')
    src.write_text(h+old.replace(needle,PROBE))
    d=(WORK/'dev16/composite.cpp').read_text()
    d=d.replace('if (argc != 5) return 2;', 'for(int i=5;i<argc;i++)test_gaps.push_back(std::atof(argv[i]));')
    driver=CACHE/'gapdriver.cpp'
    driver.write_text('#include <vector>\nstd::vector<double> test_gaps;\n'+d)
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(root),driver,src,*extra,os.environ['CORE'+origin],
                    '-pthread','-o',CACHE/('gap'+ver)],check=True)


def fixture(sr,sign,kind):
    name,_,part=kind.partition(".")
    shift=round(HOP[sr]*int(part or 0)/9)/sr
    kind=name
    # The same stable fundamental with a weaker, independently offset second partial.
    t=np.arange(round(2.05*sr))/sr-.25
    nominal=440.*2**(-5/12)
    ph=2*pi*nominal*t
    upper=1.-np.clip((t-1.11-shift)/.04,0.,1.) if kind=='fade' else 1.
    if kind=='takeover':
        upper=1.+4.*np.clip((t-1.11-shift)/.19,0.,1.)
    if kind=='bend':
        freq=nominal*np.exp2(sign*11*np.clip((t-1.11-shift)/.12,0.,1.)/1200.)
        ph=np.r_[0.,np.cumsum(np.pi*(freq[1:]+freq[:-1])/sr)]+ph[0]
    x=.165*np.clip(t/.025,0.,1.)*(np.sin(ph)+.23*upper*np.sin(2*ph*np.exp2(-sign*19./1200.)+.4))
    return nominal,x.astype('<f4').tobytes()


def run(ver):
    build(ver)
    records=[]
    for sr in HOP:
        for sign in (1,-1):
            for kind,gaps in PROFILES.items():
                nominal,payload=fixture(sr,sign,kind)
                cmd=[CACHE/('gap'+ver),str(sr),'440','standard','mic',*(str(sign*x) for x in gaps)]
                q=subprocess.run(cmd,input=payload,capture_output=True,check=True)
                traces=np.loadtxt(io.BytesIO(q.stderr),delimiter=',',ndmin=2)
                if kind.split('.')[0] not in ('takeover','bend'):
                    assert len(traces)==len(gaps),(sr,sign,kind,traces[:,0])
                else:
                    assert len(traces)>=12
                old=np.nan
                previous=-1
                for k,sample,gap,correction,carrier,display,candidate in traces:
                    j=int(k)
                    if j!=previous+1:
                        old=np.nan
                    previous=j
                    assert k==j and abs(gap-sign*gaps[j])<1e-6
                    err=1200*np.log2(display/nominal)
                    records.append(dict(rate=sr,sign=sign,shape=kind,position=j,sample=int(sample),pcm=sha(payload),
                          measured_gap=gap,carrier_hz=carrier,candidate_hz=candidate,correction=correction,
                          error=err,step=err-old))
                    old=err
    df=pd.DataFrame(records)
    df.to_csv(CACHE/(('gap' if Path(sys.argv[0]).stem=='gaps' else Path(sys.argv[0]).stem)+ver+'.csv'),index=False)
    print(df.groupby(['rate','sign','shape']).agg(peak=('step',lambda x:x.abs().max()),
          publications=('correction',lambda x:(x.abs()>1e-6).sum())))
    return df


if __name__=='__main__':
    ver=sys.argv[1]
    d=run(ver)
    if ver=='17':
        old=pd.read_csv(CACHE/'gap16.csv')
        keys='rate sign shape position sample pcm'.split()
        res=old.merge(d,on=keys,validate='1:1',suffixes=('16','17'))
        assert len(res)==len(d)==len(old)
        for f in ('carrier_hz','candidate_hz','measured_gap'):
            assert abs(res[f+'16']-res[f+'17']).max()<1e-8
        res.to_csv(OUT/'gaps.csv',index=False)
