"""Compact comparison of two independent runs against the same dev16 stream set."""
from confirm_inputs import *
import pandas as pd
import shutil
import gzip

KEY=['id','mode','path','amount','pad','pcm']
METRICS='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold valid inside arrival_ms departure_ms absolute_c outside_ms peak_after endpoint final_support peak travel pairs largest steps5'.split()
COUNTS='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold valid steps5'.split()
BETTER='arrived eligible_after terminal3 hold valid final_support'.split()
WORSE='departed over1_run unresolved over5_run steps5'.split()
HARM={'arrival_ms':'later_arrival','outside_ms':'longer_outside','absolute_c':'higher_abs_sum',
      'peak':'higher_peak','endpoint':'larger_terminal_error','travel':'more_travel','largest':'larger_step'}


def flags(row,v,u):
    hard=[f for f in BETTER if row[f+u]<row[f+v]]+[f for f in WORSE if row[f+u]>row[f+v]]
    soft=[]
    for f,tag in HARM.items():
        a,b=row[f+v],row[f+u]
        if f=='endpoint':a,b=abs(a),abs(b)
        if b>a+1e-8:
            soft.append(tag)
    return ' '.join(hard),' '.join(soft)


def trajectories(base,target):
    a,b=[pd.read_csv(root/'movements.csv.gz') for root in (base,OUT)]
    assert len(a)==len(b)==38880
    s=[]
    for root in (base,OUT):
        s.append(pd.read_csv(root/'streams.csv.gz'))
    original=s[0].merge(s[1],on=KEY,suffixes=('A8','A9'),validate='1:1')
    assert len(original)==40176
    for k in 'frames aux root audit native17 stream16'.split():
        assert (original[k+'A8']==original[k+'A9']).all()
    original['changed']=original.stream17A8!=original.stream17A9
    original['any_edit']=(original.editsA8>0)|(original.editsA9>0)
    changed=original[original.any_edit].copy()
    changed.drop(columns=['stream16A9','framesA9','auxA9','rootA9','auditA9','native17A9']).to_csv(target/'stream-union.csv.gz',index=False)
    im=original[(original.amount!=0)&(original.any_edit)][KEY+['changed']].copy()
    d=im.merge(a,on=KEY,validate='1:1').merge(b,on=KEY,validate='1:1',suffixes=('A8','A9'))
    selected=d[KEY+['changed']].copy()
    selected['family']=d.familyA8
    selected['panel']=d.panelA8
    review={z['id'] for z in read(Path(__file__).with_name('initial-review.csv'))}
    selected['initial_review']=d.id.isin(review).astype(int)
    for f in METRICS:
        assert d[f+'16A8'].equals(d[f+'16A9'])
        selected[f+'16']=d[f+'16A8']
        for arm in ['A8','A9']:
            selected[f+arm]=d[f+'17'+arm]
    for name in ('edits','all_added','all_removed','tail_added','tail_removed'):
        for v in ('A8','A9'):
            selected[name+v]=d[name+v]
    for v,u in [('16','A8'),('16','A9'),('A8','A9')]:
        pairs=[flags(row,v,u) for row in selected.to_dict('records')]
        for j,group in enumerate(['adverse','diagnostic']):
            selected[group+'_'+v+'_'+u]=[x[j] for x in pairs]
    selected.to_csv(target/'motion-union.csv.gz',index=False)
    adverse=selected[selected.filter(regex='^(adverse|diagnostic)_').ne('').any(axis=1)]
    adverse.to_csv(target/'adverse.csv.gz',index=False)
    selected[selected.changed].to_csv(target/'motion-differences.csv.gz',index=False)
    # Both candidate callback logs are sparse against the identical baseline.
    cb=[]
    for arm,root in [('A8',base),('A9',OUT)]:
        path=root/'callbacks.csv.gz'
        if path.exists():
            x=pd.read_csv(path)
            x['arm']=arm
            cb.append(x)
    if cb:
        z=pd.concat(cb,ignore_index=True)
        k=KEY+['sample']
        g=z.groupby(k,dropna=False).pitch16
        assert (g.max()-g.min()).abs().dropna().max()<1e-9
        first=z.drop_duplicates(k).drop(columns=['arm','pitch17'])
        for v in ('A8','A9'):
            side=z[z.arm==v][k+['pitch17']].rename(columns={'pitch17':'pitch'+v})
            first=first.merge(side,on=k,how='left',validate='1:1')
            first['pitch'+v]=first['pitch'+v].fillna(first.pitch16)
        first['changed']=first.pitchA8!=first.pitchA9
        first.to_csv(target/'callback-union.csv.gz',index=False)
    summaries=[]
    for arm,root in [('A8',base),('A9',OUT)]:
        y=pd.read_csv(root/'summary.csv')
        y=y[y.group=='total'].copy()
        y['arm']=arm
        summaries.append(y)
    pd.concat(summaries,ignore_index=True).to_csv(target/'aggregate.csv',index=False)
    return dict(panel='reserve',jobs=len(original),changed8=int((original.editsA8>0).sum()),
                changed9=int((original.editsA9>0).sum()),different=int(original.changed.sum()))


