"""Compare aligned positions and separately score a fixed list of v016 gaps."""
from bank import *
import re, collections
from subsets import accepted, supported, trial, events, ids, assess, wave
sources={r['id']:r['sha256'] for r in read(bank/'sources.csv')}
versions=('16','17')
sections=('early','late','end')
def track(r,v,section='whole'):
    return ''.join(r[k+v] for k in sections) if section=='whole' else r[section+v]
def native(k):
    stem=name(*k)
    for old,new in zip(read(ref/(stem+'.csv')),read(out/(stem+'-17.csv')),strict=True):
        assert old['id']==new['id'] and old['first_sample']==new['first_sample'] and old['step_samples']==new['step_samples']
        for s in sections:
            assert len(old[s+'16'])==len(new[s])
            old[s+'17']=new[s]
        yield old
def paired(rows,label,part):
    rs=list(rows)
    result=dict(group=label,period=part,trials=len(rs),clips=ids(rs),files=len({sources[r['id']] for r in rs}))
    for v in versions:
        tt=[track(r,v,part) for r in rs]
        y=''.join(tt)
        for field,code in [('on',r'\+'),('blank','-'),('off','[udUDx]'),('oct','[udUD]')]:
            result[field+v]=len(re.findall(code,y))
        result['stable'+v]=sum('+++' in t for t in tt)
        result['off3_'+v]=sum(bool(re.search('[udUDx]{3}',t)) for t in tt)
        result['oct3_'+v]=sum(bool(re.search('[udUD]{3}',t)) for t in tt)
        result['all_blank'+v]=sum(bool(t) and not t.strip('-') for t in tt)
    changes=[(r,track(r,'16',part),track(r,'17',part))for r in rs if track(r,'16',part)!=track(r,'17',part)]
    for tag,fn in [('gain',lambda a,b:a!='+' and b=='+'),('loss',lambda a,b:a=='+' and b!='+'),('new_off',lambda a,b:a in '-+' and b not in '-+'),('off_to_ok',lambda a,b:a not in '-+' and b=='+')]:
        h=[(r,sum(fn(a,b)for a,b in zip(x,y,strict=True)))for r,x,y in changes]
        result[tag]=sum(n for r,n in h)
        result[tag+'_clips']=len({r['id'] for r,n in h if n})
    result['lost_stable']=sum('+++' in x and '+++' not in y for _,x,y in changes)
    result['new_stable']=sum('+++' not in x and '+++' in y for _,x,y in changes)
    return result
def primary(r):
    return not r['review'] and float(r['available_ms'])>=1000
def bootstrap(rows):
    # Report equal excerpt, equal original file, and equal family estimates.
    byclip=collections.defaultdict(list)
    for r in rows:
        byclip[r['id']].append((r['late17'].count('+')-r['late16'].count('+'))/21*100)
    rng=np.random.default_rng(170016)
    files=sorted({sources[k] for k in byclip})
    indices={k:i for i,k in enumerate(files)}
    fams=sorted({byid[k]['family']for k in byclip})
    q=np.zeros((len(files),len(fams)))
    n=np.zeros_like(q)
    for k,ls in byclip.items():
        assert len(ls)==10
        f=indices[sources[k]]
        g=fams.index(byid[k]['family'])
        q[f,g]+=np.mean(ls)
        n[f,g]+=1
    def estimate(a,b):
        mix=a.sum(axis=1)/b.sum(axis=1)
        x=a.sum(axis=0)/b.sum(axis=0)
        return [a.sum()/b.sum(),mix.mean(),x.mean(),*x]
    point=estimate(q,n)
    def sample():
        ii=rng.integers(len(files),size=len(files))
        return estimate(q[ii],n[ii])
    lo,hi=np.percentile(np.array([sample()for _ in range(2000)]),[2.5,97.5],axis=0)
    write(out/'cluster.csv',[dict(weight=k,delta_pp=round(v,6),p025=round(a,6),p975=round(b,6))for k,v,a,b in zip(['clip','file','family']+fams,point,lo,hi)])
