"""Hold the low-register motion under test and move its start across one hop.
Use the same gain notch for the untreated reference and transposed input.
Six additional sources cover multiple ways to excite the register.
"""
import argparse
import numpy as np
from pathlib import Path
from audit import settle as p, rate, read, write, value
def compare(args):
    sources = ['orch_contrabasssusnv_030_v3_a6e1d3','orch_contrabasssusvb_034_v3_f5fca5',
               'iowa_tuba_ff_g1','orch_harp_031_mp_f9fa1a','orch_contrabasspizz_030_v3_4bfdab',
               'kw_021_H','ext_renaissanceorgan_038_de08c86f']
    roster = {r['id']:r for r in p.sources(args.audio)}
    cat = {r['id']:r for r in read(args.audio/'catalog.csv')}
    drivers = {}
    for v in ('8','9'):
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
                    if path=='fixed':
                        refs={m:p.rec.as_cents(a,nom) for m,_,_,a in p.c.traces(drivers['8'],pcm,r['rate'],r['ref'])}
                        continue
                    if path!='through':continue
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
                        row=dict(**labels,pcm=h,dev8=old,dev9=right[2])
                        for v,z in [('dev8',a),('dev9',b)]:
                            q,start,_=rate(ts,stop,movement,z,guide,r['drift'],r['amount'])
                            if v=='dev8':
                                after=(np.arange(len(ts))>start)&(ts>=stop+.1)&(ts<=stop+.6)&(abs(guide-r['drift'])<=50)
                                baseline=q['eligible_after']
                            miss=after&(abs(z-movement-r['drift'])<=50)&(abs(z-movement-guide)>min(1,abs(r['amount'])*.25))
                            row[v+'_clock']=int(np.any(miss[:-2]&miss[1:-1]&miss[2:])) if baseline else ''
                            for k in ('arrived','arrival_ms','eligible_after','departed','over1_run','over5_run','hold','terminal3','valid','absolute_c'):
                                row[v+'_'+k]=q[k]
                        records.append(row)
                        for j in np.flatnonzero(x[:,2]!=y[:,2]):
                            changed.append(dict(**labels,ms=value(1000*(ts[j]-stop)),
                                           dev8=value(a[j]),dev9=value(b[j]),control=value(movement[j]+guide[j]),
                                           spectral=value(movement[j]+src[j])))
                print(name,sign,pad,len(records),flush=True)
    assert len(records)==378 and changed
    write(args.out,'alignment.csv',records)
    write(args.out,'alignment-frames.csv',changed)
    report=[]
    for name in sources:
        for direction in ('original','mirror'):
            batch=[r for r in records if r['id']==name and r['polarity']==direction]
            row=dict(id=name,polarity=direction,n=len(batch),changed=sum(r['dev8']!=r['dev9']for r in batch))
            for metric in ('arrived','eligible_after','departed','clock','over1_run','over5_run','hold','terminal3','valid','absolute_c'):
                pairs=[(r['dev8_'+metric],r['dev9_'+metric]) for r in batch if r['dev8_'+metric]!='']
                row.update({v+'_'+metric:round(sum(p[i] for p in pairs),5) for i,v in enumerate(('dev8','dev9'))})
                row['increased_'+metric]=sum(b>a for a,b in pairs)
                row['decreased_'+metric]=sum(b<a for a,b in pairs)
            report.append(row)
    write(args.out,'alignment-summary.csv',report)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for k in ('app8','app9','core8','core9','work','audio','out'):
        parser.add_argument('--'+k,type=Path,required=True)
    compare(parser.parse_args())
