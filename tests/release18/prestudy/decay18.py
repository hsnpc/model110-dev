"""Supply exact frequencies, source evidence and publication paths for v017 late errors."""
import sys,os,math,hashlib,io,csv,subprocess
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
D,A,F,WORK,R,P,BIN=[Path(os.environ[k])for k in ('D','A','F','WORK','R','P','BIN')]
E=D/'tests/release17'
os.environ.update(LAB=str(WORK),APP=str(A),AUDIO=str(R),OUT=str(WORK/'unused'))
sys.path.insert(0,str(E/'decay'))
from bank import byid,read,write,prep,pcm,sha,mark
from report import assess
from line_check import candidates
OUT=P/'results'
def replay(r,pad=0):
    c=byid[r['id']]
    rate,route,mode=int(r['rate']),r['route'],r['mode']
    orig=pcm(c,rate,route)
    if not orig.exists():prep(c)
    file=WORK/'one.f32'
    if pad:file.write_bytes(bytes(4*pad)+orig.read_bytes())
    else:file=orig
    cmd=[WORK/'trace'/('pro' if mode=='prostrong' else 'play'),str(rate),'standard' if mode=='standard' else 'strong','-',route]
    child=subprocess.run(cmd,input=(str(file)+'\n').encode(),capture_output=True,check=True)
    raw=child.stdout.decode().strip()
    data=np.loadtxt(io.StringIO(raw),delimiter=',',skiprows=1)
    paths={}
    for log in child.stderr.decode().splitlines():
        vals=log.split(',')
        if vals[0]!='D':continue
        sel,series,out,prior,lock,repaired,over,ns,clarity,onset=map(float,vals[2:])
        assert abs(series-out)<1e-6 or not series
        kind='decay' if (not series and out) else 'series' if (series and abs(sel-series)>1e-6) else 'selection' if sel else 'blank'
        i=int(vals[1])-1
        assert abs(out-data[i,2])<1e-5
        paths[i]=(kind,prior,lock,repaired,over,ns,clarity,onset)
    s=data[:,0]-rate//2-pad
    keep=np.flatnonzero((s>=0)&(s<round(float(c['available_ms'])*rate/1000)))
    f=440*2**((int(c['midi'])-69)/12)
    hz=data[keep,2]
    track=''.join(mark(h,int(c['midi']))for h in hz)
    return f,hz,s[keep]*1000/rate,[paths.get(i,('blank',0,0,0,0,0,0,0))for i in keep],hashlib.sha256(raw.encode()).hexdigest(),track
def main():
    cache={}
    group=[]
    rows=read(OUT/'late-runs.csv')
    checks={(*p.name.split('-')[:3],z['id']):z['sha'] for p in (F/'decay').glob('*-17.csv') for z in read(p)}
    for index,r in enumerate(rows):
        key=(r['rate'],r['route'],r['mode'],r['id'])
        if key not in cache:cache[key]=replay(r)
        f,hz,t,paths,digest,track=cache[key]
        assert digest==checks[key] and track==r['track']
        i,j=int(r['late_start']),int(r['j'])
        assert len(hz[i:j])>=3
        orders=np.rint(hz[i:j]/f).astype(int)
        order_errors=1200*np.log2(hz[i:j]/(f*np.maximum(1,orders)))
        close=np.where((abs(order_errors)<=50)&(orders>=2)&(orders<=8),orders,0)
        q,n=Counter(close.tolist()).most_common(1)[0]
        sustained=q if q>=2 and any(np.all(close[k:k+3]==q) for k in range(len(close)-2)) else 0
        a,b=max(500.,float(r['start'])),float(r['stop'])
        assert b>a
        obs=assess(r['id'],a,b)
        spec=candidates(r['id'],a,b)
        both=bool(obs['evidence']=='falling' and obs['supported'] and spec['spectral'])
        cnt=Counter(p[0] for p in paths[i:j])
        group.append(dict(**r,order=sustained,matched_order_hops=int(n) if sustained else 0,
                independent_checks=int(both),period=obs['corr'],drop=obs['drop_db'],lines=obs['lines'],
                spectral=spec['spectral'],selection=cnt['selection'],series=cnt['series'],decay=cnt['decay'],
                first_path=paths[i][0],median_hz=round(np.median(hz[i:j]),6),first_hz=round(hz[i],6)))
        if index%100==0:print(index,'of',len(rows),flush=True)
    write(OUT/'late-detail.csv',group)
    print('Reproduced native streams',len(cache))
    stats=[]
    for name,g in [('all',group),('label_ok',[z for z in group if not z['review']]),('postlock',[z for z in group if z['stage']!='unestablished' and not z['review']]),('first_lock_missing',[z for z in group if z['stage']=='unestablished' and not z['review']])]:
        for k,part in [('any',g),('upper',[r for r in g if r['order']]),('upper_supported',[r for r in g if r['order'] and r['independent_checks']])]:
            st=dict(group=name,kind=k,runs=len(part),clips=len({r['id']for r in part}),
                    orders_2=sum(r['order']==2 for r in part),orders_3=sum(r['order']==3 for r in part),
                    orders_4=sum(r['order']==4 for r in part),decay_any=sum(bool(r['decay'])for r in part),
                    **{key:sum(r[key]for r in part)for key in ['selection','series','decay']})
            stats.append(st)
    write(OUT/'late-summary.csv',stats)
    review=[]
    for r in read(F/'decay/off-guide.csv'):
        key=(r['rate'],r['route'],r['mode'],r['id'],r['pad'])
        if key not in cache:cache[key]=replay(r,int(r['pad']))
        f,hz,t,paths,_,_=cache[key]
        j=int(np.argmin(np.abs(t-float(r['ms']))))
        assert abs(t[j]-float(r['ms']))<.001 and abs(hz[j]-float(r['hz17']))<1e-4
        kind,prior,lock,repaired,over,ns,clarity,onset=paths[j]
        review.append(dict(id=r['id'],ms=r['ms'],mode=r['mode'],rate=r['rate'],route=r['route'],pad=r['pad'],
                      hz=r['hz17'],source=r['near_label_hz'],partial_snapshot=r['strongest_hz'],kind=kind,
                      prior_hz=prior,previous_hits=int(lock),previous_repairs=int(repaired),
                      suspected=int(over),period_hz=ns,period_clarity=clarity,onset=int(onset)))
    write(OUT/'adverse-traces.csv',review)
if __name__=='__main__':main()
