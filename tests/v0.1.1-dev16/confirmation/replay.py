"""Fresh source-disjoint settling and calibrated repeated-turn controls."""
import argparse, io, os, subprocess, tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
from audit import settle as p, read, write, rate
from freeze import BANK, choose, REF, AMT, HOP

p.c.END = p.END
num = p.c.num
digest = lambda b:sha256(b).hexdigest()


def replay(ver, out, cache):
    root=Path(__file__).resolve().parent
    frozen=root/'roster.csv'
    assert digest(frozen.read_bytes())=='3746d6116030c65212145c06aeea7efa91f4ca6670028714f4185ca77ef252ac'
    roster=choose()
    assert read(frozen)==[{k:str(v) for k,v in r.items()} for r in roster]
    catalog={r['id']:r for r in read(BANK/'catalog.csv')}
    app=Path(os.environ['APP'+ver])
    lib=Path(os.environ['CORE'+ver])
    out.mkdir(exist_ok=True,parents=True)
    cache.mkdir(exist_ok=True,parents=True)
    old={} if ver=='15' else np.load(cache/'baseline.npz')
    base={}
    jobs=[]
    cold=[]
    results=[]
    dual=[]
    oscillators=[]
    stationary=[]
    controls=[]
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        exe=p.c.driver(app,lib,folder)
        src=folder/'composite.cpp'
        # Same public driver as the historical replay except for input block lengths.
        mixed=folder/'mixed'
        text=src.read_text().replace('while (const auto n=std::fread(data.data(),sizeof(float),data.size(),stdin))',
            '''const size_t sizes[]={1,17,239,255,3,77,101,256,2,223};
    size_t j=0;
    while (const auto n=std::fread(data.data(),sizeof(float),sizes[(j++)%10],stdin))''')
        assert 'sizes[' in text
        src.write_text(text)
        subprocess.run([os.getenv("CXX","g++"),"-std=c++17","-O3","-Wall","-Wextra","-Werror",
                        "-I"+str(app/'app/src/main/cpp'),src,lib,"-pthread","-o",mixed],check=True)
        def run(label,pcm,sr,ref,mode,split=False):
            key=str(len(jobs))
            payload=pcm.astype('<f4').tobytes()
            args=[str(sr),str(ref),mode,'mic']
            raw=subprocess.check_output([exe,*args],input=payload)
            if split:
                assert raw==subprocess.check_output([mixed,*args],input=payload),label
            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
            assert a.shape[1]==30 and np.isfinite(a).all()
            h=digest(payload)
            if ver=='15':
                base[key]=a
                base[key+'h']=np.array(h)
                prev=a
            else:
                assert str(old[key+'h'])==h
                prev=old[key]
            np.testing.assert_array_equal(a[:,0],prev[:,0])
            jobs.append(dict(key=key,label=label,rate=sr,ref=ref,mode=mode,pcm=h,stream=digest(raw),
                             mixed=int(split),frames=len(a),pitch=sum(prev[:,2]!=a[:,2]),
                             lock=sum(prev[:,1]!=a[:,1]),target=sum(prev[:,3]!=a[:,3]),
                             strobe=sum((prev[:,6:]!=a[:,6:]).any(axis=1))))
            return key,a,prev

        def settle(t,stop,move,y,guide,drift,amp):
            q=rate(t,stop,move,y,guide,drift,amp)[0]
            fields='arrived eligible_after departed over1_run over5_run terminal3 hold valid outside_ms arrival_ms absolute_c'.split()
            return {k:q[k] for k in fields}|{'unresolved':int(q['over1_run'] and not q['terminal3'])}

        for i,row in enumerate(roster):
            sr,ref,ident=row['rate'],row['ref'],row['id']
            pad=row['pad']
            guides={}
            paired={}
            for sign in [1,-1]:
                amp=sign*row['amount']
                for path,x,nom,t,warp,cmd,_,lead,rt,rc in p.prepare(BANK,catalog[ident],dict(row,amount=amp)):
                    ctl=path in ('dry','fixed')
                    if ctl and sign<0:continue
                    mono=np.pad(x*row['level'],(pad,0))
                    for mode in p.MODES:
                        name=ident+'/'+path+'/'+str(sign if not ctl else 0)
                        key,a,prev=run(name,mono,sr,ref,mode,split=(path=='through' and sign>0 and mode=='standard'))
                        ts=a[:,0]/sr-(lead+pad/sr)
                        y=p.rec.as_cents(a,nom)
                        if ctl:
                            guides[path,mode]=p.rec.as_cents(prev,nom)
                            controls.append(dict(key=key,id=ident,path=path,mode=mode,
                                valid=sum(np.isfinite(y)),detected=sum(a[:,1]==1)))
                            if path=='dry' and mode=='standard':
                                # Remove six entire hops of actual pre-roll. The remaining signal
                                # has the same phase and onset, unlike a fractional silence shift.
                                cut=6*HOP[sr]
                                ck,b,_=run(name+'/short',mono[cut:],sr,ref,mode,split=True)
                                _,ai,bi=np.intersect1d(a[:,0],b[:,0]+cut,return_indices=True)
                                assert len(ai)>20
                                cols=ts[ai]>=0
                                u=y[ai][cols]
                                v=p.rec.as_cents(b[bi],nom)[cols]
                                good=np.isfinite(u)&np.isfinite(v)
                                cold.append(dict(key=ck,full=key,id=ident,rate=sr,cut=cut,
                                    aligned=len(u),matched=sum(good),lock_change=sum(np.isfinite(u)!=np.isfinite(v)),
                                    over1=sum(abs(u-v)>1),max_delta=num(np.max(abs((u-v)[good]))) if any(good) else ''))
                            continue
                        stop=p.CURVES[path][0][-1]
                        mapped=np.interp(ts,t,warp)
                        move=np.interp(ts,t,cmd)
                        ctrl=guides['fixed' if path=='through' else 'dry',mode]
                        guide=p.c.near_at(ts,ctrl,mapped)
                        spec=p.rec.interpolate(rt,rc,mapped)
                        labels=dict(id=ident,family=row['family'],path=path,mode=mode)
                        for tag,g in [('dev15',guide),('spectral',spec)]:
                            results.append(dict(key=key,**labels,amount=amp,guide=tag,
                                **settle(ts,stop,move,y,g,row['drift'],amp)))
                        # Align to the untreated sample clock before comparing the two signs.
                        z=p.c.near_at(mapped,y,ts)
                        g=np.interp(ts,mapped,move)
                        if sign==1:
                            paired[path,mode]=z,g
                        else:
                            up,up_cmd=paired[path,mode]
                            common=(up+z)/2-ctrl
                            response=(up-z-up_cmd+g)/2
                            valid=((abs(up-up_cmd-row['drift'])<=50)&(abs(z-g-row['drift'])<=50)&
                                   (abs(ctrl-row['drift'])<=50))
                            for phase,mask in [('turn',(ts>=p.CURVES[path][0][0])&(ts<=stop)),
                                               ('tail',(ts>=stop+.1)&(ts<=stop+.6))]:
                                good=valid&mask
                                dual.append(dict(**labels,phase=phase,n=sum(good),
                                    common_abs=num(sum(abs(common[good]))),response_abs=num(sum(abs(response[good])))))
            if (i+1)%8==0:print('recordings',i+1,flush=True)
        assert len(results)==2*1440

        for r,sr in enumerate(HOP):
            t=np.arange(-round(.32*sr),round(2.15*sr))/sr
            for family,kind in enumerate(['swap','stretch','sparse','beat']):
                for j,size in enumerate(AMT[:5]):
                    ref=REF[(j+family+3*r)%8]
                    nom=ref*2**(([-27,-19,-12,-5,4][(j+family)%5])/12+[-47.,17.,51.,-25.,33.][j]/1200)
                    def signal(move):
                        hz=nom*np.exp2(move/1200.)
                        ph=np.r_[0.,np.cumsum(np.pi*(hz[1:]+hz[:-1])/sr)]
                        # Harmonic amplitudes cross twice without a change to the oscillator phase.
                        cross=.5+.5*np.tanh((t-.46)/.028)-.5*(1.+np.tanh((t-.74)/.045))
                        if kind=='sparse':
                            x=np.sin(ph)+.012*np.sin(3*ph)
                        elif kind=='beat':
                            # Both components turn equally. Carrier is the stronger, lower component.
                            x=sum((np.sin(k*ph)+.965*np.sin(k*(ph+2*np.pi*2.1*(t-.64))+np.pi))/k for k in range(1,5))
                        else:
                            B=.00016 if kind=='stretch' else 0.
                            x=sum((.08+.92*(cross if k%2==0 else 1.-cross))*
                                  np.sin(ph*k*np.sqrt((1.+B*k*k)/(1.+B))+.6*k)/k**.72 for k in range(1,8))
                        return .128*np.clip(t/.02,0.,1.)*x
                    if j==0:
                        for mode in p.MODES:
                            key,a,_=run('fixed/'+kind,signal(t*0),sr,ref,mode,split=True)
                            y=p.rec.as_cents(a,nom)
                            valid=(a[:,0]/sr>=.56)&(abs(y)<=50)
                            delta=np.diff(y)[valid[1:]&valid[:-1]]
                            stationary.append(dict(key=key,kind=kind,mode=mode,rate=sr,
                                n=sum(valid),med_abs=num(np.median(abs(y[valid]))) if any(valid) else '',
                                steps1=sum(abs(delta)>1),steps3=sum(abs(delta)>3),
                                max_step=num(max(abs(delta))) if len(delta) else ''))
                    for delay in [.045,.16,.34]:
                        for change in [-1,1]:
                            # Each trajectory has two turns of the same absolute size. For
                            # reversals the final coordinate is zero, but tolerance uses step size.
                            for sign in [-1,1]:
                                mode=p.MODES[(j+family+r+int(round(delay*100)))%3]
                                start=.39+delay
                                end=start+.105
                                amount=size*sign
                                move=np.interp(t,[.235,.39,start,end],[0,amount,amount,(1+change)*amount])
                                key,a,_=run('turn/'+kind,signal(move),sr,ref,mode)
                                ts=a[:,0]/sr-.32
                                g=np.interp(ts,t,move)
                                y=p.rec.as_cents(a,nom)
                                valid=abs(y-g)<=50
                                progress=(y-amount)/(change*amount)
                                def first(threshold):
                                    hit=np.flatnonzero(valid&(ts>=start)&(ts<=end+.24)&(progress>=threshold))
                                    return num(1000*(ts[hit[0]]-start)) if len(hit) else ''
                                tail=valid&(ts>=end+.1)&(ts<=end+.6)
                                endpoint={}
                                for ms in (900,1200):
                                    k=np.flatnonzero((ts>=end+.1)&(ts<=end+ms/1000))[-3:]
                                    endpoint['valid'+str(ms)]=sum(valid[k])
                                    endpoint['in'+str(ms)]=int(all(valid[k]&(abs(y[k]-g[k])<=min(1,size/4))))
                                oscillators.append(dict(key=key,kind=kind,mode=mode,rate=sr,nominal=nom,delay=delay,
                                    amount=amount,next_step=change*amount,motion='reverse' if change<0 else 'continue',
                                    first_ms=first(.1),half_ms=first(.5),
                                    max_over=num(max(0.,max((y-g)[tail]*np.sign(change*amount)))) if any(tail) else '',
                                    **endpoint,**settle(ts,end,g,y,ts*0,0,change*amount)))
        assert len(oscillators)==480 and len(stationary)==24
    if ver=='15':np.savez(cache/'baseline.npz',**base)
    for name,rows in [('jobs',jobs),('cold',cold),('recordings',results),('controls',controls),
                      ('paired',dual),('synthetic',oscillators),('fixed',stationary)]:
        write(out,name+ver+'.csv',rows)
    write(out,'identity'+ver+'.csv',[dict(build=ver,core=digest(lib.read_bytes()),driver=digest(Path(p.c.__file__).read_bytes()),
         roster=digest(frozen.read_bytes()),n=len(jobs),mixed=sum(j['mixed'] for j in jobs),numpy=np.__version__)])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ver',choices=['15','16'])
    parser.add_argument('out',type=Path)
    parser.add_argument('cache',type=Path)
    a=parser.parse_args()
    replay(a.ver,a.out,a.cache)
