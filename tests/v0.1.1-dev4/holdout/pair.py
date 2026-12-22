"""Measure departures from the imposed endpoint and changes at matched callback positions."""
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import gzip
import io
import shutil

import release

import numpy as np

from trials import PROFILES, PATHS, read, save


def triplet(x):
    return np.flatnonzero(x[2:] & x[1:-1] & x[:-2]) + 2


def measure(t,y,ref,stop,length,amp):
    # All scheduled callbacks remain in the hold denominator, including silence.
    post = (t >= stop+.1) & (t <= stop+length)
    n = int(post.sum())
    assert n >= 16
    valid = post & np.isfinite(y) & np.isfinite(ref)
    e = y-ref
    outside = valid & (abs(e)>50)
    paired = valid & ~outside
    tol = min(1,abs(amp)*.25)
    inside = paired & (abs(e)<=tol)
    hit = triplet(inside)
    after = post & (np.arange(len(t)) > (hit[0] if len(hit) else len(t)))
    three = lambda mask: int(bool(len(triplet(mask))))
    def hold(mask):
        hits = mask[post]
        return int(10*hits.sum()>=9*n and hits[-3:].all())
    return dict(n=n, missing=int((post & ~np.isfinite(y)).sum()),
                unsupported=int((post & ~np.isfinite(ref)).sum()), off=int(outside.sum()),
                paired=int(paired.sum()), abs_sum=abs(e[paired]).sum(),
                absolute_all=abs(e[valid]).sum(), arrival=int(len(hit)>0),
                arrival_ms=(t[hit[0]]-stop)*1000 if len(hit) else '',
                eligible=three(after & paired), departed=three(after & paired & ~inside),
                departure1=three(after & paired & (abs(e)>1)),
                departure5=three(after & paired & (abs(e)>5)),
                strict=hold(inside), hold1=hold(paired & (abs(e)<=1)),
                hold5=hold(paired & (abs(e)<=5)), final3=int(inside[post][-3:].all()))


def savegz(file,rows):
    buf=io.StringIO()
    writer=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    file.write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))


def guide(control, clock):
    return np.interp(clock,control[3],np.where(abs(control[1]-control[6])<=50,control[1],np.nan),
                     left=np.nan,right=np.nan)


def aggregate(items):
    rows=[]
    groups=defaultdict(list)
    for r in items:
        for axis in ['all','family','mode','amp','prior']:
            tag = 'all' if axis=='all' else str(r[axis])
            groups[(axis,tag,r['path'],r['guide'],r['follow'])].append(r)
    compare=['arrival','eligible','departed','departure1','departure5','strict','hold1','hold5','final3']
    for (axis,tag,path,ref,length),group in groups.items():
        z=dict(axis=axis,band=tag,path=path,guide=ref,follow=length,trials=len(group),
               sources=len({r['id'] for r in group}))
        for metric in ['n','missing','unsupported','off','paired',*compare]:
            for v in (3,4):
                z[metric+str(v)] = sum(r[metric+str(v)] for r in group)
            if metric in compare:
                z[metric+'_gained']=sum(r[metric+'4']>r[metric+'3'] for r in group)
                z[metric+'_lost']=sum(r[metric+'4']<r[metric+'3'] for r in group)
        for v in (3,4):
            n=z['paired'+str(v)]
            z['mae'+str(v)]=sum(r['abs_sum'+str(v)] for r in group)/n if n else ''
        delta = [r['arrival_ms4']-r['arrival_ms3'] for r in group if r['arrival4'] and r['arrival3']]
        z.update(earlier=sum(t<0 for t in delta),later=sum(t>0 for t in delta))
        rows.append(z)
    return rows


