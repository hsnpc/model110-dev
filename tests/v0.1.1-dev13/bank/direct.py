"""Direct dev12 to dev13 paired measurement on the recorded bank."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median
import csv
import sys

ARCHIVE = Path(__file__).resolve().parents[3]/'validation'
OLD = ARCHIVE/'v0.1.1-dev12/bank'
KEY = ('panel','id','rate','route','mode','pad','sample')


def read(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def materialize(path, rows, audit):
    if audit:
        assert read(path)==[{k:str(v) for k,v in r.items()} for r in rows],path.name
        return
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def key(r,extra=()):
    return tuple(r[k] for k in KEY + extra)


def pairs(folder,table,extra=()):
    old={key(r,extra):r for r in read(OLD/table)}
    new={key(r,extra):r for r in read(folder/table)}
    for k in sorted(old.keys()|new.keys()):
        yield old.get(k),new.get(k)


def scores(folder,audit):
    data=[]
    for a,b in pairs(folder,'all-starts-changes.csv',('tick',)):
        r=a or b
        assert not (a and b) or a['dev9_c']==b['dev9_c']
        x=float(r['dev9_c'])
        y=float(a['dev12_c']) if a else x
        z=float(b['dev13_c']) if b else x
        if y!=z:
            data.append({k:r[k]for k in (*KEY,'tick','family','instrument','note')}|
                        dict(dev11_c=x,dev12_c=y,dev13_c=z))
    materialize(folder/'since-dev12-ticks.csv',data,audit)
    a,b=[next(z for z in read(f/'all-starts.csv')if z['axis']=='total') for f in (OLD,folder)]
    for q in ('starts','ticks','missing','dev9_within_1','dev9_within_5'):
        assert a[q]==b[q]
    stats=[]
    for tol in (1,5):
        row=dict(tolerance=tol,ticks=a['ticks'],missing=a['missing'],changed=len(data))
        for tag,f in [('dev11',a),('dev12',a),('dev13',b)]:
            row[tag+'_within']=int(f[('dev9' if tag=='dev11' else tag)+'_within_'+str(tol)])
        errors=[(abs(r['dev12_c']),abs(r['dev13_c'])) for r in data]
        row.update(closer=sum(x>y for x,y in errors),farther=sum(x<y for x,y in errors),
                   gained=sum(x>tol>=y for x,y in errors),lost=sum(y>tol>=x for x,y in errors))
        assert row['dev13_within']-row['dev12_within']==row['gained']-row['lost']
        for tag,source in [('dev12',OLD),('dev13',folder)]:
            entry=next(z for z in read(source/'all-starts-timing.csv')
                       if z['axis']=='total' and int(z['tolerance'])==tol)
            row['segments']=entry['segments']
            for metric in ['arrived','departure','continuous']:
                for src,dst in [('dev9','dev11'),(tag,tag)]:
                    col=dst+'_'+metric
                    assert row.setdefault(col,entry[src+'_'+metric])==entry[src+'_'+metric]
        stats.append(row)
    materialize(folder/'since-dev12-tick-summary.csv',stats,audit)


def steps(folder,audit):
    totals=defaultdict(Counter)
    cases=[]
    for a,b in pairs(folder,'neighbors.csv'):
        r=a or b
        for kind in ('step','excursion'):
            col=kind+'_c'
            valid=any(m and m['dev9_'+col] for m in (a,b))
            if not valid:
                continue
            levels={float(m['dev9_'+col]) for m in (a,b) if m and m['dev9_'+col]}
            assert len(levels)==1
            base=levels.pop()
            x=float(a['dev12_'+col]) if a and a['dev12_'+col] else base
            y=float(b['dev13_'+col]) if b and b['dev13_'+col] else base
            if x==y:
                continue
            for limit in (.05,.1,.25,1,3,5):
                if (x>limit)==(y>limit):
                    continue
                direction='added' if y>x else 'removed'
                for axis,value in [('total','all'),('family',r['family']),('instrument',r['instrument'])]:
                    totals[axis,value,kind,limit][direction]+=1
                cases.append({k:r[k] for k in (*KEY,'family','instrument','note','ms')}|
                    dict(kind=kind,limit=limit,direction=direction,dev11_c=base,dev12_c=x,dev13_c=y))
    materialize(folder/'since-dev12-crossings.csv',cases,audit)
    stats=[]
    groups=read(folder/'three-versions.csv')
    micro=read(folder/'microsteps.csv')
    for a,b in zip(groups,micro,strict=True):
        axis,value=a['axis'],a['value']
        assert axis==b['axis'] and value==b['value']
        for kind in ('step','excursion'):
            for limit,suffix in [(.05,'005'),(.1,'01'),(.25,'025'),(1,'1'),(3,'3'),(5,'5')]:
                c=totals.pop((axis,value,kind,limit),Counter())
                src=b if limit<1 else a
                item=dict(axis=axis,value=value,kind=kind,limit=limit)
                for tag in ('dev11','dev12','dev13'):
                    item[tag]=int(src['_'.join([tag,kind,suffix])])
                item.update(added=c['added'],removed=c['removed'],net=c['added']-c['removed'])
                assert item['dev13']-item['dev12']==item['net'],item
                stats.append(item)
    assert not totals
    materialize(folder/'since-dev12-crossing-summary.csv',stats,audit)


def guides(folder,audit):
    entries=read(folder/'since-dev12.csv')
    source={r['id']:r['instrument'] for r in read(folder/'three-edits.csv')}
    paths={key(r):r['branch'] for r in read(folder/'limits-frames.csv')}
    groups=defaultdict(list)
    for r in entries:
        for field,tag in [('total','all'),('family',r['family']),('instrument',source[r['id']]),
                          ('branch',paths.get(key(r),'baseline'))]:
            groups[field,tag].append(r)
    output=[]
    for (field,value),rows in sorted(groups.items()):
        for method in ['long','center_long','short','center_short']:
            clips=defaultdict(list)
            for r in rows:
                if not r[method+'_hz']:continue
                clips[r['id']].append(tuple(abs(float(r[method+'_'+v])) for v in ('dev11','dev12','dev13')))
            if not clips:continue
            cases=[tuple(mean(values) for values in zip(*all_samples)) for all_samples in clips.values()]
            changes=[z-y for x,y,z in cases]
            entry=dict(axis=field,value=value,method=method,total_clips=len({r['id'] for r in rows}),
                       supported_clips=len(clips),supported_frames=sum(map(len,clips.values())),
                       closer=sum(c<0 for c in changes),farther=sum(c>0 for c in changes))
            for tag,values in zip(('dev11','dev12','dev13'),zip(*cases)):
                entry[tag+'_mae']=round(mean(values),8)
                entry[tag+'_median']=round(median(values),8)
            entry['median_change']=round(median(changes),8)
            entry['mean_change']=round(mean(changes),8)
            output.append(entry)
    materialize(folder/'since-dev12-clips.csv',output,audit)


def run(folder,audit=False):
    scores(folder,audit)
    steps(folder,audit)
    guides(folder,audit)
    print('Paired natural pitch scores, per-clip source errors and fine steps checked against dev12.')


if __name__=='__main__':
    run(Path(sys.argv[1]))
