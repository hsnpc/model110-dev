"""Source-disjoint held-out turns and matched reversal-to-plateau stress tests."""
import sys
from pathlib import Path
OLD=Path(__file__).resolve().parents[2]/'v0.1.1-dev14/transfer'
sys.path.insert(0,str(OLD))
from reserve import *
from multiple import sf,firwin,resample_poly,LEAD,io,tempfile
DATA=D/'validation/v0.1.1-dev14/transfer'
SHAPES=('flat','shallow','dip','vibrato','tremolo','partials','pluck','dropout')

def choose(audio):
    ids={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    exclude={ids[r['id']]for r in read(PRIOR.parent/'real/streams.csv')if r['id']in ids}
    for t in ('relative','directions','long-pause'):
        exclude.update(r['upstream']for r in read(PRIOR/t/'plan.csv'))
    for t in ('series','timbre','unseen','reserve'):
        exclude.update(r['upstream']for r in read(DATA/t/'plan.csv'))
    assert len(exclude)==480
    templates,cat=multiple.roster(audio)
    fresh=[];release=[]
    for f,family in enumerate(sorted({r['family']for r in cat.values()})):
        kinds=Counter();bands=Counter()
        for k,size in enumerate((3.,.5,1.,5.,10.,20.)):
            pool=[r for r in cat.values()if not r['review'] and r['family']==family and
                  float(r['available_ms'])>=1198 and 24<=int(r['midi'])<=106 and
                  abs(float(r['ref_delta_c']))<=35 and ids[r['id']] not in exclude]
            if not pool:
                assert k==1 and 'reed' in family.lower()
                break
            z=min(pool,key=lambda q:(kinds[q['kind']],bands[q['band']],sha(('plateau15|'+ids[q['id']]).encode()),q['id']))
            exclude.add(ids[z['id']]);kinds[z['kind']]+=1;bands[z['band']]+=1
            for low in (0,1):
                r=templates[f*24+2*k+low].copy()
                assert r['family']==family and r['octaves']==-low
                midi=int(z['midi'])-12*low
                grid=r['ref']*2**((midi-69)/12+r['off']/1200.)
                r.update(key=len(fresh),id=z['id'],upstream=ids[z['id']],clip=z['clip_sha256'],instrument=z['instrument'],
                         prior=0,midi=midi,grid=grid,size=size,shape='flat')
                schedule(r,(0,24,48,72,120,185)[(k+f+2*low)%6],(-1)**(f+k+low)*8.)
                fresh.append(r)
        for k in (0,1):
            r=templates[f*24+2*(f+k)+1].copy()
            r.update(prior=1,size=(5.,14.)[k])
            schedule(r,(24,72)[k],(-1)**(f+k)*12.)
            for shape in SHAPES:
                release.append(dict(r,key=len(release),shape=shape))
    assert len(exclude)==523 and len(fresh)==86 and len(release)==128
    assert not {r['upstream']for r in fresh}&{r['upstream']for r in release}
    return dict(fresh=fresh,release=release),cat

def schedule(r,gap,prior):
    # Reverse once before the fork. The fork stops, continues or reverses again.
    onset=345+gap
    r.update(turns=3,prefix=f'155/70/{-prior:g} 255/90/{prior:g}',prior_step=prior,
             gap=gap,onset=onset,duration=65,end=onset+65+(1265 if r['octaves'] else 405))

def render(r,z,audio):
    for sign,raw,t,clock,shift,move in original(r,z,audio):
        shape=r['shape']
        u=t-r['onset']/1000.
        y=np.frombuffer(raw,'<f4')[r['pad']:].astype(float)
        if shape=='shallow':
            y*=1-.35*np.cos(np.pi/2*np.clip(u/.09,-1.,1.))**2
        elif shape=='tremolo':
            y*=.7+.3*np.cos(2*np.pi*6.5*u)
        elif shape=='dropout':
            y*=np.clip((abs(u-.105)-.041)/.006,0,1)
        elif shape=='partials':
            # Crossfade low and high bands. Centered FIR, no inserted phase shift.
            cut=min(.42*r['rate'],1.45*r['grid'])
            low=np.convolve(y,firwin(769,cut,fs=r['rate']),'same')
            w=np.clip((u-.02)/.10,0.,1.)
            y=y-.8*w*low
        elif shape=='pluck':
            # Re-excite the same source at the same reference as the hold branch.
            e=np.clip((u-.156)/.028,0.,1.)
            attack=np.interp(u-.18,t,y,left=0.)
            y=y*(1.-.55*e)+e*attack
        else:assert shape in ('flat','dip','vibrato')
        assert np.max(np.abs(y))<1.
        pcm=bytes(4*r['pad'])+y.astype('<f4').tobytes()
        prefix=round((LEAD+r['onset']/1000)*r['rate'])+r['pad']
        if not sign:control=pcm
        assert pcm[:4*prefix]==control[:4*prefix]
        yield sign,pcm,t,clock,shift,move

def original(r,z,audio):
    fn=audio/z['clip']
    assert sha(fn.read_bytes())==r['clip']
    x,sr=sf.read(fn)
    speed=r['ref']/440*np.exp2(r['off']/1200.+r['octaves'])
    rate=r['rate']
    x=np.convolve(x,firwin(193,.78*min(1.,rate/(sr*speed*1.1)),window=('kaiser',8.6)),'same')
    x*=min(1.,.9/max(abs(x)))
    up=resample_poly(x,8,1,window=('kaiser',8.6))
    t=np.arange(-round(LEAD*rate),round(r['end']*rate/1000))/rate
    turn=np.zeros_like(t)
    for p in r['prefix'].split():
        start,length,size=map(float,p.split('/'))
        turn+=size*np.clip((1000*t-start)/length,0,1)
    if r["shape"]=="vibrato":turn+=9.*np.cos(2*np.pi*5.5*(t-r["onset"]/1000.))
    move=np.clip((1000*t-r['onset'])/r['duration'],0,1)*r['size']
    gain=10**((-42. if r['route']=='mic' else -18.)/20.)
    if r['shape']=='dip':
        gain*=1-.92*np.cos(np.pi/2*np.clip((1000*t-r['onset'])/90,-1,1))**2
    for sign in (0,-1,1):
        shift=turn+sign*move
        ratios=np.exp2(shift/1200.)
        clock=np.r_[0.,np.cumsum(.5*(ratios[1:]+ratios[:-1]))]/rate-LEAD
        xx=8*(int(z['onset_clip_sample'])+sr*speed*clock)
        i=xx.astype(int)
        assert i.min()>=1 and i.max()+2<len(up),r
        w=xx-i
        a,b,c,d=up[i-1],up[i],up[i+1],up[i+2]
        y=(b+.5*w*((c-a)+w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d))))*gain
        assert np.max(np.abs(y))<1.
        raw=bytes(4*r['pad'])+y.astype('<f4').tobytes()
        if not sign: control=raw
        prefix=round((LEAD+r['onset']/1000)*rate)+r['pad']
        assert raw[:4*prefix]==control[:4*prefix]
        yield sign,raw,t,clock,shift,sign*move

