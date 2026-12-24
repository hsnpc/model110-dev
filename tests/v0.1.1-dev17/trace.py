"""Inspect native release and entry, including hops with no qualified correction."""
from projection import *
src=Path(os.environ['APP16'])/'app/src/main/cpp'
def build():
    a=(src/'mono/mono_engine.cpp').read_text()
    event=r'''
    if (published.mono.hz>0 && hop.turnCandidateHz>0 && input_.end_>=9*input_.hop_) {
        const double hz=published.mono.hz;
        const double lag=cents(hop.turnCandidateHz,hz);
        auto n=input_.hop_;auto end=input_.end_;
        const auto r=localSlope(input_,end,hz,3*n);
        const auto h=localSlope(input_,end,2*hz,3*n);
        const auto b=localSlope(input_,end,hz,2*n);
        const auto c=localSlope(input_,end,2*hz,2*n);
        const double g=hop.baseGate;
        const bool ok=published.mono.detection==Detection::tracked && hz==lastMonoHz_ &&
            published.mono.targetHz==lastTargetHz_ && hop.turnSupported &&
            hop.chromaticMode && ctx_.config_.inputProfile==InputProfile::mic &&
            !hop.semitoneSwitchOnset && !hop.inAttackBlank && !hop.confirmedTrebleRestrike &&
            !hop.hardPluckOnset && !semitoneOverlapHops_ && postDipHz_<=0 && motionOutputHz_<=0;
        std::fprintf(stderr,"%llu,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%d\n",
            (unsigned long long)input_.inputSamples_,int(ok),hz,lag,r.offset,h.offset,r.spread,h.spread,
            b.offset,c.offset,b.spread,c.spread,r.level/g,h.level/g,monoKalman_.vel,
            cents(lockIn_.trackHz(0),hz),lockIn_.trackConfidence(0),b.level/g,c.level/g,int(noteTrackHops_));
    }
'''
    start=a.rindex('    if (published.mono.detection',0,a.index('        reconcileRoot(published.mono, hop);'))
    (W/'trace.cpp').write_text('#include <cstdio>\n'+a[:start]+event+a[start:])
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),W/'dev16/composite.cpp',W/'trace.cpp',os.environ['CORE16'],'-pthread','-o',W/'trace'],check=True)
def detail(z):
    i=next(i for i,r in enumerate(roster) if r['id']==z['id'])
    r=roster[i];sr=r['rate']
    x,nom,t,warp,target,gain,lead,*_=prep(i,z['amount'])[z['path']]
    add=round(z['pad']*{44100:1050,48000:1144}[sr]/9)
    payload=np.pad(x,(add,0)).tobytes()
    assert sha(payload)==z['pcm']
    q=subprocess.run([W/'trace',str(sr),str(r['ref']),z['mode'],'mic'],input=payload,capture_output=True,check=True)
    assert sha(q.stdout)==z['stream16']
    a=np.loadtxt(io.BytesIO(q.stdout),delimiter=',')
    d=pd.read_csv(io.BytesIO(q.stderr),header=None,names='sample ok hz lag root upper rs us short other bs cs level two vel phase conf sl ul hops'.split())
    ts=a[:,0]/sr-(lead+add/sr); stop=p.CURVES[z['path']][0][-1]
    y=p.rec.as_cents(a,nom)
    j=np.searchsorted(a[:,0],d['sample'])
    d['ms']=(ts[j]-stop)*1000;d['applied']=y[j]-1200*np.log2(d.hz/nom)
    d['raw']=1200*np.log2(d.hz/nom)-np.interp(ts[j],t,target)
    d['err']=y[j]-np.interp(ts[j],t,target)
    guide=dest('15','controls',i)
    if guide.exists():
        with np.load(guide) as f:
            ref=p.c.near_at(ts,f[('fixed' if z['path']=='through' else 'dry')+f"_0_{z['pad']}_{z['mode']}"],np.interp(ts,t,warp))
            d['guide']=ref[j]
    for k in ['cohort','id','path','amount','mode','pad','pcm','panel']:d[k]=z.get(k,'')
    return d
if __name__=='__main__':
    build()
    z=pd.read_csv(Path(os.environ['X'])/'effects.csv.gz')
    m=pd.read_csv(Path(os.environ['X'])/'cohorts.csv')
    z=z[z.branch=='root'].merge(m[['pcm','mode','cohort']],on=['pcm','mode'],how='left').sort_values('cohort')
    print(z.cohort.value_counts(),flush=True)
    with Pool(int(os.environ['JOBS']))as pool:
        data=[]
        for i,g in enumerate(pool.imap(detail,z.to_dict('records'),chunksize=3)):
            data.append(g)
            if i in (29,199,419,len(z)-1):
                pd.concat(data).to_pickle(W/'detail.pkl')
                print(i,flush=True)
