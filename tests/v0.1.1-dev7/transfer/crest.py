"""Explore two vibrato peaks across two rates and nine alignments using frozen motion plans."""
import argparse
from pathlib import Path
import io
import subprocess
import sys

import numpy as np

root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tests/release18/prestudy/utils'))
sys.path.insert(0,str(root/'tests/v0.1.1-dev3/holdout'))
import capture
from score import dry_reference, OBS_START, OBS_END


def cents(a,grid):
    values=np.full(len(a),np.nan)
    live=a[:,1]==1
    values[live]=1200*np.log2(a[live,2]/grid)
    return values


def assess(args):
    folder=args.work
    plan,cat=capture.schedule(args.audio)
    results=[]
    drivers={}
    for label in ['dev6','initial','dev7']:
        player=folder/label
        subprocess.run(['g++','-std=c++17','-O3','-I'+str(args.app/'app/src/main/cpp'),
                        root/'tests/v0.1.1-dev2/reversals/jobs.cpp',getattr(args,label),
                        '-pthread','-o',player],check=True)
        drivers[label]=player
    for idx in (80,96):
        for rate in (44100,48000):
            row={**plan[idx],'rate':rate}
            ins,*_=capture.render(row,cat[row['id']],args.audio)
            paths=['dry','turn','vib','vibturn']
            for align in range(9):
                pad=round({48000:1144,44100:1050}[rate]*align/9)
                jobs=[]
                for path in paths:
                    target=folder/(path+'.f32')
                    target.write_bytes(bytes(4*pad)+ins[path][0].tobytes())
                    for mode in capture.PROFILES:
                        jobs.append(f'{rate} {row["ref"]} {mode} mic\t{target}\n')
                captures={}
                packet=''.join(jobs).encode()
                for version,player in drivers.items():
                    data=subprocess.check_output([player],input=packet).strip().split(b'\n\n')
                    assert len(data)==12
                    for i,block in enumerate(data):
                        raw=np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1)
                        captures[version,paths[i//3],capture.PROFILES[i%3]]=raw
                for path in paths[1:]:
                    _,tt,cen,vib,clock,_,_=ins[path]
                    for mode in capture.PROFILES:
                        a=captures['dev6',path,mode]
                        t=(a[:,0]-pad)/rate-capture.LEAD
                        control=captures['dev6','dry',mode]
                        td=(control[:,0]-pad)/rate-capture.LEAD
                        follow=np.interp(t,tt,clock)
                        ref=dry_reference((td,cents(control,row['grid'])),np.where(abs(follow-t)<1e-8,t,follow))
                        ref+=np.interp(t,tt,cen+vib)
                        common=(t>=OBS_START)&(t<OBS_END)&np.isfinite(ref)
                        errors={}
                        for v in drivers:
                            r=captures[v,path,mode]
                            np.testing.assert_array_equal(r[:,[0,1,3,4,5]],a[:,[0,1,3,4,5]])
                            e=abs(cents(r,row['grid'])-ref)
                            common&=np.isfinite(e)&(e<=50)
                            errors[v]=e
                        measured=dict(id=row['id'],nominal=row['grid'],mode=mode,path=path,rate=rate,
                                      align=align,base_coordinate=int(align==plan[idx]['align'] and rate==plan[idx]['rate']),
                                      n=int(common.sum()))
                        for v,e in errors.items():
                            x=e[common]
                            measured[v+'_over5']=int((x>5).sum())
                            measured[v+'_sum']=float(x.sum())
                            measured[v+'_changed']=int((captures[v,path,mode][:,2]!=a[:,2]).sum())
                        results.append(measured)
                print(idx,rate,align,flush=True)
    assert len(results)==324
    capture.save(args.out/'crests.csv',results)
    summaries=[]
    for src in sorted({r['id']for r in results}):
        for path in ['turn','vib','vibturn']:
            g=[r for r in results if r['id']==src and r['path']==path]
            pairs=sum(r['n'] for r in g)
            item=dict(id=src,path=path,streams=len(g),shared=pairs)
            for v in drivers:
                item[v+'_over5']=sum(r[v+'_over5'] for r in g)
                item[v+'_mae']=sum(r[v+'_sum'] for r in g)/pairs
                item[v+'_changed']=sum(r[v+'_changed'] for r in g)
            summaries.append(item)
    capture.save(args.out/'crest-summary.csv',summaries)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('dev6','initial','dev7','app','work','audio','out'):
        p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args()
    args.work.mkdir(parents=True,exist_ok=True)
    args.out.mkdir(parents=True,exist_ok=True)
    assess(args)