def compare(base,new,out):
    out.mkdir(parents=True,exist_ok=True)
    assert (base/'plan.csv').read_bytes()==(new/'plan.csv').read_bytes()
    shutil.copyfile(base/'plan.csv',out/'plan.csv')
    plans=read(base/'plan.csv')
    with np.load(base/'traces.npz') as a,np.load(new/'traces.npz') as b:
        old,cur=dict(a),dict(b)
    assert old.keys()==cur.keys() and len(cur)==384
    streams=[]
    for row,other in zip(read(base/'streams.csv'),read(new/'streams.csv'),strict=True):
        d3,d4=row.pop('raw'),other.pop('raw')
        assert row==other
        key='_'.join(row[k] for k in ['key','mode','path'])
        x,y=old[key],cur[key]
        np.testing.assert_array_equal(x[[0,3,4,5,6,7]],y[[0,3,4,5,6,7]])
        diff=~((x==y)|(np.isnan(x)&np.isnan(y)))
        assert not diff.any() or d3!=d4
        streams.append(dict(**row,raw3=d3,raw4=d4,tracked_changed=sum(np.isfinite(x[1])!=np.isfinite(y[1])),
                           pitch=diff[1].sum(),target=diff[2].sum(),clarity=diff[8].sum(),rms=diff[9].sum()))
    assert len(streams)==384
    save(out/'streams.csv',streams)
    save(out/'builds.csv',[dict(version=v,**read(p/'build.csv')[0]) for v,p in [('dev3',base),('dev4',new)]])
    rows=[]
    changes=[]
    early=[]
    for r in plans:
        stop,amp=float(r['stop']),float(r['amp'])
        for mode in PROFILES:
            prefix=r['key']+'_'+mode+'_'
            for path in PATHS:
                x,y=old[prefix+path],cur[prefix+path]
                t=x[0]
                control=prefix+('shaped' if path.startswith('shaped') else 'dry')
                fixed=guide(old[control],x[3])+x[5]
                own=guide(cur[control],x[3])+x[5]
                src=x[4]+x[5]+x[6]
                tag=dict(key=r['key'],id=r['id'],family=r['family'],mode=mode,prior=int(r['prior']),
                         path=r['shape'] if path=='shapedturn' else path,amp=amp)
                for i in np.flatnonzero(~((x[1]==y[1])|(np.isnan(x[1])&np.isnan(y[1])))):
                    changes.append(dict(**tag,frame=i,ms=(t[i]-stop)*1000,hz0=r['hz'],
                                        old=x[1,i],new=y[1,i],fixed=fixed[i],own=own[i],partial=src[i]))
                if not path.endswith('turn'):
                    continue
                early.extend(release.compare(tag,x,y,fixed-x[5],own-x[5],float(r['start']),stop,amp))
                for name,g3,g4 in [('fixed',fixed,fixed),('own',fixed,own),('partial',src,src)]:
                    for length in (.5,1.,2.):
                        if length>float(r['follow']):
                            continue
                        q = dict(**tag,guide=name,follow=length)
                        for version,trace,guide_y in [('3',x,g3),('4',y,g4)]:
                            result=measure(t,trace[1],guide_y,stop,length,amp)
                            q.update({k+version:v for k,v in result.items()})
                        rows.append(q)
    assert len(early) == 384
    savegz(out/'release.csv.gz',early)
    save(out/'release-summary.csv',release.aggregate(early))
    def labels(row):
        # Separate tolerance and version in headers such as hold1_dev3.
        return {(k[:-1]+'_dev'+k[-1] if k.endswith(('3','4')) else k):v for k,v in row.items()}
    savegz(out/'paired.csv.gz',[labels(q) for q in rows])
    if changes:
        save(out/'changes.csv',changes)
    elif (out/'changes.csv').exists():
        (out/'changes.csv').unlink()
    table=aggregate(rows)
    save(out/'summary.csv',[labels(q) for q in table])
    print(plans[0]['panel'],sum(int(r['frames']) for r in streams),'frames',len(changes),'changes',
          sum(r['raw3']!=r['raw4'] for r in streams),'changed streams')
    for r in table:
        if r['axis']=='all' and r['guide']=='fixed':
            print(*(r[k] for k in ['path','follow','trials','arrival3','arrival4','eligible3','eligible4',
                                    'departed3','departed4','strict3','strict4','hold13','hold14','hold53','hold54']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('base','new','out'):
        p.add_argument('--'+arg,type=Path,required=True)
    args=p.parse_args()
    compare(args.base,args.new,args.out)
