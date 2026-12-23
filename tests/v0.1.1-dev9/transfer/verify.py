"""Verify dev9 transfer cohort identities and reproduce the key changes from paired records."""
from pathlib import Path
import sys

from compact import data, save
from hashlib import sha256

out=Path(sys.argv[1])
cores={tag:sha256(Path(p).read_bytes()).hexdigest() for tag,p in zip(['dev6','dev8','dev9'],sys.argv[2:],strict=True)}
for folder in ('','.','sources','recorders','historical','plateau'):
    path=out/('crest-builds.csv' if folder=='' else folder+'/builds.csv')
    builds=data(path)
    for b in builds:
        name=b.get('build',b.get('tag',b.get('version')))
        if name=='repeat':name='dev8'
        assert b['core']==cores[name],(folder,b)
    assert {cores['dev8'],cores['dev9']}<={q['core'] for q in builds}

def section(label,rows,count,left='dev8',right='dev9'):
    assert len(rows)==count,(label,len(rows))
    a=sum(x[left]!=x[right] for x in rows)
    d=dict(panel=label,streams=len(rows),matched=len(rows)-a,changed=a)
    print(d)
    return d

measures=[]
measures.append(section('mirror',data(out/'mirrored.csv.gz'),2016))
measures.append(section('schedules',data(out/'streams.csv.gz'),3072,'raw8','raw9'))
measures.append(section('historical',data(out/'historical/streams.csv.gz'),2646))
measures.append(section('plateau',data(out/'plateau/streams.csv'),48))
measures.append(section('recorder sources',data(out/'recorders/streams.csv.gz'),714))
src=data(out/'sources/observations.csv.gz')
X,Y=[[r for r in src if r['guide']=='fixed' and r['build']==v] for v in ('dev8','dev9')]
assert len(X)==len(Y)==792
for a,b in zip(X,Y,strict=True):
    assert all(a[k]==b[k] for k in ('id','key','mode','path','pcm'))
measures.append(section('harp and ocarina sources',[dict(dev8=a['stream'],dev9=b['stream']) for a,b in zip(X,Y)],792))
turn=data(out/'sources/turn-coverage.csv')
assert len(turn)==264
for row in data(out/'sources/summary.csv'):
    if row['guide']!='fixed' or row['path']!='turn':continue
    details=[r for r in turn if all(r[k]==row[k] for k in ('build','instrument'))]
    assert len(details)==int(row['trials'])
    for stat,k in [('n','scheduled'),('absent','missing'),('coarse','coarse')]:
        assert int(row[stat])==sum(int(r[k]) for r in details)
for a,b in zip(turn[:132],turn[132:],strict=True):
    assert all(a[k]==b[k] for k in ('id','key','mode','rate','scheduled','supported','imposed_c','partial_c'))
c=data(out/'crest-hashes.csv.gz')
for group,n in [('original',432),('extra',864)]:
    measures.append(section('alignment '+group,[r for r in c if r['group']==group],n))
save(out/'coverage.csv',measures)
events=data(out/'crest-changes.csv')
for entry in data(out/'crest-summary.csv'):
    rows=[r for r in events if all(entry[k]==r[k] for k in ('id','group','path'))]
    for v in ('dev8','dev9'):
        assert int(entry[v+'_changed'])==sum(r[v]!=r['dev6'] for r in rows)
        err=lambda r,k:abs(float(r[k])-float(r['ref']))>5
        step=sum(int(err(r,v))-int(err(r,'dev6')) for r in rows if r['supported']=='1')
        assert step==int(entry[v+'_over5'])-int(entry['dev6_over5'])
    if entry['path']=='vib':
        print(entry['id'],entry['group'],'vibrato endpoint >5c',*[entry[v+'_over5'] for v in cores])
R=data(out/'recorders/summary.csv')
for label in cores:
    if label=='dev6':continue
    for g in ('fixed','partial'):
        q=next(i for i in R if i['instrument']=='All' and i['guide']==g and i['version']==label)
        cases=[r for r in data(out/'recorders/trials.csv.gz') if r['version']==label and r['guide']==g]
        assert len(cases)==510
        for k in ('eligible_after','departed','over1_run','over5_run','terminal3','hold'):
            assert int(q[k])==sum(int(z[k])for z in cases)
print('Transfer stream pair and fixed aggregate checks passed.')

def compare_hashes(file,keys,digest='dev8'):
    baseline=Path(__file__).resolve().parents[3]/'validation/v0.1.1-dev8/transfer'
    def index(home):
        rows=data(home/file)
        if file.startswith('sources/'):
            rows=[r for r in rows if r['guide']=='fixed' and r['build']=='dev8']
        result={tuple(r[k]for k in keys):r[digest] for r in rows}
        assert len(result)==len(rows)
        return result
    assert index(out)==index(baseline),file

compare_hashes('recorders/streams.csv.gz',['id','mode','path','pcm','frames'])
compare_hashes('sources/observations.csv.gz',['key','mode','path','pcm'],'stream')
compare_hashes('crest-hashes.csv.gz',['id','rate','align27','mode','path','pcm','frames'])
for name,n in [('directions',864),('long-pause',576)]:
    folder=out/name
    for row in data(folder/'builds.csv'):
        assert row['core']==cores[row['build']]
    grouped=data(folder/'summary.csv')
    raw=data(folder/'trials.csv.gz')
    assert len(raw)==4*n
    for guide in ('dry','partial'):
        for v in ('dev8','dev9'):
            sub=[z for z in raw if z['build']==v and z['guide']==guide]
            assert len(sub)==n
            base=next(z for z in grouped if z['build']==v and z['guide']==guide and z['group']=='all')
            for field in ('valid','above5','first','late_first','return_seen','arrival','eligible','departed','terminal'):
                assert sum(int(z[field]) for z in sub)==int(base[field])
            assert all(int(z['first'])-int(z['late_first'])+int(z['end_first_leg_missed'])==1
                       and int(z['return_seen'])<=int(z['first']) for z in sub)
    equal=data(folder/'equal-time.csv')
    details=data(folder/'equal-time-trials.csv.gz')
    assert len(details)==n and len(equal)==n//288
    thresholds=data(folder/'thresholds.csv')
    assert len(thresholds)==6*(1+len(equal))
    for r in equal:
        trials=[z for z in details if z['gap']==r['gap']]
        assert len(trials)==int(r['n'])==288
        full=next(z for z in thresholds if z['gap']==r['gap'] and z['dwell']=='1' and z['ratio']=='0.5')
        for prefix in ('dev8_','dev9_'):
            for item in ('first','last','late','valid','available'):
                key=prefix+item
                assert int(r[key])==sum(int(z[key]) for z in trials)
            for item in ('first','late'):
                assert r[prefix+item]==full[prefix+item]
            assert int(r[prefix+'last'])<=int(full[prefix+'last'])
    measures.append(section(name,data(folder/'streams.csv.gz'),n+144))
if (out/'levels/streams.csv').exists():
    compare_hashes('levels/streams.csv',['key','mode','requested_db','pcm'])
    measures.append(section('gain stress',data(out/'levels/streams.csv'),144))
    for row in data(out/'levels/builds.csv'):
        assert row['core']==cores['dev9' if row['version']=='trace' else row['version']]
save(out/'coverage.csv',measures)
print('All dev8 stream digests and directional score totals verified.')
