"""Locate deviations on stress trajectories. Keep duplicate PCM groups visible."""
import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tests/v0.1.1-dev4'))
from stress import signal,sha,compile_driver,save

def read(p):
    return list(csv.DictReader(p.open()))

def audit(folder,old,new,branches):
    labels=read(folder.parent/'real/branches.csv')
    executables={'dev5':old,'dev6':new}
    for rule in sorted({r['disabled']for r in labels}):
        dest=branches/rule
        lib=dest/'variant.a'
        assert sha(lib.read_bytes())==next(r['core'] for r in labels if r['disabled']==rule)
        executables[rule]=compile_driver(Path(os.environ['FINAL_APP']),lib,dest)
    cases=[]
    details=[]
    for panel in ['stress','blind']:
        left=read(root/'validation/v0.1.1-dev5/curves'/(panel+'5.csv'))
        right=read(folder/(panel+'6.csv'))
        for a,b in zip(left,right,strict=True):
            if a['stream']==b['stream']:continue
            pcm,t,sr,ref,hz,start,stop,lo,hi,dist=signal(int(b['i']),b['scene'],panel=='blind')
            assert sha(pcm)==a['pcm']==b['pcm']
            sample=dict(panel=panel,scene=b['scene'],index=b['i'],mode=b['mode'],pcm=b['pcm'],delta=dist)
            data={}
            for name,exe in executables.items():
                raw=subprocess.check_output([exe,str(sr),str(ref),b['mode'],'mic',str(hz)],input=pcm)
                if name in ['dev5','dev6']:
                    assert sha(raw)=={'dev5':a,'dev6':b}[name]['stream']
                elif sha(raw)==b['stream']:continue
                data[name]=np.loadtxt(io.BytesIO(raw),delimiter=',')
            x,y=data['dev5'],data['dev6']
            assert np.array_equal(x[:,np.r_[0:5,7:39]],y[:,np.r_[0:5,7:39]])
            clock=x[:,0]/sr
            l,h=[np.interp(clock,t,v) for v in (lo,hi)]
            c,d=[1200*np.log2(np.maximum(.01,z[:,5])/hz) for z in (x,y)]
            edited=np.flatnonzero(c!=d)
            case=dict(**sample,edits=len(edited),before=int(sum(clock[edited]<start)),late=int(sum(clock[edited]>=stop)),
                      rules='+'.join(list(data)[2:]),step5_delta=int(b['step5'])-int(a['step5']),
                      over5_delta=int(b['over5'])-int(a['over5']),opposite_delta=int(b['opposite'])-int(a['opposite']))
            cases.append(case)
            for j in np.unique(np.clip(np.r_[edited-1,edited,edited+1],0,len(c)-1)):
                row=dict(**sample,frame=j,changed=int(c[j]!=d[j]),from_start_ms=1000*(clock[j]-start),
                         from_stop_ms=1000*(clock[j]-stop),low=l[j],high=h[j],tracked=int(x[j,4]),
                         mid_step=.5*(l[j]+h[j]-l[j-1]-h[j-1]) if j else 0)
                for tag,z in [('dev5',c),('dev6',d)]:
                    row[tag]=z[j]
                    row[tag+'_outside']=max(0,l[j]-z[j],z[j]-h[j])
                    row[tag+'_step_error']=z[j]-z[j-1]-row['mid_step'] if j else 0
                details.append(row)
    save(folder/'stress-focus.csv',cases)
    save(folder/'stress-neighbors.csv',details)
    for row in cases:print(row['panel'],row['scene'],row['index'],row['mode'],row['edits'],row['before'],row['late'],row['rules'],row['over5_delta'])
if __name__=='__main__':audit(*map(Path,sys.argv[1:]))
