"""Pair the full historical shifts, reflected shifts and no-motion controls by source time."""
from pathlib import Path
import sys,gzip,csv,io
from collections import defaultdict
import numpy as np
D=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/v0.1.1-dev6'))
from audit import settle as p,read,key,digest,write

def aligned(pack,path,mode,nominal,drift,src):
    t,clock,move,_,_=pack[path]
    actual=p.rec.as_cents(pack[path+'_'+mode],nominal)
    error=actual-move-drift
    residual=p.c.near_at(clock,np.where(abs(error)<=50,error,np.nan),src)
    want=p.c.near_at(clock,move,src)
    return residual+want,want

def prepare(arm,mirror,path,mode,row):
    ref='fixed' if path=='through'else 'dry'
    nom=float(row['nominal'])
    drift=float(row['drift'])
    sign=np.sign(float(row['amount']))
    t,source,_,_,_=arm[ref]
    assert np.all(abs(t-source)<1e-8)
    np.testing.assert_array_equal(arm[ref+'_'+mode],mirror[ref+'_'+mode])
    a,u=aligned(arm,path,mode,nom,drift,source)
    b,v=aligned(mirror,path,mode,nom,drift,source)
    zero,_=aligned(arm,ref,mode,nom,drift,source)
    contrast=.5*sign*(a-b)
    expected=.5*sign*(u-v)
    bias=.5*(a+b)-zero-.5*(u+v)
    error=contrast-expected
    start,stop=p.CURVES[path][0][-2:]
    k=np.flatnonzero(t<start)[-1]
    # The last segment may start away from zero during a pause or reversal.
    # Compare the signed response with its position just before that segment.
    result={}
    for label,lo,hi in [('early',start,start+.1),('turn',start+.1,start+.240),
                        ('settled',stop+.1,stop+.6),('tail',stop+.45,stop+.6)]:
        window=(t>=lo)&(t<=hi if label in ('settled','tail') else t<hi)
        a0=expected-expected[k] if label in ('early','turn') else expected
        y0=contrast-contrast[k] if label in ('early','turn') else contrast
        residual=y0-a0
        result[label]=dict(window=window,expected=a0,response=y0,error=residual,bias=bias)
    return result

def consume(roots,out,versions,main):
    real=D/'validation/v0.1.1-dev14/real'
    lost={key(r)for r in read(real/'remaining.csv') if r['family']!='Generated'}
    serious={key(r)for r in read(real/'remaining.csv')if r['family']!='Generated' and int(r['unresolved'])}
    assert len(lost)==222 and len(serious)==80
    lookup={v:{key(r):r for r in read(main[v]/'long/inputs.csv')}for v in versions}
    reverse={v:{key(r):r for r in read(roots/v/'inputs.csv')}for v in versions}
    results=[];receipts=[]
    for name in sorted({k[0]for k in reverse['dev13']}):
        captures={}
        for v in versions:
            with np.load(main[v]/'traces'/(name+'.npz'))as f:arm=dict(f)
            with np.load(roots/v/(name+'.npz'))as f:mirror=dict(f)
            captures[v]=(arm,mirror)
        for path in p.CURVES:
            if path in ('dry','fixed'):continue
            for mode in p.MODES:
                u=(name,path,mode)
                tag='priority'if u in serious else 'other_loss' if u in lost else 'rest'
                info={}
                for v in versions:
                    r=lookup[v][u];r2=reverse[v][u]
                    assert r['pcm_sha256']==lookup['dev13'][u]['pcm_sha256']
                    assert float(r['amount'])==-float(r2['amount']) and r['nominal']==r2['nominal']
                    arm,mirror=captures[v]
                    assert digest(arm[path+'_'+mode])==r['stream_sha256']
                    assert digest(mirror[path+'_'+mode])==r2['stream_sha256']
                    info[v]=prepare(arm,mirror,path,mode,r)
                    receipts.append(dict(id=name,path=path,mode=mode,build=v,primary=r['stream_sha256'],mirror=r2['stream_sha256'],pcm=r['pcm_sha256']))
                for phase in info[versions[0]]:
                    group={v:q[phase]for v,q in info.items()}
                    window=group['dev13']['window']
                    good=window&np.logical_and.reduce([np.isfinite(g['error'])for g in group.values()])
                    common=good&np.logical_and.reduce([np.isfinite(g['bias'])for g in group.values()])
                    live=good&(group['dev13']['expected']>=.1)
                    for v,g in group.items():
                        err=abs(g['error'])
                        output=g['response']
                        diff=err-abs(group['dev14']['error'])
                        status=dict(id=name,path=path,mode=mode,amount=r['amount'],family=r['family'],
                                    source_set=tag,window=phase,build=v)
                        status.update(scheduled=window.sum(),paired=good.sum(),eligible=live.sum(),
                                      wrong=sum(live&(output<-.1)),weak=sum(live&(abs(output)<=.1)),right=sum(live&(output>.1)),
                                      supported=sum(window&np.isfinite(err)),absolute=sum(err[good]),
                                      over1=sum(err[good]>1),over5=sum(err[good]>5),
                                      better=sum(diff[good]<-.1),worse=sum(diff[good]>.1), 
                                      with_zero=common.sum(),bias_abs=sum(abs(g['bias'][common])))
                        results.append(status)
    summaries=[]
    for axis in ('all','source_set','family','path','mode','amount','id'):
        groups=defaultdict(list)
        for z in results:
            groups[z['build'],z['window'],z.get(axis,'all')].append(z)
            if axis=='source_set'and z['source_set']!='rest':groups[z['build'],z['window'],'all_loss'].append(z)
        for (v,w,val),batch in groups.items():
            row=dict(build=v,window=w,axis=axis,value=val,n=len(batch))
            for k in list(batch[0])[list(batch[0]).index('scheduled'):]:row[k]=sum(z[k]for z in batch)
            row['mae']=row['absolute']/row['paired'] if row['paired'] else ''
            row['bias_mae']=row['bias_abs']/row['with_zero'] if row['with_zero'] else ''
            summaries.append(row)
    prefix='baseline-' if len(versions)==2 else ''
    write(out,prefix+'cross-summary.csv',summaries)
    for label,rs in [('cross',results),('matched',receipts)]:
        stream=io.StringIO()
        buf=csv.DictWriter(stream,list(rs[0]),lineterminator='\n')
        buf.writeheader()
        buf.writerows(rs)
        (out/(prefix+label+'.csv.gz')).write_bytes(gzip.compress(stream.getvalue().encode(),mtime=0))
    print('Reflected cross-check',len(receipts),'paired streams')
if __name__=='__main__':
    versions=['dev13','dev14']+(['dev15']if len(sys.argv)==6 else [])
    consume(Path(sys.argv[1]),Path(sys.argv[2]),versions,dict(zip(versions,map(Path,sys.argv[3:]),strict=True)))