def gapkey(r):return (*trial(r),str(r['start_ms']))
def gaps(lookup,old):
    edges={gapkey(r):r for r in read(ref/'edges.csv') if r['version']=='16'}
    stages={gapkey(r):r['phase']for r in read(ref/'stages.csv')}
    detail=[]
    local=[]
    for q in old:
        e=edges[gapkey(q)]
        row=lookup[trial(q)]
        a,b=float(q['start_ms']),float(q['end_ms'])
        f=int(row['first_sample'])
        step=int(row['step_samples'])
        rate=int(row['rate'])
        start=round((a*rate/1000-f)/step)
        length=int(q['hops'])
        assert track(row,'16')[start:start+length]=='-'*length
        new=track(row,'17')[start:start+length]
        assert len(new)==length
        base={k:q[k] for k in ('id','family','instrument','note','rate','route','mode','start_ms','end_ms')}
        base.update(stage=stages[gapkey(q)],three=int(e['all_three']),disjoint=int(e['all_three'])*int(e['distinct_windows']))
        # This estimate only consumes real samples inside the original gap.
        # For low notes use a longer interval to include at least 11 cycles if available.
        refHz=440*2**((int(byid[q['id']]['midi'])-69)/12)
        span=min(b-a,max(100.0,11000/refHz))
        for i,x in enumerate(new):
            t=1000*(f+(i+start)*step)/rate
            l=max(a,min(t-span/2,b-span))
            t0,t1=round(l,4),round(l+span,4)
            z=assess(row['id'],t0,t1)
            local.append(dict(**base,ms=round(t,3),state=x,from_ms=t0,to_ms=t1,**z))
        long=max([len(x)for x in re.findall('-+',new)]+[0])
        detail.append(dict(**base,hops=length,late_hops=int(q['late_hops']),new=new,match=new.count('+'),blank=new.count('-'),
                           off=len(new.strip())-new.count('+')-new.count('-'),ms16=round(b-a,3),
                           blank_ms17=round(sum(min(step/rate*1000,b-(f+(i+start)*step)*1000/rate)for i,x in enumerate(new)if x=='-'),3),
                           longest17=long))
    write(out/'gap-hops.csv',local)
    write(out/'gaps.csv',detail)
    groups={'all':detail,'three':[d for d in detail if d['three']],'disjoint':[d for d in detail if d['disjoint']]}
    for k in ('family','stage','mode'):
        for v in sorted({r[k]for r in detail}):groups[k+'-'+v]=[d for d in detail if d[k]==v]
    def summary(k,rs):
        return dict(group=k,gaps=len(rs),clips=ids(rs),files=len({sources[d['id']]for d in rs}),trials=len({trial(d)for d in rs}),
                    hops=sum(d['hops']for d in rs),on=sum(d['match']for d in rs),off=sum(d['off']for d in rs),
                    any_gain=ids([d for d in rs if d['match']]),complete=sum(d['hops']==d['match']for d in rs),
                    p90_hops16=np.percentile([d['hops']for d in rs],90),p90_hops17=np.percentile([d['longest17']for d in rs],90),
                    ms16=round(sum(d['ms16']for d in rs),2),blank_ms17=round(sum(d['blank_ms17']for d in rs),2))
    write(out/'gap-groups.csv',[summary(k,v) for k,v in groups.items()])
def main():
    rows=[r for k in matrix for r in native(k)]
    assert len(rows)==32470
    full=[r for r in rows if primary(r)]
    assert len(full)==29840
    lookup={trial(r):r for r in rows}
    groups={'all':rows,'primary':full,'short':[r for r in rows if not primary(r) and not r['review']],
            'review':[r for r in rows if r['review']]}
    for key in ('family','source','mode','rate','route','band'):
        for value in sorted({r[key]for r in full}):groups[key+'-'+value]=[r for r in full if r[key]==value]
    write(out/'paired.csv',[paired(rs,k,s)for k,rs in groups.items()for s in (*sections,'whole')])
    changes=[]
    for r in rows:
        for k in sections:
            if r[k+'16']!=r[k+'17']:
                z={s:r[s]for s in 'id family instrument note review rate route mode'.split()}
                changes.append(dict(**z,period=k,base=r[k+'16'],new=r[k+'17']))
    write(out/'changed.csv',changes)
    bootstrap(full)
    old=[z for z in read(ref/'queue.csv')if z['version']=='16']
    gaps(lookup,old)
    sel=[z for r in full for z in events(r,'17')if accepted(z)]
    new=[z for z in sel if supported(z)]
    write(out/'screen17.csv',sel)
    assert len(old)==300
    fams=sorted({r['family']for r in full})
    screen=[]
    for fam in ['all']+fams:
        z=dict(family=fam,clips=ids([r for r in full if fam=='all' or r['family']==fam]))
        for tag,data in zip(versions,(old,new)):
            a=[d for d in data if fam=='all' or d['family']==fam]
            z['events'+tag]=len(a)
            z['trials'+tag]=len({trial(d)for d in a})
            z['clips'+tag]=ids(a)
            z['hops'+tag]=sum(int(r['hops'])for r in a)
        screen.append(z)
    write(out/'screen-summary.csv',screen)
    print(screen[0])
if __name__=='__main__':main()