def capture(r,cat,exe,a):
    arr={}
    records=[]
    with tempfile.TemporaryDirectory(dir=a.work)as tmp:
        req=[];meta=[]
        for sign,raw,t,clock,shift,move in render(r,cat[r['id']],a.audio):
            fn=Path(tmp)/str(sign)
            fn.write_bytes(raw)
            for mode in PROFILES:
                req.append(f"{r['rate']} {r['ref']} {mode} {r['route']}\t{fn}\n")
                meta.append((sign,mode,sha(raw),t,clock,shift,move))
        blocks=subprocess.check_output([exe],input=''.join(req).encode()).strip().split(b'\n\n')
    for (sign,mode,pcm,t,clock,shift,move),block in zip(meta,blocks,strict=True):
        x=np.loadtxt(io.BytesIO(block),delimiter=',')
        assert x.shape[1]==30 and np.isfinite(x).all() and np.all(np.diff(x[:,0])>0)
        ts=(x[:,0]-r['pad'])/r['rate']-LEAD
        source=np.interp(ts,t,clock)
        curve=np.interp(ts,t,shift)
        turn=np.interp(ts,t,move)
        tag=f'{sign}_{mode}'
        arr[tag]=np.column_stack((x,ts,source,curve,turn))
        if sign:
            before=ts<r['onset']*.001-256/r['rate']
            np.testing.assert_array_equal(x[before],arr['0_'+mode][before,:30])
        records.append(dict(key=r['key'],id=r['id'],mode=mode,sign=sign,pcm=pcm,frames=len(x),
                            stream=sha(block),detection=sha(x[:,[0,1,3]].tobytes()),rings=sha(x[:,6:].tobytes())))
    np.savez_compressed(a.work/f"{r['key']}.npz",**arr)
    return records

def run(versions):
    audio,work,out=[Path(os.environ[k])for k in ('AUDIO','WORK','OUT')]
    plans,cat=choose(audio)
    for panel,plan in plans.items():
        dest=out/panel
        dest.mkdir(exist_ok=True,parents=True)
        f=dest/'plan.csv'
        if f.exists():assert read(f)==[{k:str(v)for k,v in r.items()}for r in plan]
        else:save(f,plan)
        print(panel,sha(f.read_bytes()),len(plan),flush=True)
        for r in plan:list(render(r,cat[r['id']],audio))
    for v in versions:
        for panel,plan in plans.items():
            folder=work/panel/('dev'+v)
            batch=Namespace(work=folder,audio=audio)
            exe=build(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),folder,'dev'+v)
            logs=[]
            with ThreadPoolExecutor(JOBS) as pool:
                for i,group in enumerate(pool.map(lambda r:capture(r,cat,exe,batch),plan),1):
                    logs.extend(group)
                    if i%10==0:print(v,panel,i,len(logs),flush=True)
            assert len(logs)==len(plan)*9
            save(folder/'streams.csv',logs)

if __name__=='__main__':run(sys.argv[1:])
