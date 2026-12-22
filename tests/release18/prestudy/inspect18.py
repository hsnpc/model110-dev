"""Join field and movement evidence with the v017 engine logs."""
from preflight import read,write,F,D,WORK,OUT,grouped,runs,count,intervals,replay
import numpy as np
from collections import Counter
import io, csv,gzip,sys,hashlib
from pathlib import Path
def arr(key,field=False):
    h=WORK/'logs'
    a=np.loadtxt(io.BytesIO(gzip.decompress((h/(key+'.csv.gz')).read_bytes())),delimiter=',',skiprows=int(field))
    dat=decode_log(gzip.decompress((h/(key+'.log.gz')).read_bytes()),a)
    return a,dat
def decode_log(raw,a):
    d={k:np.zeros(len(a),dtype=float) for k in 'win base output motion dip age mage lock catchup onset same vel h1 h2 h3 selected series measured prior locked repair over nsdf clarity attack'.split()}
    for line in raw.decode().splitlines():
        k,seq,*row=line.split(',')
        l=int(seq)-1
        for n,v in zip(('win base output motion dip age mage lock catchup onset same vel h1 h2 h3' if k=='S'else 'selected series measured prior locked repair over nsdf clarity attack').split(),row,strict=True):
            d[n][l]=float(v)
    assert np.allclose(d['measured'],a[:,2],rtol=1e-10)
    return d
def absolute(v,g):
    return abs(1200*np.log2(np.maximum(v,.001)/g))
def field():
    stable=read(OUT/'field-windows.csv')
    points=read(F/'field/components.csv')
    keys={(r['mode'],int(r['pad']),int(r['turn'])):r for r in stable}
    rows=[];sweep=[]
    for row in read(F/'field/streams.csv'):
        if row['clip']!='2608':continue
        key=row['trace']
        if not (WORK/'logs'/(key+'.csv.gz')).is_file():
            raise ValueError('Missing '+key)
        a,d=arr(key,True)
        t=replay.p.cap.Trial('2608',row['mode'],int(row['pad'])).clock()
        assert len(t)==len(a)
        assert hashlib.sha256(gzip.decompress((WORK/'logs'/(key+'.csv.gz')).read_bytes())).hexdigest()==row['sha256_17']
        def rng(mask):
            return {k:count(mask & x) for k,x in [('motion',d['motion']>0),('dip',d['age']>0),('dip_seed',d['dip']>0),('meas_tail',(d['series']==0)&(a[:,2]>0)),('old_tail',(d['selected']==0)&(d['series']>0)),('catchup',d['catchup']>0),('same',d['same']>0)]}
        shift=np.zeros(len(t),bool)
        for spec in replay.p.field.TURNS:
            turn=int(spec['turn']);f,g=float(spec['from_hz']),float(spec['to_hz'])
            inside=(t>=float(spec['begin_s'])) & (t<float(spec['end_s']))
            shift|=inside
            old=keys.get((row['mode'],int(row['pad']),turn))
            if old is None:continue
            ticks=[r for r in points if int(r['turn'])==turn and int(r['terminal'])]
            tm=np.array([int(r['tick']) for r in ticks])/48000
            j=np.searchsorted(t,tm)
            j-=t[j]-tm>tm-t[j-1]
            ok=np.array([bool(int(r['usable']))for r in ticks])
            sound=ok & (absolute(np.array([float(r['guide_hz'] or 0.) for r in ticks]),g)<=5)
            assert count(sound)==int(old['source_near'])
            hz=a[j,2]
            assert count(ok & (absolute(hz,g)<=5))==int(old['hit'])
            e=1200*np.log2(np.maximum(hz,.001)/g)*np.sign(g-f)
            lag=sound&(hz>0)&(e< -5)
            q={k:old[k]for k in ('turn','mode','pad','order','outcome')}
            q.update(held=int(old['held']),delayed=int(old['failed_after_hit']),never=int(old['never3']),
                     lag=count(lag),lag_5_to_50=count(lag&(e>=-50)),lag_over_50=count(lag&(e< -50)),
                     lag_over_100=count(lag&(e< -100)),ahead=count(sound&(e>5)),blank=count(sound&(hz==0)),
                     on_goal=count(sound&(absolute(hz,g)<=5)),opportunities=count(sound),**rng(inside))
            for name,x in [('win',d['win'][j]),('base',d['base'][j]),('nsdf',d['nsdf'][j]),('line1',d['h1'][j]),('line2',d['h2'][j]/2),('line3',d['h3'][j]/3)]:
                q['lag_'+name]=count(lag&(absolute(x,g)<=5))
            q['lag_basewin']=count(lag&(absolute(d['win'][j],g)<=5)&(d['base'][j]>0))
            q['lag_intact']=count(lag&(d['base'][j]>0))
            q['lag_onset']=count(lag&(d['attack'][j]>0))
            q['lag_dip']=count(lag&(d['age'][j]>0))
            q['lag_motion']=count(lag&(d['motion'][j]>0))
            q['lag_w3']=int(bool(len(runs(lag&(absolute(d['win'][j],g)<=5)))))
            q['lag_h3']=int(bool(len(runs(lag&(absolute(d['h3'][j]/3,g)<=5)))))
            rows.append(q)
        sweep.append(dict(key=key,n=count(shift),**rng(shift)))
    assert len(rows)==351 and len(sweep)==27
    totals=grouped(rows,['mode','turn','order','outcome'],list(rows[0])[5:])
    print('turns',len(rows),'logs',len(sweep),{k:sum(r[k] for r in sweep)for k in list(sweep[0])[1:]})
    print('end',{k:sum(r[k]for r in rows)for k in list(rows[0])[5:]})
    for r in totals:
        if r['group']=='turn':print(r['name'],*[r[k]for k in ['lag','lag_over_50','lag_win','lag_base','lag_line1','lag_line3','lag_intact','lag_motion','lag_onset','lag_w3']])
    write('field-states',rows)
    write('field-by-turn',totals)
    write('field-paths',sweep)
