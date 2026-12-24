"""Analysis only. Compare matched adjacent starts without changing any tracker input."""
from render import p, roster
from audit import rate
from pathlib import Path
import os, csv, gzip, math
from collections import Counter
import numpy as np

kit = Path(os.environ['DEV'])
v = kit/'validation/v0.1.1-dev16'
x = Path(os.environ['X'])
cache = Path(os.environ['PHASECACHE'])
report = Path(os.environ['REPORT3'])
report.mkdir(exist_ok=True, parents=True)


def rows(f):
    with (gzip.open(f,'rt') if f.suffix=='.gz' else f.open()) as stream:
        yield from csv.DictReader(stream)


def key(r):
    return r['id'], r['path'], r['mode'], float(r['amount'])


def at(r):
    return (*key(r), int(r['pad']))


def meta(k):
    return dict(zip(['id','path','mode','amount','pad'],k))


def write(name, data):
    with (report/name).open('w') as file:
        writer=csv.DictWriter(file, list(data[0]), lineterminator='\n')
        writer.writeheader()
        for row in data:
            writer.writerow({k:('' if not math.isfinite(value) else f'{value:.9g}')
                             if isinstance(value,float) else value for k,value in row.items()})


legacy = np.load(kit/'validation/v018/motion/v017/controls.npz')
hist = {at(r):r for r in rows(x/'remaining.csv')}
end = {at(r):r for r in rows(x/'endpoints.csv')}
tail = {key(r):r for r in rows(x/'spread.csv') if r['family']=='Bowed' and r['tail']=='True'}
stages = {(at(r),round(float(r['ms']),6)):r for r in rows(v/'stages.csv.gz')
          if at(r) in hist and r['departure']=='1'}
assert len(hist)==67 and set(hist)==set(end) and len(tail)==72 and len(stages)==201
db2 = {at(r):r for r in rows(v/'phase-13.csv.gz') if r['id'].endswith('piano_mf_db2')
       and r['retained']=='1' and r['eligible_after14']=='0' and r['departed15']=='1'}
assert len(db2)==9 and sum(int(r['unresolved16']) for r in db2.values())==7
wanted = {k[:4] for k in (*hist,*db2)} | set(tail)
wanted |= {(*k[:3],3.) for k in hist if k[0].startswith('orch_tubasus_')}
phase = {at(r):r for r in rows(v/'phase-15.csv.gz') if key(r) in wanted}
assert len(phase)==9*len(wanted)
source = {r['id']:r for r in roster}
starts = np.arange(.125, .576, .025)
states = {4:'support',5:'onset',6:'attack',7:'clamp',8:'note_age',9:'blocked',10:'motion',
          15:'plateau',16:'partial',17:'fallback',18:'stage',25:'lock',26:'phase'}


def read(z, k):
    sid, path, mode, amt, pad = k
    arr = z[f'{path}_{amt:g}_{mode}_{pad}']
    # When a callback bypasses strobe.cpp, its raw stage data is stale.
    arr[arr[:,24]!=1,31:33] = np.nan
    return arr[:,0], arr[:,1], arr[:,2], arr[:,3], arr[:,4], arr[:,5], arr[:,6:]


def first(mask):
    return int(np.argmax(mask)) if mask.any() else None


def categorical(a,b):
    flags=[]
    for n,label in states.items():
        if np.isfinite(a[n]) and np.isfinite(b[n]) and a[n]!=b[n]:
            flags.append(label)
    return '|'.join(flags)


