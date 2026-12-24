"""Account for movement and guide changes separately on the evidence union."""
from report17 import *
def summarize_pairs():
    pairs=pd.read_csv(X/'pairs.csv')
    result=[]
    for z in pairs.to_dict('records'):
        stop=p.CURVES[z['path']][0][-1]
        grid=stop+np.arange(.125,.576,.025)
        aligned=[]
        for k in ('positive','negative'):
            q=getlive(z[k],z['mode'])
            i=index[z['id']];dr=roster[i]['drift']
            interp=lambda u:p.rec.interpolate(q['clock'],u,grid)
            y=[interp(q[f]) for f in ['16','17']]
            ref=interp(guide(z,q,'15'));move=interp(q['move'])
            valid=(abs(ref-dr)<=50)&(abs(y[0]-move-dr)<=50)&(abs(y[1]-move-dr)<=50)
            aligned.append((valid,ref,move,*y))
        a,b=aligned;sel=a[0]&b[0]
        assert z['n']==sel.sum()
        for j,v in [(3,'16'),(4,'17')]:
            mid=abs((a[j]+b[j]-a[1]-b[1])/2)[sel].sum()
            dif=abs((a[j]-b[j]-a[2]+b[2])/2)[sel].sum()
            if v=='16':
                assert np.isclose(z['common16'],mid) and np.isclose(z['response16'],dif)
            z['common'+v]=mid;z['response'+v]=dif
        result.append(z)
    d=pd.DataFrame(result)
    d.to_csv(E/'pairs.csv.gz',index=False)
    for k,b in [('fine',d[d.amount<=1]),('larger',d[d.amount>1])]:
        print(k,len(b),b.n.sum(),(b[['common16','common17','response16','response17']].sum()/b.n.sum()).round(5).to_dict(),flush=True)
def spread():
    earlier=pd.read_csv(V/'spread.csv.gz')
    earlier['output17']=earlier.output16
    earlier['difference17']=earlier.difference16
    new=pd.read_csv(Q/'phase-15-changes.csv.gz')
    phase=pd.read_csv(V/'phase-15.csv.gz')
    key=['id','mode','path','amount']
    for vals,sub in phase.merge(new[key].drop_duplicates(),on=key).groupby(key):
        assert len(sub)==9
        i=index[vals[0]];dr=roster[i]['drift']
        grid=p.CURVES[vals[2]][0][-1]+np.arange(.125,.576,.025)
        track=[]
        for z in sub.to_dict('records'):
            q=data(z)
            fill=lambda u:p.rec.interpolate(q['ts'],u,grid)
            track.append([fill(guide(z,q,'15')),fill(q['move']),fill(q['16']),fill(q['17'])])
        a=np.stack(track)
        ok=(abs(a[:,0]-dr)<=50).all(axis=0)&(abs(a[:,2:]-a[:,1:2]-dr)<=50).all(axis=(0,1))
        rms=lambda z:np.sqrt(z[:,ok].var(axis=0).mean())if any(ok)else np.nan
        ix=np.where((earlier[key]==list(vals)).all(axis=1))[0]
        assert len(ix)==1
        j=ix[0]
        assert earlier.at[j,'n']==ok.sum()
        for n,v in enumerate(['16','17']):
            for s,t in [('output',a[:,2+n]),('difference',a[:,2+n]-a[:,0]-a[:,1])]:
                value=rms(t)
                if v=='16':assert np.isclose(value,earlier.at[j,s+v],equal_nan=True)
                earlier.at[j,s+v]=value
    earlier.to_csv(E/'spread.csv.gz',index=False)
    rr=earlier[earlier.n==19]
    print('RMS',len(rr),rr[['output16','output17']].quantile([.5,.9]).round(7).to_dict(),flush=True)
