"""Unblind only after selecting a fixed dev17 archive. Use a common dev15 guide."""
from confirm_inputs import *
from blind_cache import ledger,localkey
from audit import rate
import pandas as pd
import pickle
from collections import defaultdict

HASH='b41a84b2f76a11f716601d68437e34ad0adb467e9607ccfd60057e86761f6eb7'
MAIN='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold valid inside'.split()
MORE='arrival_ms departure_ms absolute_c outside_ms peak_after'.split()
META='panel prior_duet_or_offgrid id family instrument rate'.split()


def metric(ts,stop,move,y,guide,drift,amount):
    q,_,_=rate(ts,stop,move,y,guide,drift,amount)
    q['unresolved']=int(q['over1_run'] and not q['terminal3'])
    err=y-(guide+move)
    ok=(abs(y-move-drift)<=50)&(abs(guide-drift)<=50)
    tail=(ts>=stop+.1)&(ts<=stop+.6)
    valid=ok&tail
    step=abs(np.diff(y))
    adjacent=valid[1:]&valid[:-1]
    end=np.flatnonzero(tail)[-1]
    return {k:q[k] for k in MAIN+MORE}|dict(
        endpoint=err[end] if valid[end] else np.nan,
        final_support=int(ok[tail][-3:].all()),
        peak=abs(err[valid]).max() if valid.any() else np.nan,
        travel=step[adjacent].sum(),pairs=int(adjacent.sum()),
        largest=step[adjacent].max() if adjacent.any() else np.nan,
        steps5=int((step[adjacent]>5).sum()))


def adverse_steps(ts,start,stop,move,drift,old,new):
    valid=(abs(old-move-drift)<=50)&(abs(new-move-drift)<=50)
    common=valid[1:]&valid[:-1]
    oldstep,newstep=abs(np.diff(old)),abs(np.diff(new))
    data={}
    for name,where in [('tail',(ts>=stop+.1)&(ts<=stop+.6)),('all',ts>=start)]:
        good=common&where[1:]
        data[name+'_pairs']=int(good.sum())
        data[name+'_added']=int((good&(oldstep<=5)&(newstep>5)).sum())
        data[name+'_removed']=int((good&(oldstep>5)&(newstep<=5)).sum())
    return data


def paired(ts,stop,mapped,cmd,guide,old,new,drift):
    times=stop+np.arange(.125,.576,.025)
    interp=lambda y:p.rec.interpolate(mapped,y,times)
    move=interp(cmd)
    g=interp(guide)
    a,b=interp(old),interp(new)
    ok=(abs(g-drift)<=50)&(abs(a-move-drift)<=50)&(abs(b-move-drift)<=50)
    return move,g,ok,a,b


