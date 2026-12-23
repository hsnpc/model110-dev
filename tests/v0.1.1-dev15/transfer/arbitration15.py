"""Observe plateau versus reversal ownership in an external, output-checked build."""
from hold15 import p,key,digest,bank,work,out as hold_out,catalog
from plateau15 import Path,np,save,read,sha,choose,render,build,PROFILES,JOBS,LEAD
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import sys,os,shutil,subprocess,io,tempfile,csv,math

# A scope guard sees early returns as well as the ordinary handoff.
TRACE=r'''
    const double startFreq = pitch.hz;
    const auto prevRev = reversalRun_;
    const auto prevTurn = turn_;
    const bool adjacentPitch = prevRev.end + n == end && prevRev.target == pitch.targetHz;
    double freshMove = 0, proposal = 0, landing = 0;
    bool reached = false;
    auto inspect = [&]() {
        const bool moving = reversalRun_.end == end && reversalRun_.target == pitch.targetHz;
        const bool settled = turn_.end == end && turn_.target == pitch.targetHz;
        const char* route = moving ? (reversalRun_.age ? "retire" : "reverse") :
            settled ? (continuing ? "held" : "land") :
            cycle_.end == end ? "cycle" : carrierRun_.end == end ? "carrier" :
            pitch.hz != startFreq ? "other" : "pass";
        std::fprintf(stderr, "M,%llu,%.17g,%.17g,%.17g,%.17g,%s,%d,%d,%d,%d,%d,%d,%d,%d,%u,%.17g,%.17g,%.17g,%.17g,%.17g,%u,%.17g,%d\n",
            (unsigned long long)input_.inputSamples_, startFreq, guide, pitch.hz, pitch.targetHz,
            route, int(reached), int(continuing), int(adjacentPitch), int(hop.hardPluckOnset),
            int(hop.turnSupported), int(partialMotionBlocked_), int(motionOutputHz_>0),
            int(prevRev.end + n==end && prevRev.target!=pitch.targetHz), unsigned(prevRev.age),
            adjacentPitch ? prevRev.offset : 0., freshMove, proposal, landing,
            moving ? reversalRun_.offset : 0., moving ? unsigned(reversalRun_.age) : 0u,
            lockIn_.trackConfidence(0), int(moving && settled));
    };
    struct OnReturn { decltype(inspect)& callback; ~OnReturn(){ callback(); } } traced{inspect};
'''
FIELDS='sample carrier guide result target route reached continuing adjacent pluck supported blocked motion switched prior_age prior fresh proposal plateau lead age root_confidence dual'.split()

def instrument(app,core,tmp,version):
    tmp.mkdir(exist_ok=True,parents=True)
    cpp=app/'app/src/main/cpp'
    path=cpp/'mono/settling.cpp'
    s=path.read_text()
    token='    if (noteTrackHops_ < 4 ||'
    assert s.count(token)==1
    s='#include <cstdio>\n'+s.replace(token,TRACE+token)
    fresh='            renewedMotion(input_, carrier, lag, gate) : 0.0;'
    assert s.count(fresh)==1
    s=s.replace(fresh,fresh+'\n        reached = true; freshMove = fresh;')
    if version=='dev14':
        # Evaluate dev14's mutating plateau function on a copy, restoring its single state write.
        aside="""
        if ((fresh != 0.0 || recent) && !hop.hardPluckOnset && std::abs(lag) >= 3 && std::abs(lag) <= 38) {
            Pitch candidate = pitch;
            if (followPlateau(candidate,guide,gate)) landing = candidate.hz;
            turn_ = prevTurn;
        }
"""
        s=s.replace(fresh,fresh+aside)
    else:
        s=s.replace('    const auto prevTurn = turn_;','')
        where='            const auto plateau = measurePlateau(pitch, guide, gate);'
        assert s.count(where)==1
        # Reverse evaluation order in the observer. Keep the production
        # commit path, and compare both plateau fits bit for bit.
        before='        const double fresh = repluckClampHops_ && lag * monoKalman_.vel < 0.0 ?'
        assert s.count(before)==1
        s=s.replace(before,"""
        const bool checkLanding = !hop.hardPluckOnset && std::abs(lag)>=3.0 && std::abs(lag)<=38.0;
        const auto landingFirst = checkLanding ? measurePlateau(pitch,guide,gate) : TurnObservation{};
""" + before)
        s=s.replace(where,where+"""
            if (!checkLanding || plateau.hz != landingFirst.hz || plateau.level != landingFirst.level ||
                plateau.end != landingFirst.end || plateau.target != landingFirst.target ||
                plateau.bridges != landingFirst.bridges) std::abort();
            landing=plateau.hz;""")
        s='#include <cstdlib>\n'+s
    where='        if (apply(step, '
    assert s.count(where)==1
    s=s.replace(where,'        proposal = step;\n'+where)
    (tmp/'instrument.cpp').write_text(s)
    archive=tmp/'observe.a'
    shutil.copyfile(core,archive)
    members=subprocess.check_output(['ar','t',archive]).decode().splitlines()
    obj='core_29.o'
    assert members.count(obj)==1
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O3','-I'+str(cpp),'-c','instrument.cpp','-o',obj],cwd=tmp,check=True)
    subprocess.run(['ar','rcs','observe.a',obj],cwd=tmp,check=True)
    probe=p.c.driver(app,archive,tmp)
    exe=build(app,archive,tmp,version)
    return probe,exe,dict(build=version,core=sha(core.read_bytes()),source=sha(path.read_bytes()),observer=sha(s.encode()),
                         probe=sha(probe.read_bytes()),player=sha(exe.read_bytes()))