def compare(z,k,other):
    sid,path,mode,amt,pad=k
    stop=p.CURVES[path][0][-1]
    l=(*k[:4],other)
    sample,t,clock,y,step,ref,d=read(z,k)
    q,tt,tc,ty,ts,tr,td=read(z,l)
    src=source[sid]
    drift=src['drift']
    n=min(len(t),len(tt))
    assert np.array_equal(sample[:n],q[:n])
    a,b=phase[k],phase[l]
    delta_ms=(t[0]-tt[0])*1000
    assert 2.5<abs(delta_ms)<2.8
    row=dict(**meta(k),neighbor=other,delay_ms=delta_ms,tail=int(k[:4] in tail),
             historical=int(k in hist),db2=int(k in db2))
    for label,r in [('a',a),('b',b)]:
        for field in ('arrived','eligible_after','unresolved','departed','terminal3','over5_run',
                      'arrival_ms','departure_ms','end_support','endpoint'):
            row[label+'_'+field]=r[field+'16']
    window=(t[:n]>=0)&(tt[:n]>=0)&(t[:n]<=stop+.6)&(tt[:n]<=stop+.6)
    both=window&np.isfinite(d[:n,0])&np.isfinite(td[:n,0])
    t0=first(both)
    row['first_joint_ms']=(t[t0]-stop)*1000 if t0 is not None else np.nan
    row['n_joint']=int(both.sum())
    row['first_asymmetric_ms']=np.nan
    gap=first(window&(np.isfinite(d[:n,0])!=np.isfinite(td[:n,0])))
    if gap is not None:
        row['first_asymmetric_ms']=(t[gap]-stop)*1000
    row.update(first_state_ms=np.nan,first_state='',first_state_after_ms=np.nan,first_after='',
               onset_a_ms=np.nan,onset_b_ms=np.nan,first_gt1_ms=np.nan,delta_at_first=np.nan,
               delta_h1=np.nan,delta_h2=np.nan,delta_h3=np.nan)
    for label,tx,dz in [('a',t,d),('b',tt,td)]:
        hit=first((tx>=0)&(tx<=stop+.6)&(dz[:,5]==1))
        if hit is not None:
            row['onset_'+label+'_ms']=(tx[hit]-stop)*1000
    for j in np.flatnonzero(both):
        flag=categorical(d[j],td[j])
        if flag and not row['first_state']:
            row.update(first_state_ms=(t[j]-stop)*1000, first_state=flag)
        if flag and t[j]>=stop and not row['first_after']:
            row.update(first_state_after_ms=(t[j]-stop)*1000, first_after=flag)
    # Interpolate pitch and independent partial proxies only. Discrete flags stay native.
    mapped=p.rec.interpolate(tc,ty,clock)
    ok=(t>=0)&(t<=stop+.6)&(abs(y-step-drift)<=50)&(abs(mapped-step-drift)<=50)
    row['aligned_n']=int(ok.sum())
    row['aligned_peak']=float(max(abs(y[ok]-mapped[ok]))) if ok.any() else np.nan
    first_jump=first(ok&(abs(y-mapped)>1))
    if first_jump is not None:
        i=first_jump
        row.update(first_gt1_ms=(t[i]-stop)*1000,delta_at_first=y[i]-mapped[i])
        for h,pos in enumerate((27,36,45),1):
            def partial(pitch,trace):
                return np.where(trace[:,pos+3]>1,pitch+trace[:,pos],np.nan)
            row[f'delta_h{h}']=partial(y,d)[i]-p.rec.interpolate(tc,partial(ty,td),clock)[i]
    return row


def decode(pitch,d):
    offset = pitch+d[3]-d[24] if d[18]==1 else np.nan
    return {name:(offset+d[i] if i!=22 or d[25]==1 else np.nan)
            for i,name in enumerate(('raw','limited','median','lock','fused','filtered'),19)}


def timeline(z,k,other):
    sid,path,mode,amt,pad=k
    stop=p.CURVES[path][0][-1]
    s,t,c,y,step,_,d=read(z,k)
    label='fixed' if path=='through' else 'dry'
    ref=p.c.near_at(t,legacy[f'{sid}_{label}_{mode}'],c)
    expected=ref+step
    nb,tt,tc,ty,ts,tr,td=read(z,(*k[:4],other))
    out=[]
    tol=min(1,abs(amt)/4)
    sr=source[sid]['rate']
    for i,frame in enumerate(s):
        anchor=stages.get((k,round((t[i]-stop)*1000,6)))
        if not anchor:
            continue
        a=decode(y[i],d[i])
        for field,val in dict(**a,expected=expected[i],dev16=y[i]).items():
            assert np.isclose(float(anchor[field] or 'nan'),val,rtol=0,atol=1e-7,equal_nan=True),(k,field,val,anchor[field])
        j=int(np.argmin(abs(tc-c[i])))
        b=decode(ty[j],td[j])
        row=dict(**meta(k),neighbor=other,sample=int(frame),ms=(t[i]-stop)*1e3,
                 neighbor_sample=int(nb[j]),source_gap_ms=(tc[j]-c[i])*1000,
                 tolerance=tol,history_expected=expected[i],output=y[i],neighbor_output=ty[j],
                 state_difference=categorical(d[i],td[j]),**a)
        row.update({'neighbor_'+field:val for field,val in b.items()})
        row['h1_gate_four_hops_before']=d[i-4,30] if i>=4 else np.nan
        row['h1_gate_four_hops_after']=d[i+4,30] if i+4<len(d) else np.nan
        for tag,reading,pitch in [('a',d[i],y[i]),('b',td[j],ty[j])]:
            for n,name in states.items():
                row[tag+'_'+name]=reading[n]
            for h,pos in enumerate((27,36,45),1):
                row[f'{tag}_h{h}_level']=reading[pos+3]
                row[f'{tag}_h{h}_pitch']=pitch+reading[pos] if reading[pos+3]>1 else np.nan
                row[f'{tag}_h{h}_nyquist_hz']=sr/2-reading[1]*h
        for lag in (0,24,48,72,96):
            guide=p.rec.interpolate(c,expected,np.array([c[i]-lag/1000]))[0]
            row[f'expect_{lag}']=guide
        row.update(mirror_clip=np.nan,mirror_source_gap_ms=np.nan,mirror_output=np.nan,mirror_lock=np.nan)
        if sid.startswith('orch_tubasus_'):
            _,mt,mc,my,_,_,md=read(z,(sid,path,mode,-amt,pad))
            m=int(np.argmin(abs(mc-c[i])))
            mv=decode(my[m],md[m])
            row.update(mirror_clip=mv['limited']-mv['raw'],mirror_source_gap_ms=(mc[m]-c[i])*1000,
                       mirror_output=my[m],mirror_lock=md[m,25])
        out.append(row)
    assert len(out)==3
    return out

