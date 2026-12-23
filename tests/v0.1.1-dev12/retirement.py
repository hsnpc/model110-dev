"""Run inputs to release. Check the actual published estimate state rather than inferring activity from a fixed cutoff."""
from pathlib import Path
import os,sys,subprocess as sp,json,io,hashlib,functools
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audit import read,write,settle
work,out=map(Path,sys.argv[1:])
records=read(out/'matched.csv')
vs=('9','10','11','12')
root=work/'release'
def instrument(v):
    f=root/v
    f.mkdir(exist_ok=True,parents=True)
    app=Path(os.environ['APP'+v]);src=app/'app/src/main/cpp'
    core=Path(os.environ['CORE'+v])
    if v=='9':return settle.c.driver(app,core,f)
    flag='partialEstimate_' if v=='10' else 'partialTrack_'
    code=(src/'mono/mono_engine.cpp').read_text()
    hook='    return published;'
    assert code.count(hook)==1
    obs='''    if (%s.hz > 0.0 && %s.end == input_.end_)
        std::fprintf(stderr,"%%llu,%%.17g,%%.17g,%%d,%%u\\n",static_cast<unsigned long long>(input_.end_/input_.hop_),%s.hz,lastMonoHz_,int(%s.split),unsigned(%s));
'''%(flag,flag,flag,flag,('0' if v=='10' else flag+'.gaps'))
    temp=f/'publish.cpp'
    temp.write_text('#include <cstdio>\n'+code.replace(hook,obs+hook))
    copy=f/'probe.a'
    copy.write_bytes(core.read_bytes())
    sp.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(src),temp,'-c','-o',f/'core_12.o'],check=True)
    sp.run(['ar','rcs',copy,f/'core_12.o'],check=True)
    return settle.c.driver(app,copy,f)
exe={v:instrument(v) for v in vs}
def replay(r):
    key=r['pcm']+'-'+r['mode']
    z=np.load(work/'audio'/(key+'.npz'))
    m=json.loads(str(z['meta']))
    turn=r['kind']=='turn'
    ts=m['start']+(settle.CURVES[r['path']][0][-1]+float(r['delay'])*.001 if turn else 0.)
    sr=m['row']['rate']
    data=z['pcm'].tobytes()
    assert hashlib.sha256(data).hexdigest()==r['pcm']
    if turn:data+=bytes(4*round(sr*.55))
    raw={};observed={};last={}
    for v in vs:
        orig=(work/v/(key+'.csv')).read_bytes()
        run=sp.run([exe[v],str(sr),str(m['row']['ref']),r['mode'],'mic'],input=data,capture_output=True,check=True)
        assert run.stdout.startswith(orig) and hashlib.sha256(orig).hexdigest()==r['dev'+v]
        x=raw[v]=np.loadtxt(io.BytesIO(run.stdout),delimiter=',')
        np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(raw['9'],2,axis=1))
        observed[v]={int(x[int(row[0])-1,0]):row[1:] for row in np.loadtxt(io.BytesIO(run.stderr),delimiter=',',ndmin=2)} if run.stderr else {}
        on=np.isin(x[:,0],list(observed[v]))
        if v!='9':
            assert all(not changed or present for changed,present in zip(x[:,2]!=raw['9'][:,2],on))
            assert all(x[i,2]==observed[v][int(x[i,0])][0] for i in np.flatnonzero(on))
        last[v]=on
        assert not on[-1],key
    t=x[:,0]/sr-ts
    edges=(x[:,1]>0)&(np.roll(x[:,1],1)>0)&(x[:,3]==np.roll(x[:,3],1))
    steps={v:1200*np.log2(np.maximum(q[:,2],1.)/np.maximum(np.roll(q[:,2],1),1.)) for v,q in raw.items()}
    win=(t>=(0 if turn else -.07))&edges
    labels={k:r[k]for k in ('id','path','kind','turn','mode','pad','delay','pcm')}
    label=('harp' if r['id'].startswith('orch_') else 'accordion')+('_up' if float(r['turn'])>0 else '_down' if turn else '_tail')
    lines=[];record=dict(**labels,group=label,watched=int(sum(win)),last_ms=t[-1]*1000)
    for v in vs:
        d=steps[v];on=last[v];leaves=(~on)&np.roll(on,1)&(t>=(0 if turn else -.07))
        edge=leaves&edges
        post=win&(t>=.24)
        for tag,mask in [('full',win),('post',post),('exit',edge)]:
            for threshold in (1,5):
                record[tag+str(threshold)+'_'+v]=sum(mask&(abs(d)>threshold))
            record[tag+'max_'+v]=max(abs(d[mask]),default=0.)
            record[tag+'opp_'+v]=sum(mask&(np.sign(float(r['turn']))*d < -1))
        record['active_'+v]=sum(on)
        record['end_'+v]=sum(leaves)
        record['edge_'+v]=sum(edge)
        record['postEdge_'+v]=sum(edge&post)
        record['endWithLossOrSwitch_'+v]=sum(leaves&~edges)
        if v=='9':continue
        for i in np.flatnonzero(leaves):
            h=observed[v][int(x[i-1,0])]
            lines.append(dict(**labels,group=label,version=v,ms=t[i]*1000,tracked_target=int(edges[i]),
                              last_offset=1200*np.log2(h[0]/h[1]),split=int(h[2]),gaps=int(h[3]),
                              **{'jump'+a:steps[a][i] if edges[i] else '' for a in vs}))
    return record,lines
with ThreadPoolExecutor(max_workers=int(os.getenv('JOBS',2))) as pool:result=list(pool.map(replay,records))
cases=[r for r,_ in result]
summary=[]
for name in sorted({r['group'] for r in cases}):
    rows=[r for r in cases if r['group']==name]
    for v in vs:
        q=dict(group=name,arm=v,n=len(rows),pairs=sum(r['watched'] for r in rows))
        for k in rows[0]:
            if k.endswith('_'+v):
                q[k.rsplit('_',1)[0]]=(max if 'max' in k else sum)(r[k] for r in rows)
        summary.append(q)
write(out,'release.csv',cases)
write(out,'release-edges.csv',[r for _,lines in result for r in lines])
write(out,'release-summary.csv',summary)
print('Validated all published prefixes',len(cases)*len(vs),'with trailing silence, releases and target changes')
