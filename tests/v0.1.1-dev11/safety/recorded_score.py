"""Score artificial cancellations on recordings against each matching single-voice replay."""
from pathlib import Path
from statistics import median
from collections import defaultdict
import csv,sys
import numpy as np
from recorded import travel,DIP

def rows(path):
    with path.open() as f:return list(csv.DictReader(f))

def save(path,data):
    if not data:return
    with path.open('w') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)

def cents(hz,base):
    return 1200*np.log2(np.maximum(hz,1.)/base)

def evaluate(records,take):
    traces={}
    events=[]
    for i,p in enumerate(records):
        z=take['arr_'+str(i)]
        rate=float(p['rate'])
        t=(z[:,0]-int(p['pad']))/rate-.4
        y=np.where(z[:,1]==1,cents(z[:,2],float(p['nominal'])),np.nan)
        ring=np.where(z[:,4]==1,cents(z[:,5],float(p['nominal'])),np.nan)
        key=(p['id'],p['mode'])
        kind=p['path']
        weight=p['weight']
        amount=float(p['step'])
        move=travel(t,kind,amount)
        valid=np.isfinite(y)
        traces[key,kind,weight]=t,y
        td,dry=traces[key,kind,'0']
        tc,control=traces[key,'stationary',weight]
        np.testing.assert_array_equal(t,td)
        np.testing.assert_array_equal(t,tc)
        supported=valid & (float(weight)>0) & np.isfinite(dry) & (abs(y-move-float(p['drift']))<50) & (abs(dry-move-float(p['drift']))<50)
        static=kind=='stationary'
        first=kind=='stop'
        onset=DIP+dict(stop=-.155,stationary=0.,enter=-.08,leave=.08,reverse=0.,**{'continue':0.})[kind]
        end=onset+(.155 if first else .105)
        tgt=np.sign(amount)*(1 if first or kind=='continue' else -1)
        cmp=abs(y-dry)
        diff=np.diff(y)
        err_step=abs(diff-np.diff(move))
        pos=.5*(t[:-1]+t[1:])
        adj=valid[1:] & valid[:-1]
        near=adj&(abs(pos-DIP)<=.048)
        leg=(pos>=onset)&(pos<end+.120)&adj
        second=tgt*diff < -1.
        conflict=(abs(np.diff(ring))>.25)&(abs(diff)>.25)&(diff*np.diff(ring)<0)
        window=abs(t-DIP)<=.048
        tail=(t>=end+.1)&(t<end+.3)
        follow=tail&supported
        overall=(t>=.28)&(t<1.025)
        moving=(t>=onset)&(t<end+.255)
        used=valid & np.isfinite(control) & (abs(y-move-float(p['drift']))<50) & (abs(control-float(p['drift']))<50)
        progress=tgt*(y-control-(0. if first else amount))
        crossed=moving&used&(progress>=abs(amount)/2)
        trip=np.flatnonzero(crossed[:-2]&crossed[1:-1]&crossed[2:])
        hit=not static and len(trip)>0
        scores=dict(scheduled=sum(overall),missing=sum(overall&~valid),off_register=sum(overall&valid&(abs(y-move-float(p['drift']))>=50)),
                    dip_n=sum(window),dip_missing=sum(window&~valid),dip_pairs=sum(near),dip_step1=sum(near&(err_step>1)),
                    dip_step5=sum(near&(err_step>5)),dip_step50=sum(near&(err_step>50)),
                    dip_reference=sum(window&supported),dip_vs_solo5=sum(window&supported&(cmp>5)),
                    matched_tail=sum(follow),tail_loss=sum(cmp[follow]),tail_vs_solo5=sum(follow&(cmp>5)),
                    leg_pairs=sum(leg) if not static else 0,reverse1=sum(leg&second) if not static else 0,
                    reverse5=sum(leg&second&(abs(diff)>5)) if not static else 0,
                    opposing_ring=sum(leg&conflict) if not static else 0,ring_pairs=sum(leg&np.isfinite(np.diff(ring))) if not static else 0,
                    arrivals=int(hit),delay_ms=round((t[trip[0]]-onset)*1000,5) if hit else '')
        events.append(dict(p,**scores))
    return events

def summarize(data):
    groups=defaultdict(list)
    for r in data:
        arm='fixed' if r['path']=='stationary' else 'adjust'
        for split in ('all','family','path','mode','weight'):
            groups[arm,split,r.get(split,'all')].append(r)
        groups[arm,'weighted',int(float(r['weight'])>0)].append(r)
    items=[]
    for (arm,split,value),group in sorted(groups.items()):
        q=dict(arm=arm,split=split,value=value,n=len(group))
        for key in list(group[0])[list(group[0]).index('scheduled'):]:
            vals=[float(r[key]) for r in group if r[key]!='']
            q[key]=median(vals) if key=='delay_ms' and vals else '' if key=='delay_ms' else sum(vals)
        items.append(q)
    return items

def compute(raw,out,versions):
    out.mkdir(exist_ok=True,parents=True)
    plans=rows(raw/'plan.csv')
    assert len(plans)==864
    data={}
    for tag in versions:
        a=rows(raw/(tag+'.csv'))
        assert len(a)==864
        assert all(all(x[k]==y[k] for k in x) for x,y in zip(plans,a,strict=True))
        with np.load(raw/(tag+'.npz')) as cap:
            d=data[tag]=evaluate(a,cap)
        save(out/(tag+'.csv'),d)
        save(out/(tag+'-summary.csv'),summarize(d))
        print(tag,[(r['arm'],r['value'],r['n'],r['dip_step5'],r['reverse1'],r['arrivals'],r['delay_ms']) for r in summarize(d) if r['split']=='weighted'])
    pairs=[]
    for i,old in enumerate(versions):
        for new in versions[i+1:]:
            subset=list(zip(data[old],data[new],strict=True))
            for label in ('all','solo','weighted'):
                block=[(a,b) for a,b in subset if label=='all' or (label=='solo')==(float(a['weight'])==0)]
                record=dict(previous=old,current=new,panel=label,n=len(block))
                for k in ('stream','labels','rings'):
                    record[k]=sum(x[k]!=y[k] for x,y in block)
                for k in ('missing','dip_step1','dip_step5','dip_vs_solo5','reverse1','reverse5','tail_loss','matched_tail','arrivals'):
                    record[k+'_higher']=sum(x[k]<y[k] for x,y in block)
                    record[k+'_lower']=sum(x[k]>y[k] for x,y in block)
                pairs.append(record)
                if label=='all': print(old,new,len(block),'changed',record['stream'])
    save(out/'comparison.csv',pairs)
if __name__=='__main__':
    compute(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
