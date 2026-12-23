"""Targeted follow-up on the only prior source that entered reversal release."""
from arbitration15 import *
from steps15 import losses
from measure import aligned
from hold15 import confirmed
from directions import triple

def probe_one(task,nom,t,make,pad,r,sr,normal,watch,v):
    onset,side,shape=task
    trajectory=np.interp(t,*p.CURVES['reverse'])*side*r['amount']
    u=t-onset
    profiles={m:{} for m in p.MODES}
    mode_events=[];meta=[]
    for branch in (0,-1,1):
        command=branch*10*np.clip(u/.065,0.,1.)
        pitch=trajectory+command
        x,mapped=make(pitch,False)
        if shape=='dip':x=x*(1-.45*np.sin(np.pi*np.clip(u/.130,0,1))**2)
        if shape=='mute':x=x*np.clip((abs(u-.060)-.037)/.010,0,1)
        if shape=='attack':x=x+.8*np.interp(u-.035,t,x,left=0.)*np.clip((u-.015)/.030,0.,1.)
        assert np.max(abs(x))<1
        raw=bytes(4*pad)+x.astype('<f4').tobytes()
        prefix=4*(round((onset+p.T0)*sr)+pad)
        if branch==0:control=raw
        assert raw[:prefix]==control[:prefix]
        for mode in p.MODES:
            opts=[str(sr),str(r['ref']),mode,'mic']
            a=subprocess.check_output([normal,*opts],input=raw)
            b=subprocess.run([watch,*opts],input=raw,capture_output=True,check=True)
            assert a==b.stdout
            mat=np.loadtxt(io.BytesIO(a),delimiter=',')
            times=(mat[:,0]-pad)/sr-p.T0
            clock=np.interp(times,t,mapped)
            shifted=np.interp(times,t,pitch)
            wanted=np.interp(times,t,command)
            z=np.column_stack((mat,times,clock,shifted,wanted))
            profiles[mode][branch]=z
            tags=dict(build='dev'+v,id=r['id'],side=side,at=int(round(onset*1000)),shape=shape,branch=branch,mode=mode)
            d,e=parse(tags,b.stderr,b.stdout,digest(mat),lambda s:1000*((s-pad)/sr-p.T0-onset))
            for event in e:mode_events.append(event)
            meta.append(dict(**d,pcm=sha(raw)))
    for d in meta:
        mode=d['mode'];branch=d['branch']
        direction=branch or side
        x=profiles[mode][branch]
        hold=profiles[mode][0]
        ms=(x[:,30]-onset)*1000
        before=ms< -6.
        np.testing.assert_array_equal(x[before,:30],hold[before,:30])
        y=p.rec.as_cents(x,nom)
        valid=(abs(y-x[:,32]-r['drift'])<=50.)
        raw=direction*np.diff(y)
        same=valid[1:]&valid[:-1]&(x[1:,3]==x[:-1,3])
        window=same&(ms[1:]>=0)&(ms[1:]<240)
        opposed=raw[window]
        d.update(same=sum(window),against1=sum(opposed< -1),against5=sum(opposed< -5),retreat=losses(window,raw),
                 over3=int(losses(window,raw)>3),total=sum(abs(opposed)),paired=0,wrong=0,weak=0,right=0,
                 half=0,half_ms='',absolute=0.)
        if branch:
            reference=aligned(hold,nom,x[:,31])
            err=y-x[:,32]-reference
            good=(ms>=0)&(ms<240)&valid&np.isfinite(err)
            adj=(x[:,33]+err)*direction
            crossing=np.flatnonzero(good&(adj>=5.))
            found=crossing[1:][np.diff(crossing)==1]
            late=good&(ms>=100)
            d.update(paired=sum(late),wrong=sum(late&(adj<-.1)),weak=sum(late&(abs(adj)<=.1)),right=sum(late&(adj>.1)),
                     half=int(bool(len(found))),half_ms=ms[found[0]]if len(found)else '',absolute=sum(abs(err[late])))
    return meta,mode_events

def run(v):
    version='dev'+v
    dest=hold_out.parent/'arbitration'
    tmp=work/'arbitration'/version
    normal=work/'hold'/version/'probe'
    watch=tmp/'probe'
    assert sha(watch.read_bytes())==read(dest/(version+'-build.csv'))[0]['probe']
    assert sha(normal.read_bytes())==read(work/'hold'/version/'streams.csv')[0]['driver']
    r=next(r for r in p.sources(bank)if 'chromaticharmonica_052' in r['id'])
    sr=r['rate']
    pad=round(r['pad_index']*{44100:1050,48000:1144}[sr]/9)
    nom,t,_,make=p.c.render_source(bank,catalog[r['id']],r['off'],440,sr)
    tasks=[(onset,side,shape)for onset in (.570,.600,.633)for side in (1,-1)for shape in ('flat','dip','mute','attack')]
    streams=[];events=[]
    with ThreadPoolExecutor(JOBS)as pool:
        for meta,e in pool.map(lambda q:probe_one(q,nom,t,make,pad,r,sr,normal,watch,v),tasks):
            streams.extend(meta)
            events.extend(e)
    assert len(streams)==216 and all(r['paired']==r['wrong']+r['weak']+r['right']for r in streams)
    save(dest/(version+'-interrupt.csv'),streams)
    save(dest/(version+'-interrupt-events.csv.gz'),events)
if __name__=='__main__':run(sys.argv[1])
