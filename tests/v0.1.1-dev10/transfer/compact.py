"""Check old coordinates, map legacy labels, and consolidate paired results with fixed baselines."""
import csv
import gzip
import io
from pathlib import Path
import re
import sys
from hashlib import sha256

here = Path(__file__).resolve().parent
root = here.parents[2]
baseline = root/'validation/v0.1.1-dev9/transfer'
sys.path.insert(0,str(root/'tests/v0.1.1-dev6/safety'))
from statistics_real import pairing
from panels import LABELS


def data(path):
    with (gzip.open if path.suffix == '.gz' else open)(path,'rt') as handle:
        return list(csv.DictReader(handle))


def save(path,rows):
    if not rows:
        path.unlink(missing_ok=True)
        return
    with io.StringIO() as buf:
        writer=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        raw=buf.getvalue().encode()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(raw,mtime=0) if path.suffix=='.gz' else raw)


def versions(rows, fn):
    if not rows:
        return []
    names = [fn(k) for k in rows[0]]
    assert len(set(names)) == len(names)
    return [dict(zip(names,r.values(),strict=True)) for r in rows]


def reslot(k):
    if k in ['final3','final_3','over3','under3']:
        return k
    return re.sub(r'[34]$',lambda m:str(int(m.group())+6),k)


def check_against(left,right,keys):
    assert len(left) == len(right)
    for x,y in zip(left,right,strict=True):
        assert all(x[k]==y[k] for k in keys), (x,y)


def mirrored(work,out):
    folder=work/'mirrored'
    pairing(folder)
    for src in sorted(folder.glob('reflection*.csv')):
        rows=versions(data(src),lambda k:k.replace('dev6','dev10').replace('dev5','dev9'))
        if src.name=='reflection.csv':
            old=data(baseline/'mirrored.csv.gz')
            fields=[k for k in old[0] if k.startswith('dev9') and 'changed' not in k]
            check_against(old,rows,['id','mode','path','amount','pcm',*fields])
            assert len(rows)==2016
            save(out/'mirrored.csv.gz',rows)
        else:
            name=src.name.replace('reflection','mirrored')
            save(out/name,rows)
            if src.name=='reflection-summary.csv':
                v=rows[0]
                assert (v['group'],float(v['dev9_fixed_departed']),float(v['dev9_fixed_eligible_after']))==('All',178.,818.)
                print('Mirror',*(v[k] for k in ['changed','frames','dev10_fixed_departed','dev10_fixed_eligible_after','up_fixed_departed','down_fixed_departed','fixed_arrival_ms_earlier','fixed_arrival_ms_later']))


