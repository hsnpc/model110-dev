"""List each whole-stream render and recheck every stationary score on common support."""
from report17 import *
from partials import measure
@lru_cache(maxsize=8)
def reference(i):return measure(roster[i])
def run():
    rows=[];ac=[]
    d=todo()
    assert len(d)==11407 and not d.duplicated(['pcm','mode']).any()
    for z in d.to_dict('records'):
        s=data(z);m=z['mode']
        h=str(s['h17']);i=index[z['id']];r=roster[i]
        assert str(s['h16'])==z['stream16'] and (z['affected'] or h==z['stream16'])
        if z['affected']:assert h==str(s['hab']) and s['paired']
        a,b=s['16'],s['17']
        np.testing.assert_equal(np.isfinite(a),np.isfinite(b))
        changed=(a!=b)&np.isfinite(a)
        rows.append({**{k:z[k] for k in keys+['panel','pcm','stream16','stream15','aux']},'stream17':h,
            'samples':len(a),'supported':int(np.isfinite(a).sum()),'changed':int(changed.sum()),
            'instrumented':int(s['paired']),'ab':int(z['affected'])})
        if z['panel']!='control':continue
        t=s['ts']
        y=controls('15',i)
        key=f"{z['path']}_0_{z['pad']}"
        assert z['stream15']==str(y[key+'_'+m+'_hash']) and z['pcm']==str(y[key+'_pcm'])
        row={k:z[k]for k in ['id','family','mode','path','pad','pcm','aux','stream16']}
        row.update(stream17=h,edits=int(changed.sum()),max_edit=np.max(abs(a[changed]-b[changed]),initial=0))
        if any(changed):
            grid,orders=reference(i)
            guide=p.rec.interpolate(grid,orders[0],t)
            within=changed&(abs(guide-r['drift'])<=50)
        else:
            within=changed;guide=np.zeros_like(a)
        valid=(t>=.585)&(t<=1.085)&(abs(a-r['drift'])<=50)&(abs(b-r['drift'])<=50)
        assert valid.sum()==z['readings']
        row.update(readings=int(valid.sum()),supported=int(within.sum()))
        for v,g in [('16',a),('17',b)]:
            delta=np.diff(g);slight=np.minimum(abs(delta[1:]),abs(delta[:-1]))
            sel=(delta[:-1]*delta[1:]<0)&valid[:-2]&valid[1:-1]&valid[2:]
            row['err'+v]=abs(g[within]-guide[within]).sum()
            row['travel'+v]=np.abs(delta[valid[1:]&valid[:-1]]).sum()
            row['step1_'+v]=int(((abs(delta)>1)&valid[1:]&valid[:-1]).sum())
            for lim in (1,3,5):row[f'reversal{lim}_{v}']=int((sel&(slight>lim)).sum())
        for field in ('travel16','step1_16','reversal1_16','reversal3_16','reversal5_16'):
            assert np.isclose(z[field],row[field]),(field,z[field],row[field])
        ac.append(row)
    a=pd.DataFrame(rows)
    a.to_csv(R/'build/replay.csv.gz',index=False)
    print(a.groupby('panel')[['samples','changed','instrumented','ab']].sum())
    print(a.groupby('panel').size())
    c=pd.DataFrame(ac);assert len(c)==5184
    c.to_csv(R/'controls/untreated.csv.gz',index=False)
    print(c[c.edits>0].groupby(['id','path']).size())
    print(c.sum(numeric_only=True).to_string())
if __name__=='__main__':run()
