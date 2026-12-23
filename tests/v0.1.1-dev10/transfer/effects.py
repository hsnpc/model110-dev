"""Count paired gains and losses separately for each movement and panel."""
from collections import defaultdict
from pathlib import Path
import sys
from compact import data, save


def summary(out):
    grouped=defaultdict(list)
    def collect(panel,path,old,new,fields):
        for k in fields:
            if old[k]==new[k]=='':continue
            grouped[panel,path,k].append((old[k],new[k]))

    def side(row,v):
        label='dev'+v
        return {k.replace(label+'_','').replace('_'+label,''):a for k,a in row.items()
                if k.startswith(label+'_') or k.endswith('_'+label)}

    for r in data(out/'mirrored.csv.gz'):
        if r['path'] in ('dry','fixed'):continue
        collect('mirror',r['path'],side(r,'9'),side(r,'10'),
                ('first_motion_ms','midpoint_ms','fixed_valid','fixed_absolute_c','fixed_over5',
                 'fixed_arrived','fixed_arrival_ms','fixed_eligible_after','fixed_departed','fixed_terminal3'))
    for fn in ('paired.csv.gz','plateau/holds.csv'):
        for r in data(out/fn):
            if r['guide']!='fixed' or r.get('follow','0.5')!='0.5':continue
            collect('schedules' if 'schedule'in r else 'plateau',r.get('path','hold'),side(r,'9'),side(r,'10'),
                    ('missing','off','paired','abs_sum','arrival','arrival_ms','eligible','departed','departure5','final3'))

    for section in ('historical','sources','recorders','directions','long-pause','relative'):
        if section=='historical':
            groups=[[r for r in data(out/section/('dev'+tag+'.csv.gz')) if r['guide']=='fixed'] for tag in ('9','10')]
        else:
            guide='dry' if section in ('directions','long-pause') else 'fixed'
            file='observations.csv.gz' if section=='sources'else 'trials.csv.gz'
            rows=data(out/section/file)
            groups=[[r for r in rows if r.get('guide',guide)==guide and r.get('build',r.get('version'))=='dev'+tag]
                    for tag in ('9','10')]
        for a,b in zip(*groups,strict=True):
            assert all(a.get(k)==b.get(k) for k in ('id','mode','path','key','direction','gap','size','sign'))
            if section in ('historical','sources'):
                fields=('absent','coarse','pairs','abs_sum','arrived','arrival_ms','departed','hold5','first_leg','last_leg')
            elif section=='recorders':
                fields=('valid','absolute_c','over5','arrived','arrival_ms','eligible_after','departed','terminal3')
            elif section=='relative':
                fields=('missing','coarse','valid','abs_sum','half','half_ms','arrived','arrival_ms','eligible',
                        'departed','terminal','late','late_abs_sum','late_above5')
            else:
                fields=('missing','coarse','valid','abs_sum','first','late_first','return_seen',
                        'first_delay_ms','return_delay_ms','arrival','arrival_ms','eligible','departed','terminal')
            label=a.get('path',a.get('split',a.get('gap','')))
            collect(section,label,a,b,fields)

    totals=[]
    for (panel,arm,metric),values in sorted(grouped.items()):
        z=[(float(a),float(b))for a,b in values if a!=''and b!='']
        d=dict(panel=panel,arm=arm,metric=metric,n=len(values),shared=len(z),
               gained=sum(a==''and b!=''for a,b in values),lost=sum(a!=''and b=='' for a,b in values),
               lower=sum(b<a for a,b in z),higher=sum(b>a for a,b in z),
               old_shared=sum(a for a,b in z),new_shared=sum(b for a,b in z))
        assert d['shared']+d['gained']+d['lost']==d['n']
        totals.append(d)
    save(out/'paired-effects.csv',totals)
    print('Effects',len(totals),'rows with',sum(any(r[k]for k in ('gained','lost','lower','higher'))for r in totals),'changed rows')




def identities(out):
    """Connect changed stream digests back to upstream recordings and test coordinates."""
    existing={(r['schedule'],r['key']):r['id']for r in data(out/'plans.csv')}
    historical={r['key']:r['id']for r in data(out/'historical/frames.csv.gz')}
    diffs=[]
    counts=defaultdict(int)
    def add(label,r,a,b,name):
        counts[label]+=1
        if a==b:return
        fields=('mode','path','schedule','key','direction','gap','amount','route','rate','align27','requested_db')
        diffs.append(dict(panel=label,id=name,**{k:r.get(k,'')for k in fields},
                          pcm=r.get('pcm',r.get('pcm_sha')),dev9=a,dev10=b))
    for panel,fn in [('mirror','mirrored.csv.gz'),('schedules','streams.csv.gz'),('historical','historical/streams.csv.gz'),
                     ('plateau','plateau/streams.csv'),('recorder sources','recorders/streams.csv.gz'),
                     ('alignment','crest-hashes.csv.gz'),('directions','directions/streams.csv.gz'),
                     ('long-pause','long-pause/streams.csv.gz'),('gain stress','levels/streams.csv'),
                     ('signed ramps','relative/streams.csv.gz')]:
        if panel=='gain stress' and not (out/fn).exists():continue
        for r in data(out/fn):
            if panel=='schedules':
                add(panel,r,r['raw9'],r['raw10'],existing[r['schedule'],r['key']])
            else:
                label=panel+' '+r['group'] if panel=='alignment'else panel
                name=historical[r['key']] if panel=='historical' else r['id']
                add(label,r,r['dev9'],r['dev10'],name)
    obs=data(out/'sources/observations.csv.gz')
    rows=[[r for r in obs if r['guide']=='fixed'and r['build']==v]for v in ('dev9','dev10')]
    for a,b in zip(*rows,strict=True):
        assert (a['id'],a['mode'],a['path'],a['pcm'])==(b['id'],b['mode'],b['path'],b['pcm'])
        add('harp and ocarina sources',a,a['stream'],b['stream'],a['id'])
    for r in data(out/'coverage.csv'):
        assert counts[r['panel']]==int(r['streams'])
        assert sum(z['panel']==r['panel']for z in diffs)==int(r['changed'])
    assert sum(counts.values())==(14472 if 'gain stress' in counts else 14328)
    save(out/'changed-streams.csv',diffs)
    print('Changed output streams',len(diffs),'recording IDs',len({r['id']for r in diffs}))


if __name__=='__main__':
    summary(Path(sys.argv[1]))
    identities(Path(sys.argv[1]))
