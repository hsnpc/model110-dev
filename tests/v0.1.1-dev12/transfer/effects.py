"""Retain every differing metric in the mirrored, movement and hold comparisons."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev11/transfer'))
from import_legacy import read,save

def evaluate(work,out):
    rows=[]
    def record(panel,meta,left,right):
        for k in left.keys()&right.keys():
            if left[k]==right[k] or k in ('build','version','changed','stream','pcm'):continue
            attrs={t:meta.get(t,'') for t in ('schedule','id','key','path','mode','direction','gap','guide','follow','amount')}
            rows.append(dict(panel=panel,**attrs,metric=k,dev11=left[k],dev12=right[k]))
    source=work/'old'
    for name in ('mirrored.csv.gz','paired.csv.gz','response.csv.gz','plateau/holds.csv'):
        for q in read(source/name):
            def side(label):
                return {k.strip('_').removeprefix(label+'_').removesuffix('_'+label):v for k,v in q.items()
                       if k.startswith(label+'_') or k.endswith('_'+label)}
            record(name,q,side('dev9'),side('dev10'))
    for name in ('historical','directions','long-pause','relative','sources','recorders'):
        if name=='historical':
            groups=[read(source/name/(v+'.csv.gz'))for v in ('dev9','dev10')]
        else:
            d=read(source/name/('observations.csv.gz'if name=='sources'else 'trials.csv.gz'))
            groups=[[r for r in d if r.get('version',r.get('build'))==v]for v in ('dev9','dev10')]
        for a,b in zip(*groups,strict=True):
            assert all(a.get(k)==b.get(k)for k in ('key','id','mode','guide','direction','gap','path','sign'))
            record(name,a,a,b)
    # Every older mirror stream matched dev9 in both archived builds.
    trials=[]
    for item in read(source/'mirrored.csv.gz'):
        base={k:item[k]for k in ('id','mode','path','family','amount','pcm')}
        for build,slot in (('dev11','dev9'),('dev12','dev10')):
            trials.append(dict(**base,build=build,output=item[slot],
                 **{k.removeprefix(slot+'_'):v for k,v in item.items()if k.startswith(slot+'_')}))
    save(out/'mirror-trials.csv.gz',trials)
    summaries=[]
    for build in ('dev11','dev12'):
        batch=[r for r in trials if r['path'] not in ('dry','fixed') and r['build']==build]
        row=dict(build=build,trials=len(batch))
        for key in ('crossed','fixed_arrived','fixed_eligible_after','fixed_departed','fixed_terminal3',
                    'fixed_hold','fixed_hold1','fixed_hold5','fixed_valid','fixed_over5','fixed_absolute_c',
                    'spectrum_valid','spectrum_absolute_c'):
            row[key]=sum(float(z[key])for z in batch)
        summaries.append(row)
    save(out/'mirror-summary.csv',summaries)
    edits=work/'legacy/mirrored/reflection-frames.csv'
    if edits.exists():
        raw=read(edits)
        for r in raw:
            r['dev11']=r.pop('dev5')
            r['dev12']=r.pop('dev6')
        save(out/'mirror-edits.csv',raw)
    rows.sort(key=lambda z:tuple(z.values()))
    print('Changed metric cells',len(rows))
    save(out/'metric-changes.csv',rows)

if __name__=='__main__':evaluate(*map(Path,sys.argv[1:]))
