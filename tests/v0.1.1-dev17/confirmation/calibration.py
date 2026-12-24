"""Calibrated measurement inputs. Never pad a missing tail or score an inferred endpoint."""
from confirm_inputs import *
from score_reserve import metric,adverse_steps
import pandas as pd

TRAJECTORIES=[('static',0.)]+[(name,s*amp) for name,amp in [
    ('drift',6.),('fine',.3),('fine',.5),('fine',.75),('fine',1.),('bend',11.),('reverse',11.)] for s in (1,-1)]


def stimuli(sr,i):
    # L8 two-level array. Each pair of binary factors occurs twice at each rate.
    b0,b1,b2=[int(bool(i & (1<<k))) for k in range(3)]
    weak,stretch,decay=b0,b1,b2
    vibrato,swap,beat,positive=b0^b1,b0^b2,b1^b2,b0^b1^b2
    second=(1 if positive else -1)*(16. if stretch else .24)
    mode=p.MODES[i%3]
    nominal=[147.3,221.1,329.6,442.4,329.6,442.4,147.3,221.1][i]
    lead=round(.4*sr)
    t=np.arange(-lead,round(2.085*sr))/sr
    cross=.5*np.tanh((t-.35)/.035)-.5*np.tanh((t-.65)/.038)
    h1=(.19 if weak else 1.)*(1-.6*cross*swap)
    h2=(.78 if weak else .23)*(1+1.7*cross*swap)
    env=.107*np.clip(t/.016,0.,1.)*np.exp(-.89*decay*np.clip(t,0.,None))
    for path,amount in TRAJECTORIES:
        ts=([.21,.36,.44,.575] if path=='reverse' else
            [.21,.796] if path=='drift' else [.32,.52])
        cmd=np.interp(t,ts,[0.,-amount,-amount,0.] if path=='reverse' else [0.,amount])
        truth=cmd+vibrato*2.6*np.sin(2*np.pi*4.6*t)
        freq=nominal*np.exp2(truth/1200.)
        ph=np.r_[0.,np.cumsum(np.pi*(freq[1:]+freq[:-1])/sr)]
        def carrier(phase):
            return h1*np.sin(phase)+h2*np.sin(2*phase*np.exp2(second/1200.)+.4)+.12*np.sin(3*phase+.53)
        x=carrier(ph)
        if beat:
            # A second oscillator has the same commanded motion and 2.1 Hz offset.
            # Both partial sets approach cancellation while the command is moving.
            x-=.965*carrier(ph+2*np.pi*2.1*(t-.423))
        x=x*env
        assert np.max(abs(x))<1
        for cut in (0,6*HOP[sr]):
            pcm=x[cut:].astype('<f4').tobytes()
            d=dict(rate=sr,profile=i,mode=mode,nominal=nominal,weak=weak,stretch=stretch,
                   decay=decay,vibrato=vibrato,swap=swap,beat=beat,second=second,
                   path=path,amount=amount,cut=cut,pcm=sha(pcm),mixed=int(cut==0 and
                        (path=='static' or (path=='reverse' and amount>0))))
            yield d,pcm,t,truth,ts[0],ts[-1],(lead-cut)/sr


def mixdriver(ver):
    text=(WORK/'dev16/composite.cpp').read_text().replace(
        'while (const auto n=std::fread(data.data(),sizeof(float),data.size(),stdin))',
        '''const size_t sizes[]={1,17,239,255,3,77,101,256,2,223};
        size_t j=0;
        while (const auto n=std::fread(data.data(),sizeof(float),sizes[(j++)%10],stdin))''')
    assert 'sizes[' in text
    src=CACHE/('mixed'+ver+'.cpp')
    src.write_text(text)
    app=Path(os.environ['APP'+ver])/'app/src/main/cpp'
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(app),src,os.environ['CORE'+ver],
                    '-pthread','-o',CACHE/('mixed'+ver)],check=True)


def measure(job):
    sr,i=job
    rows=[]
    full={}
    for d,pcm,t,truth,start,stop,lead in stimuli(sr,i):
        y={}
        row=d.copy()
        assert d['pcm'] in frozen
        for ver in ('16','17'):
            raw=replay((CANDIDATE_HOME if ver=='17' else WORK/('dev'+ver))/'probe',pcm,sr,440,d['mode'])
            if d['mixed']:
                assert raw==replay(CACHE/('mixed'+ver),pcm,sr,440,d['mode'])
            a=parse(raw)
            row['stream'+ver]=sha(raw)
            if ver=='16':
                base=a
            else:
                np.testing.assert_array_equal(np.delete(base,2,axis=1),np.delete(a,2,axis=1))
            ts=a[:,0]/sr-lead
            move=np.interp(ts,t,truth)
            y[ver]=p.rec.as_cents(a,d['nominal'])
            q=metric(ts,stop,move,y[ver],ts*0,0,d['amount'] or 4.)
            valid=abs(y[ver]-move)<=50
            err=abs(y[ver]-move)
            for ms in (900,1200):
                end=stop+ms/1000
                assert ts[-1]>=end
                tri=np.flatnonzero((ts>=stop+.1)&(ts<=end))[-3:]
                assert len(tri)==3 and ts[tri[-1]]>=end-.025
                ok=bool(valid[tri].all())
                q['support'+str(ms)]=int(ok)
                q['in'+str(ms)]=int(ok and err[tri].max()<=min(1.,abs(d['amount'] or 4.)/4))
            key=d['path'],d['amount'],ver
            if d['cut']==0:
                full[key]=a.copy()
                q.update(common='',over1='',support_change='')
            else:
                b=full.pop(key)
                _,j,k=np.intersect1d(a[:,0]+d['cut'],b[:,0],return_indices=True)
                ya=y[ver][j]
                yb=p.rec.as_cents(b[k],d['nominal'])
                common=(ts[j]>=0)&np.isfinite(ya)&np.isfinite(yb)
                q['common']=int(common.sum())
                q['over1']=int((abs(ya[common]-yb[common])>1).sum())
                q['support_change']=int(((ts[j]>=0)&(np.isfinite(ya)!=np.isfinite(yb))).sum())
            row.update({k+ver:v for k,v in q.items()})
        row.update(adverse_steps(ts,start,stop,move,0,y['16'],y['17']))
        row.update(frames=len(ts),edits=int((base[:,2]!=a[:,2]).sum()))
        rows.append(row)
    assert not full
    return rows


if __name__=='__main__':
    jobs=[(sr,i) for sr in HOP for i in range(8)]
    manifest=OUT/'calibration-inputs.csv'
    if sys.argv[1]=='freeze':
        rows=[d for job in jobs for d,*_ in stimuli(*job)]
        assert len(rows)==len({x['pcm'] for x in rows})==480
        write_csv(manifest,rows)
        print('calibration',sha(manifest.read_bytes()))
    else:
        assert sha(manifest.read_bytes())==sys.argv[1]
        frozen={x['pcm'] for x in read(manifest)}
        for ver in ('16','17'):
            mixdriver(ver)
        with Pool(N) as pool:
            values=[z for group in pool.map(measure,jobs) for z in group]
        assert len(values)==480 and sum(z['mixed'] for z in values)==32
        write_csv(OUT/'calibration.csv.gz',values)
