"""Audit control parity, time-aligned error, component excursions and per-stream changes."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev3/curves'))
from sweep import save
import numpy as np,sys,csv
from pathlib import Path
def score(root):
    def load(tag):
        path=here.parents[2]/"validation/v0.1.1-dev5/curves" if tag=="dev5" else root
        return list(csv.DictReader((path/(tag+'.csv')).open())),np.load(path/(tag+'.npz'))['native']
    l,x=load('dev5'); r,y=load('dev6')
    assert np.array_equal(x[:,[0,1,3]],y[:,[0,1,3]])
    assert len(l)==len(r)==1377
    pos=0;groups={};changes=[];events=[]
    for i,(a,b) in enumerate(zip(l,r,strict=True)):
        assert all(a[k]==b[k] for k in list(a)[:13]+['frames','n','missing','post','muted_late'])
        n=int(a['frames'])
        diff=np.where(x[pos:pos+n,2]!=y[pos:pos+n,2])[0]
        assert (a['stream']==b['stream'])==(not len(diff))
        for j in diff:
            events.append(dict(index=i,frame=j,sample=int(x[pos+j,0]),dev5=x[pos+j,2],dev6=y[pos+j,2]))
        pos+=n
        if len(diff):
            changes.append(dict(index=i,seed=a['seed'],scene=a['scene'],mode=a['mode'],ref=a['reference'],
                changed=len(diff),**{k+'_'+v:t[k] for k in list(a)[17:]for v,t in [('dev5',a),('dev6',b)]}))
        for k in ['scene','mode','sr','key','amount']:
            groups.setdefault((k,a[k]),[]).append((a,b,len(diff)))
        groups.setdefault(('all','all'),[]).append((a,b,len(diff)))
    assert pos==len(x)
    summary=[]
    for (k,v),group in groups.items():
        z=dict(by=k,value=v,total=len(group),changed=sum(u>0 for a,b,u in group),
               frames=sum(u for a,b,u in group),better=sum(float(b['abs_c'])<float(a['abs_c']) for a,b,u in group),
               worse=sum(float(b['abs_c'])>float(a['abs_c']) for a,b,u in group))
        for tag,rows in zip(('dev5','dev6'),list(zip(*group))[:2]):
            for field in list(l[0])[15:]:
                total=sum(float(r[field]) for r in rows)
                if field in ('abs_c','center_c'):
                    total=round(total/max(1,sum(int(r['n']) for r in rows)),6)
                else:total=int(total)
                z[field+'_'+tag]=total
        if k=='scene':print(v,z['changed'],z['frames'],z['better'],z['worse'],*[z[j+'_'+tag]for j in ('abs_c','center_c','conflict','step_error')for tag in ('dev5','dev6')])
        summary.append(z)
    save(root/'summary.csv',summary)
    for file,rows,header in [('changes.csv',changes,['index','seed','scene','mode','ref','changed']+
                                  [k+'_'+v for k in list(l[0])[17:] for v in ['dev5','dev6']]),
                             ('frames.csv',events,['index','frame','sample','dev5','dev6'])]:
        with (root/file).open('w',newline='') as f:
            w=csv.DictWriter(f,header,lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
if __name__=='__main__': score(Path(sys.argv[1]))
