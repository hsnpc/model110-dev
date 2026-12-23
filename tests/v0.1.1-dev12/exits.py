"""Compare the same physical input callbacks at every dev10 return and four later hops."""
from pathlib import Path
import json, sys
import numpy as np
from audit import read,write,settle
work,out=map(Path,sys.argv[1:])
vs=('9','10','11','12')
events=[];groups=[];traces=[];overview=[]
for r in read(out/'matched.csv'):
    key=r['pcm']+'-'+r['mode']
    z=np.load(work/'audio'/(key+'.npz'))
    m=json.loads(str(z['meta']))
    turn=r['kind']=='turn'
    ts=m['start']+(settle.CURVES[r['path']][0][-1]+float(r['delay'])*.001 if turn else 0.)
    cap={v:np.loadtxt(work/v/(key+'.csv'),delimiter=',') for v in vs}
    a=cap['9']
    t=a[:,0]/m['row']['rate']-ts
    ref=a[np.searchsorted(t,0)-1,3]
    valid=(a[:,1]>0)&(a[:,3]==ref)&(ref>0)
    edges=valid&np.roll(valid,1)
    window=(t>=(0 if turn else -.53))&(t<(.24 if turn else .5))
    flags={v:x[:,2]!=a[:,2] for v,x in cap.items()}
    if not np.any(flags['10']|flags['11']|flags['12']): continue
    with np.errstate(divide='ignore',invalid='ignore'):
        y={v:np.where(valid,1200*np.log2(x[:,2]/ref),np.nan) for v,x in cap.items()}
    labels={k:r[k] for k in ('id','path','kind','turn','mode','pad','delay','pcm')}
    name=('harp' if r['id'].startswith('orch_') else 'accordion')+('_up' if float(r['turn'])>0 else '_down' if turn else '_tail')
    for i in np.flatnonzero((t>=(-.15 if turn else -.53))&(t<=.5)):
        rec=dict(**labels,group=name,ms=round(t[i]*1000,5),target=ref)
        for v in vs:rec['c'+v]=round(y[v][i],6) if valid[i] else ''
        traces.append(rec)
    shifts={v:edges&window&np.roll(flags[v],1)&~flags[v] for v in vs}
    if name=='harp_tail' and r['kind']!='silence':continue # identical prefix
    for b in ['10','11','12']:
        for i in np.flatnonzero(shifts[b]):
            rec=dict(**labels,group=name,anchor=b,ms=t[i]*1000)
            stop=i
            while stop<i+5 and stop<len(t) and edges[stop]:stop+=1
            rec['hops']=stop-i
            for v in vs:
                d=y[v][i:stop]-y[v][i-1]
                delta=np.diff(y[v][i-1:stop])
                rec['jump'+v]=delta[0]
                rec['peak'+v]=max(abs(delta))
                rec['drift'+v]=d[-1]
                rec['travel'+v]=sum(abs(delta))
                rec['wrong'+v]=int(float(r['turn'])*delta[0]<0 and abs(delta[0])>1)
            events.append(rec)
for b,name in sorted({(r['anchor'],r['group']) for r in events}):
    g=[r for r in events if (r['anchor'],r['group'])==(b,name)]
    for v in vs:
        C=lambda k:np.abs([r[k+v]for r in g])
        rec=dict(anchor=b,group=name,arm=v,n=len(g),full=sum(r['hops']==5 for r in g),over1=sum(C('jump')>1),over5=sum(C('jump')>5),
                 opposite=sum(C('wrong')),max_jump=max(C('jump')),gt5_in5=sum(C('peak')>5),max_in5=max(C('peak')),
                 max_drift=max(C('drift')),avg_travel=np.mean(C('travel')))
        overview.append(rec)
write(out,'edges.csv',events)
write(out,'returns.csv',overview)
write(out,'pitch.csv',traces)
print(len(events),len(traces))
