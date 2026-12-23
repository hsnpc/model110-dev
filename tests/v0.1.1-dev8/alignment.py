"""Move the callback boundaries for the two recordings improved in dev7 and both polarities.

Each matched guide uses a fresh untreated dev7 replay at the same padding.
The source and movement were selected after dev7 development. These are sensitivity
measurements on two recordings, separate from the original fixed panel.
"""
import argparse
import numpy as np
from pathlib import Path
from audit import settle as p, rate, read, write, value
def compare(args):
    sources = ['orch_fhornmute_053_v1_29d442','ext_bassrecorder_067_9c3d321e']
    roster = {r['id']:r for r in p.sources(args.audio)}
    cat = {r['id']:r for r in read(args.audio/'catalog.csv')}
    drivers = {}
    for v in ('7','8'):
        target = args.work/v
        target.mkdir(exist_ok=True,parents=True)
        drivers[v]=p.c.driver(getattr(args,'app'+v),getattr(args,'core'+v),target)
    records,changed = [],[]
    args.out.mkdir(exist_ok=True,parents=True)
    p.c.END=p.END
    for name in sources:
        for sign in (1,-1):
            for pad in range(9):
                r = dict(roster[name],pad_index=pad,amount=sign*roster[name]['amount'])
                for path,pcm,nom,t,warp,target,gain,lead,rt,rc in p.prepare(args.audio,cat[name],r):
                    if path=='dry':
                        refs={m:p.rec.as_cents(a,nom) for m,_,_,a in p.c.traces(drivers['7'],pcm,r['rate'],r['ref'])}
                        continue
                    if path not in (['reverse'] if name==sources[0] else ['quick','reverse','slow','pause']):continue
                    stop = p.CURVES[path][0][-1]
                    for left,right in zip(*(p.c.traces(v,pcm,r['rate'],r['ref']) for v in drivers.values()),strict=True):
                        m,h,old,x = left
                        assert right[:2]==left[:2]
                        y=right[3]
                        np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                        ts=x[:,0]/r['rate']-lead
                        tm=np.interp(ts,t,warp)
                        guide=p.c.near_at(ts,refs[m],tm)
                        movement=np.interp(ts,t,target)
                        src=p.rec.interpolate(rt,rc,tm)
                        a,b=(p.rec.as_cents(data,nom) for data in [x,y])
                        labels=dict(id=name,path=path,mode=m,pad=pad,amount=r['amount'],polarity='original' if sign==1 else 'mirror')
                        row=dict(**labels,pcm=h,dev7=old,dev8=right[2])
                        for v,z in [('dev7',a),('dev8',b)]:
                            q,start,_=rate(ts,stop,movement,z,guide,r['drift'],r['amount'])
                            if v=='dev7':
                                after=(np.arange(len(ts))>start)&(ts>=stop+.1)&(ts<=stop+.6)&(abs(guide-r['drift'])<=50)
                                baseline=q['eligible_after']
                            miss=after&(abs(z-movement-r['drift'])<=50)&(abs(z-movement-guide)>min(1,abs(r['amount'])*.25))
                            row[v+'_clock']=int(np.any(miss[:-2]&miss[1:-1]&miss[2:])) if baseline else ''
                            for k in ('arrived','arrival_ms','eligible_after','departed','over1_run','over5_run','hold','terminal3','valid','absolute_c'):
                                row[v+'_'+k]=q[k]
                        records.append(row)
                        for j in np.flatnonzero(x[:,2]!=y[:,2]):
                            changed.append(dict(**labels,ms=value(1000*(ts[j]-stop)),
                                           dev7=value(a[j]),dev8=value(b[j]),control=value(movement[j]+guide[j]),
                                           spectral=value(movement[j]+src[j])))
                print(name,sign,pad,len(records),flush=True)
    assert len(records)==270
    write(args.out,'alignment.csv',records)
    write(args.out,'alignment-frames.csv',changed)
    report=[]
    for name in sources:
        for direction in ('original','mirror'):
            batch=[r for r in records if r['id']==name and r['polarity']==direction]
            row=dict(id=name,polarity=direction,n=len(batch),changed=sum(r['dev7']!=r['dev8']for r in batch))
            for metric in ('arrived','eligible_after','departed','clock','over5_run','hold','terminal3','valid','absolute_c'):
                pairs=[(r['dev7_'+metric],r['dev8_'+metric]) for r in batch if r['dev7_'+metric]!='']
                row.update({v+'_'+metric:round(sum(p[i] for p in pairs),5) for i,v in enumerate(('dev7','dev8'))})
                row['increased_'+metric]=sum(b>a for a,b in pairs)
                row['decreased_'+metric]=sum(b<a for a,b in pairs)
            report.append(row)
    write(args.out,'alignment-summary.csv',report)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for k in ('app7','app8','core7','core8','work','audio','out'):
        parser.add_argument('--'+k,type=Path,required=True)
    compare(parser.parse_args())