def extras(base,target):
    records=[]
    for name,path,key in [('prior','prior/jobs.csv.gz',['key','pcm']),('harmonica','interrupt17.csv',['pcm','mode','id','side','at','branch','shape']),
                          ('calibrated','calibration.csv.gz',['pcm']),('horizons','horizons.csv.gz',['pcm','end_ms'])]:
        x,y=[pd.read_csv(root/path) for root in (base,OUT)]
        assert len(x)==len(y)
        u=x.merge(y,on=key,validate='1:1',suffixes=('A8','A9'))
        assert len(u)==len(x)
        old,new={'harmonica':('native16','trace'),'horizons':('trace16','trace17')}.get(name,('stream16','stream17'))
        assert (u[old+'A8']==u[old+'A9']).all()
        change=u[new+'A8']!=u[new+'A9']
        if change.any():
            u[change].to_csv(target/(name+'-differences.csv.gz'),index=False)
        # Horizons reuse the same movement recording at each terminal clock.
        if name=='horizons':
            u=u.drop_duplicates(['idA8','pcm'])
        records.append(dict(panel=name,jobs=len(u),changed8=int((u[old+'A8']!=u[new+'A8']).sum()),
             changed9=int((u[old+'A9']!=u[new+'A9']).sum()),different=int((u[new+'A8']!=u[new+'A9']).sum())))
    return records


if __name__=='__main__':
    base=Path(sys.argv[1])
    target=OUT/'rejected/initial'
    target.mkdir(exist_ok=True,parents=True)
    for f in ['freeze.csv','freeze.txt','identity.csv','uncertainty.csv']:
        if (base/f).exists():shutil.copy(base/f,target/f)
    rows=[trajectories(base,target)]
    if '--reserve-only' not in sys.argv:
        rows+=extras(base,target)
    write_csv(target/'comparison.csv',rows)
    hashes=[]
    for name in ['streams.csv.gz','movements.csv.gz','controls.csv.gz','callbacks.csv.gz',
                 'pairs.csv.gz','guides.csv','cross-guides.csv.gz','prior/jobs.csv.gz',
                 'prior/paired-scores.csv.gz','interrupt17.csv','horizons.csv.gz','calibration.csv.gz',
                 'gaps.csv','veto.csv','shifts.csv.gz']:
        if not (base/name).exists() or not (OUT/name).exists():continue
        a,b=[(x/name).read_bytes() for x in (base,OUT)]
        if name.endswith('.gz'):a,b=gzip.decompress(a),gzip.decompress(b)
        hashes.append(dict(file=name,A8=sha(a),A9=sha(b),identical=int(a==b)))
    write_csv(target/'paired-hashes.csv',hashes)
