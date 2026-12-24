"""Keep short-pre-roll, sample-rate and synthetic endpoint denominators visible."""
from confirm_inputs import *
import pandas as pd

if __name__=='__main__':
    d=pd.read_csv(OUT/'calibration.csv.gz')
    assert len(d)==480 and d.pcm.nunique()==480
    d['preroll']=np.where(d.cut==0,'full','cut')
    d['magnitude']=abs(d.amount)
    d['sign']=np.select([d.amount<0,d.amount>0],['down','up'],default='stationary')
    groups=[('all','all',d)]
    for name in ['path','sign','magnitude','rate','preroll','weak','stretch','decay','vibrato','swap','beat','mode']:
        groups.extend((name,key,g) for key,g in d.groupby(name))
    groups.extend(('rate_preroll',f'{r}/{p}',g) for (r,p),g in d.groupby(['rate','preroll']))
    rows=[]
    for name,label,g in groups:
        row=dict(group=name,value=label,jobs=len(g),frames=g.frames.sum(),irregular=g.mixed.sum(),
                 changed=(g.stream16!=g.stream17).sum(),edits=g.edits.sum(),added5=g.all_added.sum(),removed5=g.all_removed.sum())
        for v in ('16','17'):
            for key in ('arrived','eligible_after','departed','unresolved','terminal3','hold','valid',
                        'support900','in900','support1200','in1200','common','over1','support_change'):
                x=g[key+v]
                row[key+v]=int(x.sum()) if x.notna().any() else ''
            row['mae'+v]=g['absolute_c'+v].sum()/max(1,row['valid'+v])
        rows.append(row)
    write_csv(OUT/'calibration-summary.csv',rows)
    d[d.stream16!=d.stream17].to_csv(OUT/'calibration-changes.csv',index=False)
    print(rows[0])
