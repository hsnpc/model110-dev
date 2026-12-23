"""Score signed ramp pairs at matched source times and each arm against a frozen dry guide."""
from pathlib import Path
import sys
from directions import read, save, PROFILES, triple, dry_reference, np
from relative import START, END

SCORE_END = .96


def summarize(times, support, valid, err, post):
    late = valid & post
    return dict(
        scheduled=int(times.sum()), supported=int(support.sum()), valid=int(valid.sum()),
        abs_sum=float(np.abs(err[valid]).sum()), above5=int((valid & (abs(err) > 5.)).sum()),
        late=int(late.sum()), late_abs_sum=float(np.abs(err[late]).sum()),
        late_signed=float(err[late].sum()), late_above1=int((late & (abs(err)>1.)).sum()),
        late_above5=int((late & (abs(err)>5.)).sum()))


def single(x, dry, size):
    t, y, movement, where = x[:, 6:].T
    ref = dry_reference((dry[:, 6], dry[:, 7]), where)
    use = (t >= START) & (t < 1.)
    supported = use & (abs(ref) <= 50.)
    ok = supported & (abs(y-movement) <= 50.)
    bad = use & (abs(y-movement) > 50.)
    post = t >= END
    err = y-ref-movement
    mid = np.flatnonzero(ok & (np.sign(size)*(y-ref) >= .5*abs(size)))
    inside = ok & post & (abs(err) <= min(1., abs(size)*.25))
    hit = triple(inside)
    follow = ok & (t > (t[hit[0]] if len(hit) else 2.))
    return dict(**summarize(use, supported, ok, err, t>=END+.1),
                missing=int((use & ~np.isfinite(y)).sum()), coarse=int(bad.sum()),
                half=int(bool(len(mid))), half_ms=(t[mid[0]]-(START+END)/2)*1e3 if len(mid) else '',
                arrived=int(bool(len(hit))), arrival_ms=(t[hit[0]]-END)*1e3 if len(hit) else '',
                eligible=int(bool(len(triple(follow)))), departed=int(bool(len(triple(follow & ~inside)))),
                terminal=int(inside[use][-3:].all()))


def pair(x, y, grid):
    def sample(stream):
        _, z, curve, clock = stream[:,6:].T
        residual = np.where(abs(z-curve) <= 50., z-curve, np.nan)
        return np.interp(grid, clock, residual, left=np.nan, right=np.nan)

    negative, positive = sample(x),sample(y)
    err = .5*(positive-negative)
    use = (grid >= START) & (grid < SCORE_END)
    ok = use & np.isfinite(err)
    return dict(**summarize(use, use, ok, err, grid>=END+.1),
                negative_valid=int((use & np.isfinite(negative)).sum()),
                positive_valid=int((use & np.isfinite(positive)).sum()))


def group_stats(rows):
    results=[]
    for build in sorted({r['build'] for r in rows},reverse=True):
        data=[r for r in rows if r['build']==build]
        columns=list(data[0])
        summed=[k for k in columns[columns.index('scheduled'):] if not k.endswith('_ms')]
        for key in ('all','split','family','mode','size','route','rate','ref','prior','older','sign'):
            if key!='all' and key not in columns:continue
            for value in sorted({r.get(key,'all')for r in data}):
                sub=[r for r in data if r.get(key,'all')==value]
                g=dict(build=build,group=key,label=value,trials=len(sub))
                for field in summed:g[field]=sum(row[field] for row in sub)
                for name,k,d in [('mae','abs_sum','valid'),('late_mae','late_abs_sum','late'),
                                 ('late_bias','late_signed','late')]:
                    g[name]=g[k]/g[d] if g[d] else ''
                for field in ('arrival_ms','half_ms'):
                    if field not in columns:continue
                    m=[r[field] for r in sub if r[field]!='']
                    g[field+'_median']=np.median(m) if m else ''
                    g[field+'_p90']=np.percentile(m,90) if m else ''
                results.append(g)
                if key=='all':print(g)
    return results


def score(work,out,tag):
    versions = ['dev9'] if tag=='dev9' else ['dev9','dev10']
    plan = read(out/'plan.csv')
    builds = [read(work/v/'build.csv')[0] for v in versions]
    reference = read(work/'dev9/streams.csv')
    assert len(plan)==96 and len(reference)==2016
    assert len({r['upstream']for r in plan})==96
    records = [{k:s[k] for k in s if k!='stream'}for s in reference]
    arms,pairs,edits = [],[],[]
    for v in versions:
        streams=read(work/v/'streams.csv')
        for entry,s in zip(records,streams,strict=True):
            assert all(entry[k]==s[k] for k in s if k!='stream')
            entry[v]=s['stream']
        for row in plan:
            name=row['id']
            with np.load(work/'dev9'/(name+'.npz'))as a, np.load(work/v/(name+'.npz'))as b:
                assert len(a)==len(b)==21
                for mode in PROFILES:
                    dry=a['0.0_'+mode]
                    aux={k:row[k] for k in ('id','family','split','route','rate','ref','prior','older')}
                    aux.update(mode=mode,build=v)
                    for k in ['0.0']+row['sizes'].split():
                        size=float(k)
                        both=[]
                        for sign in ([-1,1] if size else [0]):
                            key=f'{size*sign}_{mode}'
                            x=b[key]
                            old=a[key]
                            np.testing.assert_array_equal(x[:,[0,6,8,9]],old[:,[0,6,8,9]])
                            for j in np.flatnonzero(np.any(x[:,:6]!=old[:,:6],axis=1)):
                                edit=dict(**aux,size=size,sign=sign,i=int(j),ms=x[j,6]*1e3)
                                for i,f in enumerate(('tracked','hz','target','clarity','rms'),start=1):
                                    edit['dev9_'+f]=old[j,i]
                                    edit['dev10_'+f]=x[j,i]
                                edits.append(edit)
                            if size:
                                arms.append(dict(**aux,size=size,sign=sign,**single(x,dry,size*sign)))
                                both.append(x)
                        if size:
                            pairs.append(dict(**aux,size=size,**pair(*both,dry[:,6])))
    assert len(arms)==1728*len(versions) and len(pairs)==864*len(versions)
    summary=group_stats(arms)
    contrast=group_stats(pairs)
    if tag=='dev9':
        save(out/'baseline.csv',summary)
        save(out/'baseline-contrast.csv',contrast)
        save(out/'baseline-streams.csv.gz',records)
    else:
        for fn,both in [('baseline.csv',summary),('baseline-contrast.csv',contrast)]:
            assert read(out/fn)==[{k:str(v)for k,v in z.items()}for z in both if z['build']=='dev9']
        save(out/'summary.csv',summary)
        save(out/'contrast.csv',contrast)
        save(out/'streams.csv.gz',records)
        save(out/'builds.csv',builds)
        save(out/'trials.csv.gz',arms)
        save(out/'pairs.csv.gz',pairs)
        save(out/'changed.csv',edits)


if __name__=='__main__':score(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
