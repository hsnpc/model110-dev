"""Re-evaluate the two vibrato cases at 27 start positions per sample rate.

Use the dev6 time-mapped dry replay as the fixed reference throughout.
Only native replay outputs are cached. Check the nine original alignments
against the dev9 report. The other 18 starts are a separate cohort.
"""
from pathlib import Path
import argparse
import io
import subprocess
import sys
import gzip
import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root/'tests/release18/prestudy/utils'))
sys.path.insert(0, str(root/'tests/v0.1.1-dev3/holdout'))
import capture
from score import dry_reference, OBS_START, OBS_END

def digest(data):
    return hashlib.sha256(data).hexdigest()

def cents(a,grid):
    result=np.full(len(a),np.nan)
    live=a[:,1]==1
    result[live]=1200*np.log2(a[live,2]/grid)
    return result

def table(file, rows):
    f=io.StringIO()
    w=csv.DictWriter(f, list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    raw=f.getvalue().encode()
    file.write_bytes(gzip.compress(raw,mtime=0) if file.suffix=='.gz' else raw)

def assess(args):
    work=args.work
    results=[]; events=[]; inventory=[]; delayed=[]
    versions=['dev6','dev9']
    if args.dev10:versions.append('dev10')
    drivers={}
    for label in versions:
        player=work/label
        ident=digest(getattr(args,label).read_bytes())
        if label!='dev10':
            expect=(root/'validation'/('v0.1.1-'+label)/'build/native.sha256').read_text().split()[0]
            assert ident==expect,(ident,expect)
        subprocess.run(['g++','-std=c++17','-O3','-I'+str(args.app/'app/src/main/cpp'),
                        root/'tests/v0.1.1-dev2/reversals/jobs.cpp',getattr(args,label),
                        '-pthread','-o',player],check=True)
        drivers[label]=player,ident,digest(player.read_bytes())
    table(args.out/'crest-builds.csv',[dict(version=v,core=k,player=p) for v,(_,k,p) in drivers.items()])
    plan,cat=capture.schedule(args.audio)
    with gzip.open(root/'validation/v0.1.1-dev9/transfer/crests.csv.gz','rt') as f:
        past=list(csv.DictReader(f))
    past={(r['id'],r['mode'],r['path'],int(r['rate']),int(r['align27'])):r for r in past}
    assert len(past)==972
    for idx in (80,96):
        for rate in (44100,48000):
            row={**plan[idx],'rate':rate}
            ins,*_=capture.render(row,cat[row['id']],args.audio)
            paths=['dry','turn','vib','vibturn']
            def replay(align):
                pad=round({48000:1144,44100:1050}[rate]*align/27)
                group='extra' if align%3 else 'original'
                jobs=[]; pcm={}; lines=[]; frames=[]; streams=[]; shifts=[]
                for path in paths:
                    target=work/(str(align)+'-'+path+'.f32')
                    blob=bytes(4*pad)+ins[path][0].tobytes()
                    target.write_bytes(blob)
                    pcm[path]=digest(blob)
                    for mode in capture.PROFILES:
                        jobs.append(f'{rate} {row["ref"]} {mode} mic\t{target}\n')
                packet=''.join(jobs).encode()
                raw={}; shas={}
                for version,(player,core,bin_sha) in drivers.items():
                    key=digest((core+bin_sha+str(row['ref'])+str(rate)+str(pcm)+str(capture.PROFILES)).encode())
                    cache=work/(key+'.data')
                    if not cache.is_file():
                        cache.write_bytes(subprocess.check_output([player],input=packet))
                    data=cache.read_bytes().strip().split(b'\n\n')
                    assert len(data)==12
                    for i,block in enumerate(data):
                        k=version,paths[i//3],capture.PROFILES[i%3]
                        raw[k]=np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1)
                        shas[k]=digest(block)
                for path in paths:
                    for mode in capture.PROFILES:
                        item=dict(id=row['id'],mode=mode,path=path,rate=rate,group=group,align27=align,pad=pad)
                        a=raw['dev6',path,mode]
                        y={}
                        inv=dict(**item,pcm=pcm[path],frames=len(a))
                        for v in drivers:
                            r=raw[v,path,mode]
                            np.testing.assert_array_equal(r[:,[0,1,3,4,5]],a[:,[0,1,3,4,5]])
                            inv[v]=shas[v,path,mode]
                            y[v]=cents(r,row['grid'])
                        streams.append(inv)
                        if path=='dry':continue
                        _,tt,cen,vib,clock,_,_=ins[path]
                        t=(a[:,0]-pad)/rate-capture.LEAD
                        control=raw['dev6','dry',mode]
                        td=(control[:,0]-pad)/rate-capture.LEAD
                        follow=np.interp(t,tt,clock)
                        ref=dry_reference((td,cents(control,row['grid'])),np.where(abs(follow-t)<1e-8,t,follow))
                        ref+=np.interp(t,tt,cen+vib)
                        common=(t>=OBS_START)&(t<OBS_END)&np.isfinite(ref)
                        errors={}
                        for v in drivers:
                            e=abs(y[v]-ref)
                            common&=np.isfinite(e)&(e<=50)
                            errors[v]=e
                        measured=dict(**item,nominal=row['grid'],n=int(common.sum()))
                        pair=common[1:]&common[:-1]
                        for v,e in errors.items():
                            x=e[common]
                            measured[v+'_over5']=int((x>5).sum())
                            measured[v+'_sum']=float(x.sum())
                            measured[v+'_changed']=int((raw[v,path,mode][:,2]!=a[:,2]).sum())
                            steps=np.diff(y[v])[pair]
                            measured[v+'_step5']=int((abs(steps)>5).sum())
                            measured[v+'_residual_step5']=int((abs(steps-np.diff(ref)[pair])>5).sum())
                        if path=='vib':
                            center=ref-np.interp(t,tt,vib)
                            # Retain one common valid cohort throughout the lag sweep.
                            window=common.copy()
                            targets={'center':center}
                            for delay in (0.,.5,1.,1.5,2.):
                                u=t-delay*np.median(np.diff(t))
                                source=np.interp(u,tt,clock)
                                values=dry_reference((td,cents(control,row['grid'])),source)
                                targets[str(delay)]=values+np.interp(u,tt,cen+vib)
                            for target in targets.values():
                                window&=np.isfinite(target)
                            assert np.max(abs(ref[window]-targets['0.0'][window]),initial=0)<1.e-6
                            for lag,target in targets.items():
                                stats=dict(**item,lag_hops=lag,n=int(window.sum()))
                                for v in versions:
                                    delta=abs(y[v]-target)[window]
                                    stats[v+'_over5']=int((delta>5).sum())
                                    stats[v+'_sum']=float(delta.sum())
                                shifts.append(stats)
                        if path!='dry':
                            prior=past[row['id'],mode,path,rate,align]
                            for field in ('n','dev6_over5','dev9_over5','dev9_changed','dev6_sum','dev9_sum'):
                                assert abs(float(prior[field])-measured[field])<1e-7,(prior,measured)
                        changed=np.logical_or.reduce([raw[v,path,mode][:,2]!=a[:,2] for v in versions])
                        for j in np.flatnonzero(changed):
                            frames.append(dict(**item,index=j,ms=t[j]*1000,supported=int(common[j]),ref=ref[j],
                                               **{v:y[v][j] for v in versions}))
                        lines.append(measured)
                return lines,frames,streams,shifts
            with ThreadPoolExecutor(args.jobs) as pool:
                for items,edits,inventory_rows,shift_rows in pool.map(replay,[3*i for i in range(9)]+[i for i in range(27) if i%3]):
                    results.extend(items); events.extend(edits); inventory.extend(inventory_rows); delayed.extend(shift_rows)
            print('Captured',row['id'],rate,flush=True)
    assert len(results)==972 and len(inventory)==1296
    table(args.out/'crests.csv.gz',results)
    table(args.out/'crest-changes.csv',events)
    table(args.out/'crest-hashes.csv.gz',inventory)
    summaries=[]
    for src in sorted({r['id']for r in results}):
        for group in ['original','extra']:
            for path in ['turn','vib','vibturn']:
                g=[r for r in results if r['id']==src and r['path']==path and r['group']==group]
                pairs=sum(r['n'] for r in g)
                item=dict(id=src,group=group,path=path,streams=len(g),shared=pairs)
                for v in drivers:
                    for k in ('over5','changed','step5','residual_step5'):
                        item[v+'_'+k]=sum(r[v+'_'+k] for r in g)
                    item[v+'_mae']=sum(r[v+'_sum'] for r in g)/pairs
                summaries.append(item)
                print(item)
    table(args.out/'crest-summary.csv',summaries)
    assert len(delayed)==6*2*27*2*3
    table(args.out/'crest-delay.csv.gz',delayed)
    delays=[]
    for key in sorted({(r['id'],r['group'],r['lag_hops']) for r in delayed}):
        group=[r for r in delayed if key==(r['id'],r['group'],r['lag_hops'])]
        count=sum(r['n'] for r in group)
        row=dict(id=key[0],group=key[1],lag_hops=key[2],shared=count)
        for v in versions:
            row[v+'_over5']=sum(r[v+'_over5'] for r in group)
            row[v+'_mae']=sum(r[v+'_sum'] for r in group)/count
        delays.append(row)
    table(args.out/'crest-delay-summary.csv',delays)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('dev6','dev9','dev10','work','app','out','audio'):
        p.add_argument('--'+key,type=Path,required=key!='dev10')
    p.add_argument('--jobs',type=int,default=2)
    args=p.parse_args()
    args.work.mkdir(parents=True,exist_ok=True)
    args.out.mkdir(parents=True,exist_ok=True)
    assess(args)
