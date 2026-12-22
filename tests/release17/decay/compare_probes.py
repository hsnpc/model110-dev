"""Use the physical target and the suite's native score for shifted notes."""
from bank import *
def run():
    d=out.parent/'probes'
    old=read(dev/'validation/v016/range/range/probes/trials.csv')
    new=read(d/'trials.csv')
    assert len(old)==len(new)==10504
    for x,y in zip(old,new,strict=True):
        assert all(x[k]==y[k]for k in 'id case mode rate a4 aim_hz gain_scale'.split())
    z=[]
    for suite in ['all']+sorted({r['suite']for r in old}):
        rows=[(a,b)for a,b in zip(old,new)if suite=='all'or a['suite']==suite]
        s=dict(suite=suite,trials=len(rows))
        for key in 'hit stable no_output wrong_only any_wrong octave clean late_frames late_tracked late_nearest late_original'.split():
            for i in (0,1):
                s[key+str(i+16)]=sum(int(r[i][key]or 0)for r in rows)
            s[key+'_gain']=sum(max(0,int(y[key]or 0)-int(x[key]or 0))for x,y in rows)
            s[key+'_loss']=sum(max(0,int(x[key]or 0)-int(y[key]or 0))for x,y in rows)
        s['earlier']=sum(float(y['third_ms'])<float(x['third_ms']) for x,y in rows if x['third_ms']and y['third_ms'])
        s['slower']=sum(float(y['third_ms'])>float(x['third_ms']) for x,y in rows if x['third_ms']and y['third_ms'])
        z.append(s)
    write(d/'paired.csv',z)
    keys='hit stable no_output wrong_only any_wrong octave clean third_ms late_tracked late_nearest late_original track'.split()
    changed=[dict(case=x['case'],mode=x['mode'],**{k+str(i+16):r[k] for k in keys for i,r in enumerate((x,y))})for x,y in zip(old,new)if any(x[k]!=y[k]for k in keys)]
    if changed:write(d/'changes.csv',changed)
    print(z[0])
if __name__=='__main__':run()