def motion():
    reports=[];events=[]
    for k,r,t,c,ctl,x,y,valid,start,stop,amp in intervals():
        a,d=arr('-'.join(k))
        at=a[:,0]/float(r['sr'])-.4
        i=np.flatnonzero(at>=.2)
        assert np.allclose(t,at[i],atol=1e-6)
        z=d['age'][i]>0
        corrected=z&(d['motion'][i]<=0)&(d['base'][i]>0)&(absolute(a[i,2],d['base'][i].clip(.001))>0.00001)
        edges=np.flatnonzero(np.diff(np.r_[False,corrected,False].astype(int))!=0)
        direction=np.sign(amp)
        def vals(j):
            return dict(at=round(t[j],6),age=int(d['age'][i[j]]),residual=round(float((y[j]-ctl[j]-c[j])*direction),4)if valid[j]else '',
                displacement=round(float((y[j]-ctl[j])*direction),4)if valid[j]else '',
                base_gap=round(float(1200*np.log2(a[i[j],2]/d['base'][i[j]])*direction),4)if d['base'][i[j]]>0 else '')
        q=dict(id=k[0],mode=k[1],path=k[2],family=r['family'],change=amp)
        for l,h in zip(edges[::2],edges[1::2]):
            z1=vals(h-1); z2=vals(h) if h<len(t) else {key:''for key in z1}
            step=float(z2['displacement'])-float(z1['displacement']) if z2['displacement']!='' and z1['displacement']!='' else None
            events.append(dict(**q,begin=t[l],length=h-l,**{'last_'+k:v for k,v in z1.items()},**{'next_'+k:v for k,v in z2.items()},step=round(step,4) if step!=None else ''))
        paired=valid&(t>=start);nb=paired[1:]&paired[:-1]
        def backward(v):return (np.diff(v-ctl)*direction< -5)&nb
        new=backward(y)&~backward(x)
        gone=backward(x)&~backward(y)
        post=valid&(t>=stop+.1)
        def hit(v):return bool(len(runs(post&(abs(v-ctl-c)<=min(1.,.25*abs(amp))))))
        reports.append(dict(**q,dip=count(z),corrected=count(corrected),motion=count(d['motion'][i]>0),hit=int(hit(y)),gained=int(hit(y)and not hit(x)),back16=count(backward(x)),back17=count(backward(y)),added=count(new),gone=count(gone),on_exit=count(new&corrected[:-1]&~corrected[1:]),on_entry=count(new&~corrected[:-1]&corrected[1:]),while_active=count(new&corrected[:-1]&corrected[1:])))
    write('am-state',reports);write('am-corrections',events)
    print('am',len(reports),{k:sum(r[k] for r in reports)for k in list(reports[0])[5:]})
    print('reversals',[r for r in reports if r['added'] and r['mode']=='standard'])
    print('events',len(events),Counter(len_['length']for len_ in events))
if __name__=='__main__':
    if sys.argv[1]=='motion':motion()
    elif sys.argv[1]=='full':field()
    else:raise ValueError(sys.argv[1])