def score(r):
    dest=CACHE/('score-'+r['id']+'.pkl')
    if dest.exists() and dest.with_suffix('.stamp').read_text()==candidate:
        return
    prior=FIXED_CACHE/('raw-'+r['id']+'.pkl')
    assert prior.exists()
    base=pickle.loads(prior.read_bytes())
    with np.load(FIXED_CACHE/(r['id']+'.npz')) as f:
        fixed=dict(f)
    values=defaultdict(list)
    ctrls={}
    signs={}
    drift=r['ref_delta_c']
    for key,pcm,nom,t,warp,cmd in inputs(r):
        path,pad,amount=key['path'],key['pad'],key['amount']
        assert key['pcm']==locked[localkey(key)]
        control=path in CONTROL
        for mode in p.MODES:
            short=dict(**key,mode=mode)
            label={k:r[k] for k in META}|short
            hit,h16,aux,old=base.pop(localkey(key)+(mode,))
            # The fixed, score-independent negative audit takes one entry in 64
            # by input/mode hash, plus the first untreated control per source.
            audit=(int(sha((key['pcm']+mode).encode())[:8],16)%64==0 or
                   (path=='dry' and mode=='standard' and pad==r['pads'][0]))
            if hit or audit:
                raw=replay(CANDIDATE_HOME/'probe',pcm,r['rate'],r['ref'],mode)
                h17=sha(raw)
                assert hit or h16==h17, ('unexpected non-entry change',short)
                result=parse(raw)
                assert aux==sha(np.delete(result,2,axis=1).tobytes()),short
                new=result[:,:3]
                if audit:
                    assert sha(replay(WORK/'dev16/probe',pcm,r['rate'],r['ref'],mode))==h16
            else:
                h17=h16
                new=old
            a=p.rec.as_cents(old,nom)
            b=p.rec.as_cents(new,nom)
            edits=(old[:,2]!=new[:,2])
            assert edits.any()==(h16!=h17)
            values['streams'].append(dict(**short,root=int(hit),audit=int(audit),native17=int(hit or audit),
                  frames=len(a),edits=int(edits.sum()),stream16=h16,stream17=h17,aux=aux))
            ts=old[:,0]/r['rate']-(p.T0+pad/r['rate'])
            if control:
                k=keyname(key,mode)
                assert np.array_equal(fixed[k+'_samples'],old[:,0])
                ctrls[path,pad,mode]=[fixed[k],a,b]
                values['controls'].append(dict(**label,stream15=str(fixed[k+'_sha']),
                    edits=int(edits.sum()),tracked16=int((old[:,1]==1).sum()),tracked17=int((new[:,1]==1).sum())))
                continue
            start,stop=p.CURVES[path][0][0],p.CURVES[path][0][-1]
            mapped=np.interp(ts,t,warp)
            move=np.interp(ts,t,cmd)
            control_kind='fixed' if path=='through' else 'dry'
            ctr=ctrls[control_kind,pad,mode]
            guide=p.c.near_at(ts,ctr[0],mapped)
            data=dict(**label,edits=int(edits.sum()))
            data.update(adverse_steps(ts,start,stop,move,drift,a,b))
            left=metric(ts,stop,move,a,guide,drift,amount)
            right=metric(ts,stop,move,b,guide,drift,amount) if edits.any() else left
            for suffix,q in [('16',left),('17',right)]:
                data.update({k+suffix:v for k,v in q.items()})
            values['movements'].append(data)
            # A sparse alternative-guide table. Unlisted combinations
            # have exactly the primary score on the same movement.
            for ver,other in zip(('16','17'),ctr[1:]):
                if np.array_equal(other,ctr[0],equal_nan=True):
                    continue
                ref=p.c.near_at(ts,other,mapped)
                altold=metric(ts,stop,move,a,ref,drift,amount)
                altnew=metric(ts,stop,move,b,ref,drift,amount) if edits.any() else altold
                z=dict(**short,guide=ver)
                for suffix,q in [('16',altold),('17',altnew)]:
                    z.update({k+suffix:v for k,v in q.items()})
                values['cross-guides'].append(z)
            for i in np.flatnonzero(edits):
                values['callbacks'].append(dict(**short,sample=int(old[i,0]),post_ms=(ts[i]-stop)*1000,
                    cmd=move[i],fixed15=guide[i],pitch16=a[i],pitch17=b[i],drift=drift))
            pairkey=(path,pad,mode,abs(amount))
            aligned=paired(ts,stop,mapped,move,guide,a,b,drift)
            if amount>0:
                signs[pairkey]=(aligned,key['pcm'])
            else:
                up,plus=signs.pop(pairkey)
                down=aligned
                good=up[2]&down[2]
                z=dict(id=r['id'],mode=mode,path=path,pad=pad,amount=abs(amount),
                       positive=plus,negative=key['pcm'],samples=int(good.sum()))
                for index,ver in [(3,'16'),(4,'17')]:
                    midpoint=(up[index]+down[index]-up[1]-down[1])/2
                    response=(up[index]-down[index]-up[0]+down[0])/2
                    z['midpoint'+ver]=abs(midpoint[good]).sum()
                    z['response'+ver]=abs(response[good]).sum()
                values['pairs'].append(z)
    assert not signs and not base
    tmp=dest.with_suffix('.tmp')
    tmp.write_bytes(pickle.dumps(dict(values),protocol=5))
    tmp.replace(dest)
    dest.with_suffix('.stamp').write_text(candidate)


def collect(roster):
    tables=defaultdict(list)
    for r in roster:
        dest=CACHE/('score-'+r['id']+'.pkl')
        assert dest.with_suffix('.stamp').read_text()==candidate
        for key,rows in pickle.loads(dest.read_bytes()).items():
            tables[key].extend(rows)
    assert len(tables['movements'])==38880 and len(tables['controls'])==1296
    assert len(tables['pairs'])==19440 and len(tables['streams'])==40176
    for key,rows in tables.items():
        write_csv(OUT/(key+'.csv.gz'),rows)
    write_csv(OUT/'identity.csv',[dict(dev16=sha(Path(os.environ['CORE16']).read_bytes()),dev17=candidate,
              manifest=HASH,roster=sha(RESERVE.read_bytes()),numpy=np.__version__)])


if __name__=='__main__':
    candidate=sys.argv[1]
    assert len(candidate)==64 and candidate==sha(Path(os.environ['CORE17']).read_bytes())
    assert sha((OUT/'inputs.csv').read_bytes())==HASH
    locked=ledger()
    roster=select()
    if len(sys.argv)>2 and sys.argv[2]=='incremental':
        jobs=[r for r in roster if (FIXED_CACHE/('raw-'+r['id']+'.pkl')).exists()]
    else:
        jobs=roster
    with Pool(N) as pool:
        for j,_ in enumerate(pool.imap_unordered(score,jobs)):
            if j%12==11:print('complete',j+1,flush=True)
    if len(jobs)==120:
        collect(roster)
