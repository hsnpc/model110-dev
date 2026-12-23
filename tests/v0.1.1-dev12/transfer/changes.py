"""Expand changed legacy stream records into local callback differences."""
from pathlib import Path
import sys
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev11/transfer'))
from import_legacy import read,save

def inspect(work,out):
    records=read(out/'changed-streams.csv') if (out/'changed-streams.csv').exists()else []
    detail=[]
    coverage=[]
    offsets=work/'old/reflected-offsets'
    for filename in ('summary.csv','own-summary.csv','edits.csv.gz','streams.csv.gz','trials.csv.gz','own-trials.csv.gz'):
        if not (offsets/filename).exists():continue
        rows=[]
        for data in read(offsets/filename):
            item={k.replace('dev10','dev12').replace('dev9','dev11'):v for k,v in data.items()}
            if 'build' in item:item['build']={'dev9':'dev11','dev10':'dev12'}[item['build']]
            rows.append(item)
        save(out/'offsets'/filename,rows)
    for row in records:
        panel=row['panel']
        s=row['id']
        mode=row['mode']
        path=row['path']
        key=row['key']
        if panel=='extra':
            # The offset driver already asserts that every non-pitch column agrees.
            selected=[d for d in read(out/'offsets/edits.csv.gz') if all(d[k]==row[k] for k in ('id','path','mode','align27'))]
            assert selected
            coverage.append(dict(panel=panel,id=s,pcm=row['pcm'],mode=mode,layout='offset',changed=len(selected)))
            for d in selected:
                detail.append(dict(panel=panel,id=s,pcm=row['pcm'],mode=mode,path=path,j=d['index'],
                    delta_c=float(d['dev12'])-float(d['dev11']),target11='',target12='',detection=0,rings=0))
            continue
        if panel=='mirror' or panel=='recorder sources':
            folder='reflect' if panel=='mirror' else 'recorders'
            fn=s+'.npz'
            item=f'{path}_{mode}'
            layout='harmonics'
        elif panel in ('directions','long-pause','signed ramps'):
            folder='relative' if panel=='signed ramps' else panel
            fn=s+'.npz'
            item=f"{row['amount']}_{mode}" if folder=='relative' else f"{row['direction']}_{row['gap']}_{mode}"
            layout='native'
        elif panel in ('schedules','historical','harp and ocarina sources'):
            folder={'schedules':row['schedule'],'historical':'history','harp and ocarina sources':'sources'}[panel]
            fn='traces.npz'
            item=f'{key}_{mode}_{path}'
            layout='cents'
        else:
            coverage.append(dict(panel=panel,id=s,pcm=row['pcm'],mode=mode,layout='hash',changed=''))
            continue
        builds=('dev5','dev6')if panel=='mirror'else ('dev9','dev10')
        arrays=[]
        for build in builds:
            with np.load(work/'legacy'/folder/build/fn) as f:arrays.append(f[item])
        def unpack(x):
            if layout=='cents':return x[1],x[2]
            y=np.full(len(x),np.nan)
            live=x[:,1]==1
            y[live]=1200*np.log2(x[live,2])
            return y,x[:,3]
        a,b=arrays
        old,q=unpack(a)
        new,r=unpack(b)
        if layout=='cents':
            diff=np.any(~np.isclose(a,b,rtol=0,atol=0,equal_nan=True),axis=0)
        else:
            cols=30 if layout=='harmonics'else 6
            diff=(a[:,:cols]!=b[:,:cols]).any(axis=1)
        coverage.append(dict(panel=panel,id=s,pcm=row['pcm'],mode=mode,layout=layout,changed=sum(diff)))
        for j in np.flatnonzero(diff):
            delta=new[j]-old[j]
            detail.append(dict(panel=panel,id=s,pcm=row['pcm'],mode=mode,path=path,j=j,
                delta_c=delta if np.isfinite(delta)else '',target11=q[j],target12=r[j],
                detection=int(np.isfinite(old[j])!=np.isfinite(new[j])),
                rings=int(np.any(a[j,6:30]!=b[j,6:30]))if layout=='harmonics' else ''))
    save(out/'trace-coverage.csv',coverage)
    save(out/'trace-edits.csv',detail)
    print('Callback traces',len(coverage),'edited callbacks',len(detail))
if __name__=='__main__':inspect(*map(Path,sys.argv[1:]))
