"""Common-support paired changes and a wider residual screen for large shifts."""
from collections import defaultdict
import sys
from pathlib import Path
from directions import read, save, PROFILES, np
from relative import START, END
from relative_score import SCORE_END


def errors(negative, positive, grid, band):
    def read_arm(x):
        residual = x[:,7]-x[:,8]
        filtered = np.where(abs(residual)<=band, residual, np.nan)
        return np.interp(grid, x[:,9], filtered, left=np.nan, right=np.nan)

    return .5*(read_arm(positive)-read_arm(negative))


def measures(left, right, mask):
    a = mask & np.isfinite(left)
    b = mask & np.isfinite(right)
    same = a & b
    x,y = abs(left[same]),abs(right[same])
    return dict(n=int(mask.sum()), valid9=int(a.sum()), valid10=int(b.sum()),
                lost=int((a & ~b).sum()), gained=int((b & ~a).sum()),
                shared=int(same.sum()), sum9=float(x.sum()), sum10=float(y.sum()),
                improved=int((y<x).sum()), worsened=int((y>x).sum()),
                improved01=int((x-y>.1).sum()), worsened01=int((y-x>.1).sum()),
                over5_9=int((x>5.).sum()), over5_10=int((y>5.).sum()))


def check(work,out,tag):
    baseline = tag=='dev9'
    stages=[]
    for item in read(out/'plan.csv'):
        name=item['id']
        with np.load(work/'dev9'/(name+'.npz'))as a,np.load(work/tag/(name+'.npz'))as b:
            for mode in PROFILES:
                grid=a['0.0_'+mode][:,6]
                for amplitude in item['sizes'].split():
                    keys=['-'+amplitude+'_'+mode,amplitude+'_'+mode]
                    traces=[[z[k] for k in keys]for z in (a,b)]
                    for band in (50,100):
                        old,new=[errors(*trace,grid,band)for trace in traces]
                        for period,t in [('full',START),('late',END+.1)]:
                            window=(grid>=t)&(grid<SCORE_END)
                            stages.append(dict(id=name,mode=mode,size=amplitude,band=band,period=period,
                                      family=item['family'],route=item['route'],split=item['split'],
                                      **measures(old,new,window)))
    assert len(stages)==3456
    groups=[]
    for band in (50,100):
        for period in ('full','late'):
            cohort=[r for r in stages if r['band']==band and r['period']==period]
            for field in ('all','size','split','family','route','mode'):
                parts=defaultdict(list)
                for r in cohort:parts[r.get(field,'all')].append(r)
                for label,rows in parts.items():
                    line=dict(band=band,period=period,group=field,label=label,pairs=len(rows))
                    for k in list(rows[0])[list(rows[0]).index('n'):]:
                        line[k]=sum(z[k] for z in rows)
                    assert line['valid9']-line['lost']==line['shared']==line['valid10']-line['gained']
                    for v in ['9','10']:
                        line['mae'+v]=line['sum'+v]/line['shared']if line['shared']else ''
                    groups.append(line)
                    if field=='all':print(line)
    if baseline:
        save(out/'baseline-sensitivity.csv',[{k:r[k]for k in ('band','period','group','label','pairs','n','valid9','sum9','mae9','over5_9')}for r in groups])
    else:
        for r,z in zip(groups,read(out/'baseline-sensitivity.csv'),strict=True):
            for k in ('band','period','group','label','pairs','n','valid9'):assert str(r[k])==z[k]
            if not r['lost']:assert str(r['sum9'])==z['sum9']
        score=read(out/'contrast.csv')
        for p in (r for r in groups if r['band']==50):
            late=p['period']=='late'
            for k in ('9','10'):
                row=next(z for z in score if z['build']=='dev'+k and z['group']==p['group'] and z['label']==p['label'])
                assert int(row['late' if late else 'valid'])==p['valid'+k]
                if not p['lost'] and not p['gained']:
                    assert abs(float(row['late_mae' if late else 'mae'])-p['mae'+k])<1e-9
        save(out/'sensitivity.csv',groups)
        save(out/'sensitivity-trials.csv.gz',stages)


if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
