"""Compare three captures with each source clock and inspect the handoff after modulation stops."""
import argparse
from pathlib import Path

import numpy as np

from pair import measure
from plateau import BUILDS
from trials import PROFILES, read, save, sha

PITCH = {'dev3':4,'first':8,'dev4':12}
WINDOWS = {'swing':(-.4,0.), 'release':(0.,.125), 'handoff':(.125,.3), 'late':(.3,.6)}


def fixed(dry,signal,field):
    raw=np.where(abs(dry[field])<=50,dry[field],np.nan)
    return np.interp(signal[1],dry[1],raw,left=np.nan,right=np.nan)+signal[2]


def assess(rows,key,x,dry,r,guide,stop):
    t=x[0]-stop
    refs={}
    for v in BUILDS:
        if guide=='partial':
            refs[v]=x[3]+x[2]
        else:
            refs[v]=fixed(dry,x,4 if guide=='fixed' else PITCH[v])
    for win,(a,b) in WINDOWS.items():
        in_window=(t>=a)&(t<b)
        adj=in_window[1:]&in_window[:-1]
        row=dict(**key,guide=guide,window=win,n=int(in_window.sum()))
        shared=in_window.copy()
        for v,k in PITCH.items():
            shared&=abs(x[k]-refs[v])<=50
        row['shared']=int(shared.sum())
        for v,k in PITCH.items():
            y=x[k]
            error=y-refs[v]
            supported=(abs(error)<=50)&in_window
            both=adj&supported[:-1]&supported[1:]
            delta=abs(np.diff(y)[both])
            de=abs(np.diff(error)[both])
            q=dict(missing=int((in_window&~np.isfinite(y)).sum()),
                   unsupported=int((in_window&~np.isfinite(refs[v])).sum()),
                   off=int((in_window&np.isfinite(error)&(abs(error)>50)).sum()),
                   pairs=int(supported.sum()),abs_sum=abs(error[shared]).sum(),
                   abs_all=np.nansum(abs(error[in_window])),adjacent=int(both.sum()),
                   jumps5=int((delta>5).sum()),peak=delta.max() if len(delta) else '',
                   step5=int((de>5).sum()),peak_step=de.max() if len(de) else '')
            row.update({name+'_'+v:value for name,value in q.items()})
        rows.append(row)
    hold=dict(**key,guide=guide)
    for v,k in PITCH.items():
        # The plateau displacement always exceeds four cents.
        assert abs(float(r['exact']))>4.
        m=measure(x[0],x[k],refs[v],stop,.6,float(r['exact']))
        hold.update({name+'_'+v:value for name,value in m.items()})
    return hold


def aggregate(rows):
    result=[]
    for guide in ('fixed','own','partial'):
        for name in WINDOWS:
            group=[r for r in rows if r['guide']==guide and r['window']==name]
            total=sum(r['shared'] for r in group)
            z=dict(guide=guide,window=name,trials=len(group),n=sum(r['n'] for r in group),shared=total)
            for v in BUILDS:
                for metric in ('pairs','missing','unsupported','off','adjacent','jumps5','step5'):
                    k=metric+'_'+v
                    z[k]=sum(r[k] for r in group)
                for metric in ('peak','peak_step'):
                    k=metric+'_'+v
                    z[k]=max((r[k] for r in group if r[k]!=''),default='')
                z['mae_'+v]=sum(r['abs_sum_'+v] for r in group)/total if total else ''
            result.append(z)
    return result


def score(out):
    plan=read(out/'plan.csv')
    profiles=read(out/'builds.csv')
    assert all(p['plan']==sha((out/'plan.csv').read_bytes()) for p in profiles)
    assert [p['build'] for p in profiles]==list(BUILDS)
    assert all(p['generator']==sha(Path(__file__).with_name('plateau.py').read_bytes()) for p in profiles)
    assert len(plan)==len({r['family'] for r in plan})==8
    streams=read(out/'streams.csv')
    assert len(streams)==48
    index={(s['key'],s['mode'],s['path']):s for s in streams}
    trials,holds,updates=[],[],[]
    with np.load(out/'callbacks.npz') as traces:
        assert len(traces)==48
        for r in plan:
            stop=float(r['stop'])
            for mode in PROFILES:
                key=dict(key=r['key'],id=r['id'],family=r['family'],mode=mode)
                prefix=f"{r['key']}_{mode}_"
                x,dry=traces[prefix+'shaped'],traces[prefix+'dry']
                for ref in ('fixed','own','partial'):
                    holds.append(assess(trials,key,x,dry,r,ref,stop))
                for path,y in [('shaped',x),('dry',dry)]:
                    row=index[(r['key'],mode,path)]
                    assert y.shape==(16,int(row['frames']))
                    fixed_guide=fixed(dry,y,4)
                    spectral=y[3]+y[2]
                    for v,tag in [('dev3','from_base'),('first','from_first')]:
                        prev=PITCH[v]
                        old=y[prev:prev+4]
                        cur=y[12:]
                        diff=~((old==cur)|(np.isnan(old)&np.isnan(cur)))
                        assert int(diff[1].sum())==int(row[tag+'_target'])
                        assert int(diff[2].sum())==int(row[tag+'_clarity'])
                        assert int(diff[3].sum())==int(row[tag+'_rms'])
                        assert (int(row[tag+'_tracking'])==
                                int((np.isfinite(old[0])!=np.isfinite(cur[0])).sum()))
                        assert not diff.any() or row[v]!=row['dev4']
                    mask=(y[4]!=y[12])|(y[8]!=y[12])
                    mask&=~(np.isnan(y[4])&np.isnan(y[8])&np.isnan(y[12]))
                    for k in np.flatnonzero(mask):
                        updates.append(dict(**key,path=path,frame=k,after_ms=(y[0,k]-stop)*1000,
                           dev3=y[4,k],first=y[8,k],dev4=y[12,k],fixed=fixed_guide[k],partial=spectral[k]))
    assert len(trials)==288 and len(holds)==72
    summary=aggregate(trials)
    save(out/'windows.csv',trials)
    save(out/'summary.csv',summary)
    save(out/'holds.csv',holds)
    if updates:
        save(out/'changes.csv',updates)
    elif (out/'changes.csv').exists():
        (out/'changes.csv').unlink()
    for q in summary:
        if q['guide']=='fixed':
            print(q['window'],q['shared'],*[tuple(round(q[k+'_'+v],5) for v in BUILDS)
                for k in ('mae','jumps5','peak','step5')])
    for guide in ('fixed','own','partial'):
        group=[r for r in holds if r['guide']==guide]
        print(guide,[(m,[sum(t[m+'_'+v] for t in group) for v in BUILDS])
            for m in ('arrival','eligible','departed','hold1','hold5')])
    for v in ('first','dev3'):
        print(v,sum(s[v]!=s['dev4'] for s in streams),
              'different hashes and',sum(int(s['from_'+('base' if v=='dev3' else v)+'_pitch']) for s in streams),
              'raw pitch changes')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    score(p.parse_args().out)