def instrument():
    d=pd.read_csv(X/'effects.csv.gz')
    f=pd.read_csv(X/'frames.csv.gz')
    o=pd.read_pickle(W/'detail.pkl')
    keys0=keys+['sample']
    updates=[];out=[];cross=[];arms=[];grids=[]
    for z in d.to_dict('records'):
        q=data(z)
        assert str(q['h16'])==z['stream16']
        current=q['17'];y=q['16'];ts=q['ts']
        assert np.array_equal(np.isfinite(current),np.isfinite(y))
        stop=p.CURVES[z['path']][0][-1]
        win=(ts>=stop+.1)&(ts<=stop+.6)
        sel=(current!=y)&np.isfinite(y)
        meta={k:z[k] for k in keys+['panel','pcm','cross','history','branch']}
        if z['changed']:
            for j in np.flatnonzero(win):updates.append([*[z[k] for k in keys],q['sample'][j],current[j],q['a'][j],q['b'][j]])
        for gver in ('15','16','17'):
            g=guide(z,q,gver)
            for v in ('16','17'):
                value=call(z,q,v,g,False)
                cross.append({**meta,'v':v,'guide':gver,**{f:value[f]for f in metrics+['absolute_c','arrival_ms']}})
        if not z['changed']:continue
        g=guide(z,q,'15')
        for v in ('16','a','b','17'):
            target=q[v];t=call(z,q,v,g,False)
            da=np.abs(np.diff(y));db=np.abs(np.diff(target))
            good=np.isfinite(da)&np.isfinite(db)
            delta=(target!=y)&np.isfinite(y)
            within=(win[1:]&win[:-1])&good
            changed=(delta[1:]|delta[:-1])&good
            b=abs(target-(g+q['move']))
            valid=win&(abs(g-roster[index[z['id']]]['drift'])<=50)&(abs(target-q['move']-roster[index[z['id']]]['drift'])<=50)
            arm={**meta,'v':v,'digest':str(q['h'+v]),'changes':sum(delta),
              'all_peak':np.max(db[good],initial=0.),'modified_peak':np.max(db[changed],initial=0.),
              'window_peak':np.max(db[within],initial=0.),'window_travel':db[within].sum(),
              'full_travel':db[good].sum(),'max_abs_error':np.max(b[valid],initial=0.),
              'first_change_ms':((ts[delta][0]-stop)*1000 if any(delta) else np.nan),
              'last_change_ms':((ts[delta][-1]-stop)*1000 if any(delta) else np.nan),
              'max_abs_change':abs(target[delta]-y[delta]).max(initial=0),
              'new5':sum((da<=5)&(db>5)),'removed5':sum((da>5)&(db<=5)),
              'new5window':sum((da<=5)&(db>5)&within),'removed5window':sum((da>5)&(db<=5)&within)}
            arms.append(dict(arm,**{k:t[k] for k in fields+['endpoint']}))
        for j in np.flatnonzero(sel):
            out.append(dict(**meta,sample=int(q['sample'][j]),time_ms=ts[j]*1e3,ms=(ts[j]-stop)*1e3,inside_window=int(win[j]),
               guide=g[j]+q['move'][j],dev16=y[j],dev17=current[j],delta=current[j]-y[j]))
    frames=f.merge(pd.DataFrame(updates,columns=keys0+['dev17','handoff','fine']),on=keys0,validate='1:1')
    assert len(frames)==len(f) and frames.dev17.notna().sum()==frames.dev16.notna().sum()
    frames.to_csv(E/'window.csv.gz',index=False,float_format='%.12g')
    changes=pd.DataFrame(out)
    changes.to_csv(E/'all-edits.csv.gz',index=False,float_format='%.12g')
    a=pd.DataFrame(arms)
    assert (a[a.v=='17'].new5==0).all()
    a.to_csv(E/'arms.csv.gz',index=False,float_format='%.12g')
    print('arms',a.groupby('v')[['arrived','eligible_after','departed','unresolved','hold','new5','removed5']].sum().to_string())
    c=pd.DataFrame(cross)
    c.to_csv(E/'controls.csv.gz',index=False,float_format='%.12g')
    print(c.groupby(['guide','v'])[['arrived','eligible_after','departed','unresolved','hold']].sum().to_string())
    # Store only the contemporaneous evidence for the affected traces.
    chosen=changes[keys].drop_duplicates()
    o=o.merge(chosen,on=keys)
    o=o.drop(columns=['cohort','panel','pcm','guide'],errors='ignore')
    o.to_csv(E/'observer.csv.gz',index=False,float_format='%.10g')
    j=pd.read_csv(X/'jumps.csv').merge(frames[keys0+['dev15','dev16','dev17','guide']],on=keys0,validate='1:1')
    steps=frames.groupby(keys)[['dev15','dev16','dev17']].diff().add_prefix('actual_step')
    j=j.merge(pd.concat([frames[keys0],steps],axis=1),on=keys0,validate='1:1')
    assert len(j)==53 and np.allclose(j.step16,j.actual_stepdev16) and (j.actual_stepdev17.abs()<=5).all()
    j.to_csv(E/'jumps.csv',index=False)
    print('jump medians',j[['step15','step16','actual_stepdev17']].abs().median().round(6).tolist(),flush=True)
if __name__=='__main__':
    spread();summarize_pairs();instrument()
