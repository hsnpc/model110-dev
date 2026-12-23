from check import *
import shutil
sys.path.insert(0,str(D/'tests/v0.1.1-dev6'))
from audit import rate,orders
root=work/'core6'; android=W/'dev6/InstrumentTuner110_Android'; cpp=android/'app/src/main/cpp'
f=root/'releaseclamp';f.mkdir(exist_ok=True)
view=f/'diag.a'
shutil.copyfile(root/'core.a',view)
options=['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp)]
code=(cpp/'mono/strobe.cpp').read_text()
before='detCents = std::clamp(detCents, monoKalman_.x - 1.60, monoKalman_.x + 0.95);'
assert code.count(before)==1
src=f/'strobe.cpp';src.write_text(code.replace(before,'// Numerical bound disabled for the host comparison only.'))
obj=f/'core_20.o'
subprocess.run(options+['-c',src,'-o',obj],check=True)
subprocess.run(['ar','rcs',view,obj],check=True)
p.c.driver(android,view,f)
clock=D/'validation/v018/motion/v017'
ids={keys(r):r for r in read(clock/'inputs.csv')}
trials={keys(r):r for r in read(R/'real/cases.csv') if r['version']=='dev6' and r['guide']=='fixed'}
sha6={keys(r):r for r in read(R/'real/streams.csv')}
refs=dict(np.load(clock/'controls.npz'))
def advance(row):
    name=row['id'];sr=row['rate'];out=[];diag=[]
    for path,pcm,nominal,t,mapped,target,gain,lead,rt,rc in p.prepare(A,clip[name],row):
        if path in ('dry','fixed'):continue
        stop=p.CURVES[path][0][-1]
        for mode,h,v,raw in p.c.traces(root/'probe',pcm,sr,row['ref']):
            k=(name,path,mode); e=trials[k]
            assert sha6[k]['dev6']==v and ids[k]['pcm_sha256']==h
            x=raw[:,0]/sr-lead
            where=np.interp(x,t,mapped)
            move=np.interp(x,t,target)
            src=p.rec.interpolate(rt,rc,where)
            ctrl='fixed' if path=='through' else 'dry'
            ref=p.c.near_at(x,refs[name+'_'+ctrl+'_'+mode],where)
            alt=subprocess.check_output([f/'probe',str(sr),str(row['ref']),mode,'mic'],input=pcm.tobytes())
            alt=np.loadtxt(io.BytesIO(alt),delimiter=',')
            assert np.array_equal(raw[:,0], alt[:,0])
            r={k:e[k] for k in ['id','path','mode','family','amount']}
            r.update(change=int(np.any(raw[:,2]!=alt[:,2])),det=int(np.any(raw[:,1]!=alt[:,1])),
                 target=int(np.any(raw[:,3]!=alt[:,3])),strobe=int(np.any(raw[:,6:]!=alt[:,6:])))
            for tag,y in [('dev6',raw),('diag',alt)]:
                z=p.rec.as_cents(y,nominal)
                q,u,pk=rate(x,stop,move,z,ref,row['drift'],row['amount'])
                if tag=='dev6':
                    for col in ['arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','hold1','hold5','valid']:
                        assert q[col]==int(e[col])
                    start=u
                    if q['departed']:
                        idx=np.argmin(abs((x-stop)*1e3-q['departure_ms']))
                        for name2,j in [('first',idx-2),('confirm',idx),('peak',pk)]:
                            obs={c:e[c] for c in ['id','path','mode','family','amount']}
                            obs.update(when=name2,ms=(x[j]-stop)*1000,arrival_ms=(x[start]-stop)*1000,
                                 referr=z[j]-ref[j]-move[j],specerr=z[j]-src[j]-move[j],
                                 move_seen=z[j]-z[start],ref_move=ref[j]-ref[start],spec_move=src[j]-src[start])
                            for delay in (0,1,2):
                                short,long,sure,cluster,est=orders(pcm,row,nominal,lead,x,start-delay,j-delay)
                                obs['n'+str(delay)]=len(cluster)
                                obs['delta'+str(delay)]=est
                                obs['mis'+str(delay)]=obs['move_seen']-est
                            diag.append(obs)
                for field in ['arrived','eligible_after','departure_ms','arrival_ms','departed','over1_run','over5_run','terminal3','hold','hold1','hold5','valid','outside','absolute_c']:
                    r[tag+'_'+field]=q[field]
                supported=(x>=stop+.1)&(x<=stop+.6)&(np.abs(z-move-row['drift'])<=50)&(np.abs(ref-row['drift'])<=50)
                after=(np.arange(len(x))>start)&supported
                missed=(np.abs(z-move-ref)>min(1,.25*abs(row['amount'])))&after
                r[tag+'_fixed']=int(any(missed[2:]&missed[1:-1]&missed[:-2])) if int(e['eligible_after']) else ''
                r[tag+'_eval']=int(any(after[2:]&after[1:-1]&after[:-2])) if int(e['eligible_after']) else ''
            out.append(r)
    return out,diag
res=[];summary=[]
with ThreadPoolExecutor(6) as pool:
    for n,(r,q) in enumerate(pool.map(advance,p.sources(A))):
        res+=r;summary+=q
        if n%16==0:print(n,len(res),len(summary),flush=True)
write(work/'sensitivity.csv',res)
write(work/'orders.csv',summary)
print('ok',len(res),len(summary))