def flatten(work,out):
    inventory,plans,streams,measurements,early,changes,builds=[],[],[],[],[],[],[]
    extra=['5da888a0c59ab36a1a3aff6ee918bb3e9482991ff03396482266e61d3c1f70d0',
           '8b4156c09c6dc83065da01ddf4ebf831f5462c53657155ebde6e0d87d4b0151d']
    for name in LABELS:
        src=work/name/'paired'
        def load(file,mapper=reslot):
            return [dict(schedule=name,**r) for r in versions(data(src/file),mapper)]
        panel=load('plan.csv',lambda x:x)
        plans.extend(panel)
        batch=load('streams.csv')
        previous=[r for r in data(baseline/'streams.csv.gz') if r['schedule']==name]
        manifest=[r for r in data(baseline/'plans.csv') if r['schedule']==name]
        check_against(manifest,panel,list(panel[0]))
        check_against(previous,batch,['key','mode','path','frames','pcm','raw9'])
        if name.startswith('extra'):
            assert sha256((src/'plan.csv').read_bytes()).hexdigest()==extra[int(name.endswith('confirm'))]
        streams.extend(batch)
        measurements.extend(load('paired.csv.gz'))
        early.extend(load('release.csv.gz'))
        if (src/'changes.csv').exists():
            changes.extend(load('changes.csv',lambda k: {'old':'dev9','new':'dev10'}.get(k,k)))
        for r in load('builds.csv'):
            r['version']=reslot(r['version'])
            builds.append(r)
        inventory.append(dict(schedule=name,streams=len(batch),sources=len(panel),
                    families=len({r['family'] for r in panel}),prior=total(panel,'prior'),
                    changed=sum(r['raw9']!=r['raw10'] for r in batch),
                    **{k:total(batch,k) for k in ['frames','tracked_changed','pitch','target','clarity','rms']}))
    assert len({r['original'] for r in plans})==252
    assert sum(r['frames'] for r in inventory[:6])==211572
    assert len(streams)==3072 and len(early)==3072
    save(out/'plans.csv',plans)
    save(out/'streams.csv.gz',streams)
    save(out/'changes.csv',changes)
    save(out/'builds.csv',builds)
    save(out/'groups.csv',inventory)
    save(out/'paired.csv.gz',measurements)
    save(out/'response.csv.gz',early)
    summary=[]
    timings=[]
    for cohort,want in [('existing',False),('extra',True)]:
        include=lambda r: r['schedule'].startswith('extra')==want
        combined=[r for r in measurements if include(r)]
        for path in ['turn','cycle','dip']:
            for guide in ['fixed','own','partial']:
                for length in ['0.5','1.0','2.0']:
                    frame=[r for r in combined if r['path']==path and r['guide']==guide and r['follow']==length]
                    if not frame:continue
                    for f in ['All', *sorted({r['family'] for r in frame})]:
                        group=[r for r in frame if f=='All' or r['family']==f]
                        row=dict(cohort=cohort,path=path,guide=guide,follow=length,family=f,trials=len(group))
                        for metric in ['n','missing','unsupported','off','paired','arrival','eligible','departed','departure1','departure5','strict','hold1','hold5','final3']:
                            a,b=[metric+'_dev'+v for v in ('9','10')]
                            row[a]=total(group,a)
                            row[b]=total(group,b)
                            row[metric+'_up']=sum(int(r[b])>int(r[a]) for r in group)
                            row[metric+'_down']=sum(int(r[b])<int(r[a]) for r in group)
                        both=[float(r['arrival_ms_dev10'])-float(r['arrival_ms_dev9']) for r in group
                              if r['arrival_ms_dev10'] and r['arrival_ms_dev9']]
                        row['earlier']=sum(x<0 for x in both)
                        row['later']=sum(x>0 for x in both)
                        for v in ('9','10'):
                            n=row['paired_dev'+v]
                            row['mae_dev'+v]=sum(float(r['abs_sum_dev'+v]) for r in group)/n if n else ''
                        summary.append(row)
                        if f=='All' and guide=='fixed' and length=='0.5':
                            if path=='turn' and cohort=='existing':
                                assert (row['trials'],row['departed_dev9'],row['eligible_dev9'])==(576,44,277)
                            print(cohort,path,*(row[k] for k in ['trials','eligible_dev9','eligible_dev10','departed_dev9','departed_dev10','departed_up','departed_down','strict_dev9','strict_dev10','earlier','later']))
                if guide=='partial':continue
                group=[r for r in early if include(r) and r['path']==path and r['guide']==guide]
                q=dict(cohort=cohort,path=path,guide=guide,trials=len(group))
                for k in ['gain_half','lose_half','earlier','later','shared']:
                    q[k]=total(group,k)
                for v in ('9','10'):
                    for k in ['pairs','early','half','opposing5','step5']:
                        q[k+'_dev'+v]=total(group,k+'_dev'+v)
                    q['mae_dev'+v]=sum(float(r['mae_sum_dev'+v]) for r in group)/q['shared'] if q['shared'] else ''
                timings.append(q)
    save(out/'schedules.csv',summary)
    save(out/'response-summary.csv',timings)


def total(rows,k):
    return sum(int(r[k]) for r in rows)


def history(work,out):
    src=work/'history/paired'
    dst=out/'historical'
    for file in src.iterdir():
        if not (file.name.endswith('.csv') or file.name.endswith('.gz')):continue
        rows=data(file)
        if not file.name.startswith('dev'):
            rows=versions(rows,reslot)
        if file.name=='builds.csv':
            for r in rows:r['version']=reslot(r['version'])
        name=file.name.replace('dev3','dev9').replace('dev4','dev10')
        if name=='streams.csv.gz':
            check_against(data(baseline/'historical/streams.csv.gz'),rows,['key','mode','path','pad','pcm_sha','frames','dev9'])
            assert len(rows)==2646
        save(dst/name,rows)
    items=[r for r in data(dst/'comparison.csv') if r['family']=='ALL']
    print('History', {k:total(items,k) for k in ['trials','streams_changed','frames','changed','target','power','gained','lost','new_coarse','old_coarse','earlier','later','gain_strict','loss_strict','gain_departed','loss_departed']})


def plateau(work,out):
    fn=lambda k:k.replace('dev4','dev10').replace('dev3','dev9').replace('first','repeat')
    for src in sorted((work/'plateau').glob('*.csv')):
        rows=versions(data(src),fn)
        if src.name=='builds.csv':
            for r in rows:r['build']=fn(r['build'])
        if src.name=='streams.csv':
            check_against(data(baseline/'plateau/streams.csv'),rows,['key','mode','path','frames','pcm','dev9'])
            assert len(rows)==48 and all(r['dev9']==r['repeat'] for r in rows)
            print('Plateau',sum(r['dev9']!=r['dev10'] for r in rows),'changed')
        save(out/'plateau'/src.name,rows)


if __name__=='__main__':
    work,out=map(Path,sys.argv[1:])
    mirrored(work,out)
    flatten(work,out)
    history(work,out)
    plateau(work,out)
