"""Historical matched hold and continuous response with the original frozen scoring clocks."""
import csv,gzip,io,os,sys,subprocess,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
dev=Path(os.environ['DEV'])
scratch=Path(os.environ['SCRATCH'])
tests=dev/'tests'
v=dev/'validation/v0.1.1-dev15/transfer'
bank=Path(os.environ['AUDIO'])
work=Path('transfer'); out=Path('report/transfer')
for d in (work,out):d.mkdir(exist_ok=True,parents=True)
jobs=int(os.environ['JOBS'])
def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open())as h:return list(csv.DictReader(h))
def save(name,rows):
    with (out/name).open('w',newline='')as h:
        w=csv.DictWriter(h,rows[0]);w.writeheader();w.writerows(rows)
def stats(tag,before,after,k,n):
    def hit(r):
        return np.array([float(z[k]) if z[k]!='' else np.nan for z in r])
    a,b=hit(before),hit(after)
    assert len(a)==len(b)==n
    mask=np.isfinite(a)&np.isfinite(b)
    def q(x):return [float(t) for t in np.nanpercentile(x,[50,90])]
    info=dict(trials=n,event=k,dev15=int(np.isfinite(a).sum()),dev16=int(np.isfinite(b).sum()),
          lost=int(sum(np.isfinite(a)&~mask)),gained=int(sum(np.isfinite(b)&~mask)),matched=int(sum(mask)),
          slower=int(sum(b[mask]>a[mask]+1e-7)),faster=int(sum(b[mask]<a[mask]-1e-7)),
          dev15_ms=q(a),dev16_ms=q(b),paired_dev15_ms=q(a[mask]),paired_dev16_ms=q(b[mask]))
    print(tag,info,flush=True)
    (out/(tag+'.json')).write_text(json.dumps(info,indent=2)+'\n')

def reverse(ver):
    sys.path.insert(0,str(tests/'v0.1.1-dev15/transfer'))
    from cross15 import p,digest
    p.c.END=p.END
    from hashlib import sha256
    old={(z['id'],int(z['side']),z['mode']):z for z in read(v/'hold/streams.csv.gz') if z['build']=='dev15'}
    reference=[z for z in read(v/'hold/timing.csv.gz')if z['arm']=='paired' and z['build']=='dev15']
    stamps,levels=p.CURVES['reverse']
    start,end=stamps[-2:]
    cat={z['id']:z for z in read(bank/'catalog.csv')}
    rendered=os.getenv('REPLAY16','dev16') if ver=='16' else 'dev'+ver
    exe=scratch/rendered/'probe'
    def task(r):
        name,sr=r['id'],r['rate']
        pad=round(r['pad_index']*{44100:1050,48000:1144}[sr]/9)
        nom,t0,_,render=p.c.render_source(bank,cat[name],r['off'],440,sr)
        stopped=np.interp(t0,stamps[:-1],levels[:-1])*r['amount']
        records=[];logs=[]
        hist=scratch/rendered/'hist'/(str(r['index'])+'.npz')
        with np.load(hist) as data:
            for mode in p.MODES:
                movements=[];targets=[]
                for side in (1,-1):
                    k=f"reverse_{side*r['amount']:g}_{r['pad_index']}"
                    anchor=old[name,side,mode]
                    assert str(data[k+'_pcm'])==anchor['reversal']
                    pcm,mapped=render(side*stopped,False)
                    raw=np.pad(pcm,(pad,0)).tobytes()
                    assert sha256(raw).hexdigest()==anchor['pcm']
                    tr=np.loadtxt(io.BytesIO(subprocess.check_output([exe,str(sr),str(r['ref']),mode,'mic'],input=raw)),delimiter=',')
                    sha=lambda x:sha256(x.tobytes()).hexdigest()
                    h=digest(tr)
                    if ver=='15':assert h==anchor['output']
                    logs.append(dict(id=name,mode=mode,side=side,pcm=anchor['pcm'],dev15=anchor['output'],output=h,
                               detection_changed=int(sha(tr[:,[0,1,3]])!=anchor['detection']),rings_changed=int(sha(tr[:,6:])!=anchor['rings'])))
                    t,clock,target,_=data[k]
                    def aligned(x,warp,y):
                        err=x-y-r['drift']
                        residual=p.c.near_at(warp,np.where(abs(err)<=50,err,np.nan),t)
                        want=p.c.near_at(warp,y,t)
                        return residual+want,want
                    obs,want=aligned(data[k+'_'+mode],clock,target)
                    hold,want0=aligned(p.rec.as_cents(tr,nom),np.interp(t,t0,mapped),np.interp(t,t0,side*stopped))
                    direction=np.sign(r['amount'])*side
                    movements.append((obs-hold)*direction)
                    targets.append((want-want0)*direction)
                delta=.5*sum(movements)
                expected=.5*sum(targets)
                interval=(t>=start)&(t<start+.240)&(expected>=.1)
                def confirmed(ok):
                    k=np.flatnonzero(ok[1:]&ok[:-1])+1
                    return 1000*(t[k[0]]-start) if len(k) else ''
                records.append(dict(id=name,family=r['family'],mode=mode,amount=r['amount'],
                    scheduled=sum(interval),supported=sum(interval&np.isfinite(delta)),
                    correct=confirmed(interval&(delta>.1)),halfway=confirmed(interval&(delta>=abs(r['amount']))),
                    overshoot=sum(interval&(t>=end)&(delta>2*abs(r['amount'])+1)),
                    wrong=sum(interval&(delta<-.1)),weak=sum(interval&(abs(delta)<=.1)),right=sum(interval&(delta>.1))))
        return records,logs
    rows=[];logs=[]
    with ThreadPoolExecutor(jobs) as pool:
        for i,(records,traces) in enumerate(pool.map(task,p.sources(bank)),1):
            rows+=records;logs+=traces
            if i%12==0:print('Holds',ver,i,flush=True)
    for a,b in zip(rows,reference,strict=True):
        for k in (a if ver=='15' else ['id','family','mode','amount']):
            assert str(a[k])==b[k] or (k in ['correct','halfway'] and abs(float(a[k])-float(b[k]))<1e-7),(k,a,b)
    save('holds'+ver+'.csv',rows);save('hold-streams'+ver+'.csv',logs)
    if ver=='16':stats('reversal',reference,rows,'correct',288)

