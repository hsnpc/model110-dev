"""Probe return motion at 27 offsets and compare the same dry-guide clocks."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import io
import os
import subprocess
import sys
import tempfile
import numpy as np

D=Path(__file__).resolve().parents[3]
OLD=D/'validation/v0.1.1-dev7/safety'
sys.path.insert(0,str(D/'tests/v0.1.1-dev7/safety'))
from changed import player, read, save, V, c, G
sys.path.insert(0,str(G))
from compare import score

NAMES=(('orch_harp_065_mf_db27eb','transfer'),('ext_handchimes_070_30f2180a',''),('iop_sopsax_novib_pp_c5b5_077','transfer'))
BANDS={'before':(.25,.58),'moving':(.58,.8),'early':(.8,.9),'after':(.8,np.inf)}
def sha(q):
    return hashlib.sha256(q).hexdigest()
def namekey(r):
    return r['id'],r['mode'],int(r['pad']),int(r['sign'])
def run(job):
    item,rate,align,waves,lead,spec_t,spec,exe,grid,version,cached,old=job
    batch=[]; keys=[]; res=[]; changes=[]
    pad=round(1050*align/27)
    with tempfile.TemporaryDirectory() as scratch:
        for (path,sgn),(pcm,*_) in waves.items():
            signal=bytes(4*pad)+pcm.tobytes()
            inp=Path(scratch)/str(sgn)
            inp.write_bytes(signal)
            for mode in c.MODES:
                batch.append(f"{rate} 440 {mode} direct\t{inp}\n")
                keys.append((path,sgn,mode,sha(signal)))
        raw=subprocess.check_output([exe],input=''.join(batch).encode()).strip().split(b'\n\n')
    arrays={}
    f=cached/version/f'{item}-{align}.npz'
    for (path,sgn,mode,pcm),block in zip(keys,raw,strict=True):
        mat=np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1)
        key=f'{mode}_{sgn}'
        arrays[key]=mat
        stamp=dict(id=item,mode=mode,align27=align,pad=pad,sign=sgn,pcm=pcm,stream=sha(block))
        original=old.get(namekey(stamp))
        if original and version!='dev8':
            assert pcm==original['pcm'] and stamp['stream']==original[version]
        cohort='historical' if original and original['historical']=='1' else 'nearby' if original else 'extended'
        stamp['cohort']=cohort
        t=(mat[:,0]-pad)/rate-lead
        def note(m): return np.where(m[:,1]==1,1200*np.log2(np.maximum(m[:,2],.01)/grid),np.nan)
        y=note(mat)
        def get(label,k):
            if label==version:return arrays[k]
            with np.load(cached/label/f.name) as b:return b[k]
        dry=get('dev6',mode+'_0')
        if version!='dev6':
            for tag in ['dev6']+(['dev7'] if version=='dev8' else []):
                np.testing.assert_array_equal(mat[:,[0,1,3,4,5]],get(tag,key)[:,[0,1,3,4,5]])
        if sgn==0:
            res.append(dict(stamp,guide='dry'))
            continue
        _,tx,delta,clock=waves[path,sgn]
        offset=np.interp(t,tx,delta)
        src=np.interp(t,tx,clock)
        src=np.where(abs(src-t)<1e-8,t,src)
        z=note(dry)
        guide=np.interp(src,(dry[:,0]-pad)/rate-lead,np.where(abs(z)<=50,z,np.nan),left=np.nan,right=np.nan)
        acoustic=np.interp(src,spec_t,spec,left=np.nan,right=np.nan)
        if version!='dev6':
            ref=get('dev6',key)
            older=ref if version=='dev7' else get('dev7',key)
            for j in np.flatnonzero((mat[:,2]!=ref[:,2])|(older[:,2]!=ref[:,2])):
                x=dict(stamp,frame=j,from_stop_ms=round((t[j]-.8)*1000,6),control=guide[j]+offset[j],spectral=acoustic[j]+offset[j],dev6=note(ref)[j],dev7=note(older)[j])
                x[version]=y[j]
                changes.append(x)
        for typ,g in [('control',guide),('spectral',acoustic)]:
            q=dict(stamp,guide=typ)
            z=score('historical',20*sgn,t,y,offset,g)
            for k in ('arrival','ms','lost','strict','hold5','wrong','blank','all_legs'):q[k]=z[k]
            live=np.isfinite(g)&(abs(g)<=50)&np.isfinite(y)&(abs(y-offset)<=50)
            for title,(a,b) in BANDS.items():
                sel=live&(t>=a)&(t<b)
                e=abs(y-offset-g)[sel]
                q[title+'_n']=len(e)
                q[title+'_over5']=int((e>5).sum())
                q[title+'_abs']=sum(e)
            if original and typ=='control' and version!='dev8':
                for k in ('moving_n','moving_over5','after_n','after_over5'):
                    assert q[k]==int(original[k+'_'+version])
            res.append(q)
    np.savez(f,**arrays)
    return res,changes

def main(app,core,version,audio,folder,out):
    target=folder/version
    target.mkdir(parents=True,exist_ok=True)
    out.mkdir(parents=True,exist_ok=True)
    if version!='dev8':
        assert sha(core.read_bytes())==(OLD/(version+'-native.sha256')).read_text().split()[0]
    exe=player(app,core,target)
    old={namekey(r):r for r in read(OLD/'reversals/nearby.csv') if r['guide']=='control'}
    assert len(old)==108
    bank={r['id']:r for r in read(audio/'catalog.csv')}
    tasks=[]
    for item,sub in NAMES:
        r=next(z for z in read(V/sub/'plan.csv') if z['id']==item)
        rate=r['rate']=int(r['rate'])
        assert rate==44100 and float(r['ref'])==440 and float(r['off'])==0
        source=c.render(r,bank[item],audio)
        grid=440*np.exp2((int(r['midi'])-69)/12)
        for align in range(27):tasks.append((item,rate,align,*source,exe,grid,version,folder,old))
    with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
        rows,changes=zip(*pool.map(run,tasks))
    rows=[r for g in rows for r in g]
    changes=[r for g in changes for r in g]
    if changes:save(out/(version+'-diff.csv'),changes)
    movements=[r for r in rows if r['guide']!='dry']
    dry=[r for r in rows if r['guide']=='dry']
    assert len(movements)==972 and len(dry)==243
    save(out/(version+'-dry.csv'),dry)
    save(out/(version+'-turns.csv'),movements)
    groups=[]
    for item,_ in NAMES:
        for guide in ('control','spectral'):
            for cohort in ('historical','nearby','extended','all'):
                g=[r for r in movements if r['id']==item and r['guide']==guide and (cohort=='all' or r['cohort']==cohort)]
                if not g:continue
                stat=dict(id=item,guide=guide,cohort=cohort,trials=len(g))
                for k in list(g[0])[list(g[0]).index('arrival'):]:
                    nums=[r[k] for r in g if r[k]!='']
                    stat[k]=float(np.median(nums)) if k=='ms' and nums else sum(nums)
                groups.append(stat)
                if guide=='control':print(item,version,cohort,len(g),*(stat[k] for k in ('moving_n','moving_over5','moving_abs','early_over5','arrival','lost','strict','hold5')),flush=True)
    save(out/(version+'-groups.csv'),groups)
if __name__=='__main__':
    a,b,v,catalog,t,p=sys.argv[1:]
    main(Path(a),Path(b),v,Path(catalog),Path(t),Path(p))