def classify(event):
    # The hard-pluck flag can stay true on a sustained tone and is not a lead veto.
    prior=float(event['prior'])
    if not prior or event['route'] in ('reverse','retire'):return 'none'
    if event['route']=='land':return 'plateau'
    if not int(event['supported']):return 'unsupported'
    if not int(event['reached']):return 'ineligible'
    if float(event['fresh'])*prior<0:return 'opposite'
    if int(event['prior_age'])>=4:return 'limit'
    if (float(event['guide'])-float(event['carrier']))*prior<=0:return 'lag'
    if float(event['proposal']):return 'bound'
    return 'expired'

def parse(record,raw,stdout,stream,ms):
    tr=np.loadtxt(io.BytesIO(stdout),delimiter=',')
    events={}
    for row in csv.reader(raw.decode().splitlines()):
        if not row or row[0]!='M':continue
        z=dict(zip(FIELDS,row[1:],strict=True))
        assert z['dual']=='0' and int(z['age'])<=4
        sample=int(z['sample'])
        assert sample not in events
        events[sample]=z
    active=0
    rows=[]
    for j,x in enumerate(tr):
        sample=int(x[0]); event=events.pop(sample,None)
        if not event:continue
        route=event['route']
        fresh=float(event['fresh']); prior=float(event['prior'])
        lead=float(event['lead']); landing=float(event['plateau'])
        arriving=route=='land'
        moving=route in ('retire','reverse')
        conflict=bool(landing and (fresh or prior))
        if fresh or prior or moving or landing:active+=1
        reason=classify(event)
        if moving:assert math.isclose(lead,float(event['proposal']),abs_tol=1e-8)
        if fresh or prior or moving or landing or route in ('land','carrier','cycle','held') or int(event['switched']):
            rows.append(dict(**record,j=j,ms=float(ms(x[0])),**event,published=x[2],
                             overlap=int(conflict),exit=reason))
    assert not events
    packet=dict(**record,frames=len(tr),output=stream,events=len(rows),involved=active,
                winners=sum(z['route']=='reverse'for z in rows),retire=sum(z['route']=='retire'for z in rows),
                handoff=sum(z['exit']!='none'for z in rows),overlap=sum(z['overlap']for z in rows),
                land=sum(z['route']=='land'for z in rows),
                peak=max([abs(float(z['lead']))for z in rows]+[0]))
    return packet,rows

def run(v):
    version='dev'+v
    dest=hold_out.parent/'arbitration'
    dest.mkdir(exist_ok=True,parents=True)
    tmp=work/'arbitration'/version
    core=Path(os.environ['CORE'+v]);app=Path(os.environ['APP'+v])
    probe,exe,build_info=instrument(app,core,tmp,version)
    main=Path(os.environ['PRIMARY'+v])
    historical=[{key(r):r for r in read(path/'inputs.csv')}for path in (main/'long',work/'mirror'/version)]
    familiar={(r['key'],r['sign'],r['mode']):r for r in read(work/'release'/version/'streams.csv')}
    def history(r):
        sr=r['rate'];name=r['id']
        pad=round(r['pad_index']*{44100:1050,48000:1144}[sr]/9)
        _,t,_,make=p.c.render_source(bank,catalog[name],r['off'],440,sr)
        target=np.interp(t,*p.CURVES['reverse'])*r['amount']
        captured=[]
        for idx,sign in enumerate((1,-1)):
            pcm,_=make(target*sign,False)
            raw=np.pad(pcm,(pad,0)).tobytes()
            for mode in p.MODES:
                old=historical[idx][name,'reverse',mode]
                assert sha(raw)==old['pcm_sha256']
                z=subprocess.run([probe,str(sr),str(r['ref']),mode,'mic'],capture_output=True,input=raw,check=True)
                out=digest(np.loadtxt(io.BytesIO(z.stdout),delimiter=','))
                assert out==old['stream_sha256']
                record=dict(build=version,panel='reverse',id=name,key='',mode=mode,side=('primary','mirror')[idx],shape='flat',pcm=sha(raw))
                captured.append(parse(record,z.stderr,z.stdout,out,lambda s:1000*((s-pad)/sr-p.T0-.385)))
        return captured
    def changes(r):
        captured=[]
        with tempfile.NamedTemporaryFile(dir=tmp)as f:
            for sign,raw,*_ in render(r,catalog[r['id']],bank):
                f.seek(0);f.write(raw);f.truncate();f.flush()
                for mode in PROFILES:
                    old=familiar[str(r['key']),str(sign),mode]
                    assert sha(raw)==old['pcm']
                    line=f"{r['rate']} {r['ref']} {mode} {r['route']}\t{f.name}\n"
                    z=subprocess.run([exe],capture_output=True,input=line.encode(),check=True)
                    out=sha(z.stdout.strip())
                    assert out==old['stream']
                    record=dict(build=version,panel='release',id=r['id'],key=r['key'],mode=mode,side=str(sign),shape=r['shape'],pcm=sha(raw))
                    captured.append(parse(record,z.stderr,z.stdout,out,lambda s:1000*((s-r['pad'])/r['rate']-LEAD)-r['onset']))
        return captured
    streams=[];events=[]
    with ThreadPoolExecutor(JOBS)as pool:
        for fun,items in ((history,p.sources(bank)),(changes,choose(bank)[0]['release'])):
            for i,group in enumerate(pool.map(fun,items),1):
                for z,rows in group:
                    streams.append(z);events.extend(rows)
                if i%16==0:print(v,fun.__name__,i,len(streams),len(events),flush=True)
    assert len(streams)==1728
    save(dest/(version+'-build.csv'),[build_info])
    save(dest/(version+'-streams.csv.gz'),streams)
    save(dest/(version+'-events.csv.gz'),events)
if __name__=='__main__':run(sys.argv[1])