def series(ver):
    sys.path.insert(0,str(tests/'v0.1.1-dev13/transfer'))
    import panel13 as panel
    app,core=map(Path,(os.environ['APP'+ver],os.environ['CORE'+ver]))
    tag='dev'+ver
    # Reuse a completed group only with its original core and unmodified trace file.
    from hashlib import sha256
    stamp=sha256(core.read_bytes()).hexdigest()
    original_capture=panel.multiple.capture
    def checkpoint(meta,catalog,exe,args):
        x=args.work/(str(meta['key'])+'.npz')
        path=x.with_suffix('.receipt')
        if x.is_file() and path.is_file():
            saved=json.loads(path.read_text())
            if saved['core']==stamp and saved['npz']==sha256(x.read_bytes()).hexdigest():
                return saved['rows']
        records=original_capture(meta,catalog,exe,args)
        tmp=path.with_suffix('.part')
        tmp.write_text(json.dumps(dict(core=stamp,npz=sha256(x.read_bytes()).hexdigest(),rows=records),default=lambda v:v.item()))
        tmp.replace(path)
        return records
    panel.multiple.capture=checkpoint
    panel.capture('series',tag,bank,work,out,app,core)
    current=read(work/'series'/tag/'streams.csv')
    original=read(v/'series/streams.csv.gz')
    logs=[]
    for x,y in zip(current,original,strict=True):
        assert all(x[k]==y[k] for k in ('key','mode','sign','id','pcm','frames'))
        changes={k+'_changed':int(x[k]!=y['dev15_'+k]) for k in ('stream','detection','rings')}
        if ver=='15':assert not any(changes.values())
        logs.append(x|changes)
    save('series-streams'+ver+'.csv',logs)
    edits=[r for r in read(v/'series/changes.csv.gz') if r['build']=='dev15' and r['sign']=='0']
    rows=[]
    reference=[r for r in read(v/'series/arms.csv.gz') if r['build']=='dev15']
    for meta in read(out/'series/plan.csv'):
        key=meta['key']
        with np.load(work/'series/dev15'/(key+'.npz')) as a,np.load(work/'series'/tag/(key+'.npz')) as b:
            for mode in panel.PROFILES:
                fixed=a['0_'+mode].copy()
                for item in edits:
                    if item['mode']==mode and item['key']==key:
                        j=int(item['j'])
                        assert fixed[j,2]==float(item['hz'])
                        fixed[j,2]=float(item['hz13'])
                for sign in (-1,1):
                    res=panel.arms(meta,b[f'{sign}_{mode}'],fixed,b['0_'+mode],sign)
                    rows.append(dict(key=key,id=meta['id'],mode=mode,sign=sign,family=meta['family'],**res))
    for x,y in zip(rows,reference,strict=True):
        for k in ('key','id','mode','sign','family')+ (('half','half_ms','valid','late') if ver=='15' else ()):
            assert str(x[k])==y[k],(k,x,y)
    save('series'+ver+'.csv',rows)
    if ver=='16':stats('series',reference,rows,'half_ms',1152)
if __name__=='__main__':
    {'series':series,'reverse':reverse}[sys.argv[1]](sys.argv[2])
