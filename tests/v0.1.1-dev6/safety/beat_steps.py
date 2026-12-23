"""Measure within-threshold differences on directly changed beat streams."""
import csv, gzip, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev1/beats'))
from render import START,STOP,ANCHORS,components,save

def rows(p):
    with p.open() as f:return list(csv.DictReader(f))

def evaluate(old,new,out):
    changed=[];steps=[];full=[]
    with gzip.open(old/'frames.f64.gz','rb') as a,gzip.open(new/'frames.f64.gz','rb') as b:
        for r,s in zip(rows(old/'manifest.csv'),rows(new/'manifest.csv'),strict=True):
            n=int(r['frames'])
            x,y=[np.frombuffer(h.read(n*30*8),dtype='<f8').reshape(n,30) for h in (a,b)]
            assert all(r[k]==s[k] for k in r if k!='stream_sha256')
            assert np.array_equal(x[:,np.r_[0:2,3:30]],y[:,np.r_[0:2,3:30]])
            for k in ('strings','lead_samples','rate','seed'):r[k]=int(r[k])
            for k in ('hz','spacing_hz','amount'):r[k]=float(r[k])
            t=(x[:,0]-r['lead_samples'])/r['rate']
            cents=lambda hz:1200*np.log2(np.maximum(hz,.1)/r['hz'])
            tones=cents(components(t,r)); lo=tones.min(0); hi=tones.max(0)
            center=.5*(lo+hi)
            away=lambda hz:np.maximum(0,np.maximum(cents(hz)-hi,lo-cents(hz)))
            different=x[:,2]!=y[:,2]
            frames=(x[:,1]==1)
            assert np.all(frames[different])
            labels={k:r[k] for k in ('index','seed','mode','strings','path','anchor','balance','hz')}
            a4,a5=cents(x[:,2]),cents(y[:,2])
            e4,e5=away(x[:,2]),away(y[:,2])
            for tag,watch in [('all',np.ones(n,dtype=bool)),('scheduled',(t>=START)&(t<=STOP+.60)),
                              ('dip',(abs(t-ANCHORS[r['anchor']])<=.048)&(r['strings']>1))]:
                mask=watch[1:]&frames[1:]&frames[:-1]
                # Use the known movement of the interval midpoint only as a diagnostic.
                step4,step5=(abs(np.diff(signal-center))[mask] for signal in (a4,a5))
                full.append(dict(**labels,window=tag,frames=int(watch.sum()),missing=int((watch&~frames).sum()),
                        changed=int((watch&different).sum()),steps=int(mask.sum()),
                        affected_steps=int((mask&(different[1:]|different[:-1])).sum()),
                        over1_dev5=int((step4>1).sum()),over1_dev6=int((step5>1).sum()),
                        over5_dev5=int((step4>5).sum()),over5_dev6=int((step5>5).sum()),
                        added1=int(((step4<=1)&(step5>1)).sum()),removed1=int(((step4>1)&(step5<=1)).sum()),
                        added5=int(((step4<=5)&(step5>5)).sum()),removed5=int(((step4>5)&(step5<=5)).sum()),
                        absolute_dev5=step4.sum(),absolute_dev6=step5.sum()))
            for j in np.flatnonzero(different):
                changed.append(dict(**labels,frame=j,time_ms=t[j]*1000,from_dip_ms=(t[j]-ANCHORS[r['anchor']])*1000,
                      scored=int(START<=t[j]<=STOP+.60),low=lo[j],high=hi[j],dev5=a4[j],dev6=a5[j],delta=a5[j]-a4[j],
                      range_dev5=e4[j],range_dev6=e5[j],center_dev5=abs(a4[j]-center[j]),center_dev6=abs(a5[j]-center[j])))
            for j in np.flatnonzero((different[1:]|different[:-1])&frames[1:]&frames[:-1])+1:
                steps.append(dict(**labels,frame=j,time_ms=t[j]*1000,from_dip_ms=(t[j]-ANCHORS[r['anchor']])*1000,
                         dev5=a4[j]-a4[j-1],dev6=a5[j]-a5[j-1],center=center[j]-center[j-1]))
    summaries=[]
    for zone in ('all','scheduled','dip'):
        for name,select in [('all',lambda r:True),('fixed',lambda r:r['path']=='fixed'),
                            ('fixed-multi',lambda r:r['path']=='fixed' and r['strings']>1),('moving',lambda r:r['path']!='fixed')]:
            cases=[r for r in full if r['window']==zone and select(r)]
            summaries.append(dict(window=zone,group=name,streams=len(cases),**{k:sum(r[k] for r in cases) for k in list(full[0])[9:]}))
    save(out/'adjacent.csv',summaries)
    if changed:save(out/'deviations.csv',changed)
    if steps:save(out/'steps.csv',steps)
    for name,filter_ in [('all',lambda r:True),('fixed',lambda r:r['path']=='fixed'),
                         ('trough',lambda r:abs(r['from_dip_ms'])<=48)]:
        v=[r for r in changed if filter_(r)]
        pairs=[r for r in steps if filter_(r)]
        print(name,len(v),'frames',len(set(r['index'] for r in v)),'streams',sum(r['scored'] for r in v),'scored')
        for item in ('range','center'):
            x,y=[np.array([r[item+'_'+vrs] for r in v])for vrs in ('dev5','dev6')]
            print(item,*(round(np.sum(k),5) for k in (x,y)),'improved/worse',sum(y<x),sum(y>x))
        x,y=[np.array([abs(r[vrs]-r['center']) for r in pairs])for vrs in ('dev5','dev6')]
        print('steps',len(x),'sum',x.sum(),y.sum(),'over 1',sum(x>1),sum(y>1),'over5',sum(x>5),sum(y>5),
              'added',sum((y>5)&(x<=5)),'removed',sum((x>5)&(y<=5)))
        print('fixed steps bounds',max(x,default=0.),max(y,default=0.))
    assert rows(old/'stationary.csv')==rows(new/'stationary.csv')
    save(out/'stationary.csv',rows(new/'stationary.csv'))
    assert rows(old/'trials.csv')==rows(new/'trials.csv')
    print('All scheduled score columns matched.')

if __name__=='__main__':evaluate(*map(Path,sys.argv[1:]))