stats=[]
frames=[]
pairs=[]
bowed=[]
verified=[]
for sid in sorted({k[0] for k in wanted}):
    path=cache/f'{sid}.npz'
    with np.load(path) as z:
        for k in sorted(j for j in wanted if j[0]==sid):
            for pad in range(9):
                case = (*k,pad)
                r = phase[case]
                _,t,_,pitch,move,guide,_ = read(z,case)
                flags,_,_ = rate(t,p.CURVES[k[1]][0][-1],move,pitch,guide,source[sid]['drift'],k[3])
                fields = ('arrived','eligible_after','departed','terminal3','hold','over1_run','over5_run')
                assert all(flags[field] == int(r[field+'16']) for field in fields),case
                assert r['stream15'] == r['stream16']
                verified.append(dict(**meta(case),pcm=r['pcm'],stream15=r['stream15'],stream16=r['stream16']))
            for pad in range(8):
                pairs.append(compare(z, (*k,pad), pad+1))
            if k in tail:
                grid=starts+p.CURVES[k[1]][0][-1]
                aligned=[]
                for pad in range(9):
                    _,t,clock,y,m,r,d=read(z, (*k,pad))
                    aligned.append([p.rec.interpolate(t,line,grid) for line in (y,r,m)])
                a=np.asarray(aligned)
                row=dict(**meta(k))
                for field,values in [('output16',a[:,0]),('guide',a[:,1]),('difference16',a[:,0]-a[:,1]-a[:,2])]:
                    row[field]=np.sqrt(values.var(axis=0).mean())
                    assert np.isclose(row[field],float(tail[k][field]),atol=1e-6)
                delta=np.abs(np.diff(a[:,0],axis=0))
                i,j=np.unravel_index(delta.argmax(),delta.shape)
                row.update(max_adjacent=delta[i,j],max_adjacent_ms=starts[j]*1e3,
                           lower_pad=i,guide_delta=abs(a[i,1,j]-a[i+1,1,j]),
                           residual_delta=abs((a[i,0,j]-a[i,1,j]-a[i,2,j])-
                                              (a[i+1,0,j]-a[i+1,1,j]-a[i+1,2,j])))
                bowed.append(row)
            for now in sorted(u for u in hist if u[:4]==k):
                pad=now[-1]
                other=pad+1 if pad<8 else 7
                nxt=(*k,other)
                f=timeline(z,now,other)
                frames.extend(f)
                row=compare(z,now,other)
                row.update(family=hist[now]['family'],endpoint=hist[now]['end_type'],
                           common=int(end[now]['common']),consistent=int(end[now]['consistent']))
                row['historical_arrival_ms']=hist[now]['arrival_ms16']
                row['historical_departure_ms']=hist[now]['departure_ms16']
                row['historical_end_error']=hist[now]['endpoint16']
                for field in ('raw','limited','median','lock','fused','filtered'):
                    e=[abs(r[field]-r['history_expected']) for r in f]
                    row[field+'_supported']=sum(np.isfinite(e))
                    row[field+'_hits']=sum(j<=f[0]['tolerance'] for j in e)
                    row[field+'_mae']=float(np.mean(e))
                for field in ('raw','fused'):
                    for lag in (0,24,48,72,96):
                        er=[abs(r[field]-r[f'expect_{lag}']) for r in f]
                        row[f'{field}_mae_{lag}']=float(np.mean(er))
                row.update(clip_n=sum(abs(r['limited']-r['raw'])>1e-7 for r in f),
                           mirror_clip_n=sum(abs(r['mirror_clip'])>1e-7 for r in f),
                           mirror_supported=sum(math.isfinite(r['mirror_clip']) for r in f),
                           mirror_5=int(phase[(*k[:3],-k[3],pad)]['over5_run16']) if sid.startswith('orch_tubasus_') else '',
                           plateau_n=sum(r['a_plateau']==1 for r in f),
                           partial_n=sum(r['a_partial']==1 for r in f),
                           phase_n=sum(r['a_phase']==1 for r in f))
                stats.append(row)
assert len(stats)==67 and len(frames)==201 and len(bowed)==72 and len(pairs)==8*len(wanted)
assert len(verified)==1323
write('verified.csv',verified)
write('historical.csv',stats)
write('timeline.csv',frames)
write('neighbors.csv',pairs)
if bowed:
    write('bowed.csv',bowed)
write('db2.csv',[dict(**meta(k),**{label:r[label] for label in ('retained','eligible_after14','departed15','departed16','unresolved16','stream15','stream16')}) for k,r in db2.items()])
print('Cases',len(stats),'frames',len(frames),'adjacent pairs',len(pairs),'bowed conditions',len(bowed))
