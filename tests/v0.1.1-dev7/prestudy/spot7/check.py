from pathlib import Path
import csv,sys,subprocess,hashlib,io
import numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
W=Path.cwd(); work=W/'spot7'
D=W/'InstrumentTuner110_Dev'
R=D/'validation/v0.1.1-dev6'
T=D/'tests/v0.1.1-dev2'
A=W/'InstrumentTuner110_RealAudio'
sys.path[:0]=[str(T/'reversals'),str(D/'tests/release18/motion')]
import capture as cap, panel as p
p.c.END=p.END
read=cap.read
H=lambda a:hashlib.sha256(a).hexdigest()
clip={z['id']:z for z in read(A/'catalog.csv')}
fields='j branch enter output guide oldturn vel supported pluck clamp motion postdip age gate target'.split()+[v+str(k) for k in (1,2,3) for v in ('offset','spread','level','fast','fspread','flevel','lock','conf','crest')]
def replay(pcm,sr,mode,route,i,ref=440,job=True,suffix=''):
    home=work/('core'+str(i))
    if job:
        f=work/'sample'
        f.write_bytes(pcm)
        args=['player'];data=f'{sr} {ref} {mode} {route}\t{f}\n'.encode()
    else:
        args=['probe',str(sr),str(ref),mode,'mic'];data=pcm
    base=subprocess.run([home/args[0]]+args[1:],input=data,capture_output=True,check=True)
    check=subprocess.run([home/('observer'+suffix)/args[0]]+args[1:],input=data,capture_output=True,check=True)
    if not suffix:assert base.stdout==check.stdout
    raw=check.stdout.strip() if job else check.stdout
    vals=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=int(job),ndmin=2)
    obs=np.loadtxt(io.BytesIO(check.stderr),delimiter=',',ndmin=2)
    return H(raw),vals,[dict(zip(fields,x,strict=True)) for x in obs]
def write(file,rows):
    with file.open('w') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def hot():
    data=[]
    name='iop_sopsax_novib_pp_c5b5_077'
    r=next(q for q in read(D/'validation/v0.1.1-dev2/reversals/transfer/plan.csv') if q['id']==name);r['rate']=44100
    signals,lead,st,ss=cap.render(r,clip[name],A)
    for sign in (-1,1):
        buf=signals['historical',sign][0].tobytes()
        for mode in ('standard','basic'):
            meta=next(y for y in read(R/'safety/reversals/streams.csv') if y['id']==name and y['mode']==mode and y['set']=='transfer' and y['path']=='historical' and y['sign']==str(sign))
            assert H(buf)==meta['pcm']
            for i in (5,6):
                sha,vals,trace=replay(buf,44100,mode,'direct',i)
                assert sha==meta['dev'+str(i)],(sha,meta)
                for x in trace:
                    j=int(x['j']); assert abs(vals[j][2]-x['output'])<1e-6
                    data.append(dict(inst='sax',sign=sign,mode=mode,route='direct',v=i,ms=(vals[j][0]/44100-.5-.8)*1e3,**x))
    import gzip
    with gzip.open(R/'bank/inputs.csv.gz','rt') as h: hashes={z['file']:z['sha256']for z in csv.DictReader(h)}
    name='plk_oca_073_002'
    y,sr=sf.read(A/clip[name]['clip'])
    for route,amp in [('direct',1.),('mic',10**(-42/20))]:
        buf=(y*amp).astype('<f4').tobytes()
        assert H(buf)==hashes[name+'-48000-'+route]
        for i in [5,6]:
            sha,vals,trace=replay(buf,sr,'standard',route,i)
            samples=[q for q in read(R/'bank/changed.csv') if q['id']==name and q['route']==route and q['mode']=='standard' and q['panel']=='native']
            assert len(samples)==3
            for z in samples:
                assert float(z[f'dev{i}_hz'])==vals[vals[:,0]==float(z['sample'])][0][2]
            for x in trace:
                j=int(x['j']); assert abs(vals[j][2]-x['output'])<1e-6
                data.append(dict(inst='oca',sign=0,mode='standard',route=route,v=i,ms=(vals[j][0]/sr-.5)*1e3,**x))
    write(work/'hot.csv',data)
    print('hot',len(data),flush=True)
keys=lambda r:(r['id'],r['path'],r['mode'])
def departures():
    cases={keys(r):r for r in read(R/'real/departure-ledger.csv') if r['remaining']=='1'}
    manifest={keys(r):r for r in read(R/'real/streams.csv')}
    sources=[x for x in p.sources(A) if x['id']in {r[0] for r in cases}]
    def task(row):
        name=row['id'];batch=[];matched=[]
        for path,pcm,nominal,_,_,_,_,lead,_,_ in p.prepare(A,clip[name],row):
            if not any(k[1]==path and k[0]==name for k in cases):continue
            for mode in p.MODES:
                k=(name,path,mode)
                if k not in cases:continue
                trial=manifest[k]
                sha,vals,trace=replay(pcm.tobytes(),row['rate'],mode,'mic',6,row['ref'],False)
                assert sha==trial['dev6'],(sha,trial['dev6'])
                matched.append(k)
                for x in trace:
                    j=int(x['j']); assert abs(vals[j][2]-x['output'])<1e-6
                    batch.append(dict(id=name,path=path,mode=mode,ref=row['ref'],nom=nominal,ms=(vals[j][0]/row['rate']-lead-p.CURVES[path][0][-1])*1e3,**x))
        return batch,matched
    rows=[];checked=[]
    with ThreadPoolExecutor(5) as pool:
        for r,k in pool.map(task,sources):rows+=r;checked+=k
    assert set(checked)==set(cases)
    write(work/'dep.csv',rows)
    print('dep',len(checked),len(rows))
if __name__=='__main__':
    hot()
    departures()
