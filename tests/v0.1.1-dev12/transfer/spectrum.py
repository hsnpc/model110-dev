"""Compare repeated-turn measurements to a separate offline reference on the input recording."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"v0.1.1-dev11/transfer"))
from boundary import s, read, save, Path, sys, np, PROFILES
import gzip

def pitch(x,grid):
    out=np.full(len(x),np.nan)
    valid=x[:,1]==1
    out[valid]=1200*np.log2(x[valid,2]/grid)
    return out

def score(work,out,audio):
    versions=('dev10','dev11','dev12')
    trials=read(out/'plan.csv')
    ids=set(row['id']for row in trials)
    cat={r['id']:r for r in read(audio/'catalog.csv') if r['id'] in ids}
    refs={}
    table=[]
    for row in s.sources(audio):
        name=row['id']
        if name not in ids:continue
        s.c.END=next(float(q['end']) for q in trials if q['id']==name)
        _,_,nominal,_,_,_,_,_,ts,values=next(s.prepare(audio,cat[name],row))
        assert int(cat[name]['onset_clip_sample'])/int(cat[name]['sr'])==s.rec.LEAD
        assert all(float(q['grid'])==nominal for q in trials if q['id']==name)
        refs[name]=ts,values
        for t,offset in zip(ts,values):
            table.append(dict(id=name,time_s=t,cents=offset if np.isfinite(offset) else ''))
    save(out/'reference.csv',table)
    scores=[]
    for i,r in enumerate(trials):
        data={}
        for v in versions:
            with np.load(work/v/(str(i)+'.npz')) as f:data[v]=dict(f)
        for mode in PROFILES:
            x=data['dev10'][mode]
            ms=1000*(x[:,30]-float(r['event']))
            before=x[:,30]<float(r['end'])-.016
            estimate=s.rec.interpolate(*refs[r['id']],x[:,31])
            shared=before&(abs(estimate)<=50)
            errors={}
            for v in versions:
                y=pitch(data[v][mode],float(r['grid']))-x[:,32]
                shared &= abs(y)<=50
                errors[v]=y-estimate
            for phase,axis in [('early',(ms>=0)&(ms<100)),('late',(ms>=100)&(ms<240)),('both',(ms>=0)&(ms<240))]:
                common=axis&shared
                attrs={k:r[k]for k in ('id','delay','align','sign','ref')}
                group='control' if r['sign']=='0' else 'moving'
                item=dict(**attrs,mode=mode,phase=phase,arm=group,n=sum(axis&before),
                          reference=sum(axis&before&(abs(estimate)<=50)),valid=sum(common))
                for v,e in errors.items():
                    item[v+'_sum']=sum(abs(e[common]))
                    item[v+'_above5']=sum(abs(e[common])>5)
                for v in versions[:2]:
                    d=abs(errors['dev12'])-abs(errors[v])
                    item[v+'_better01']=sum(common&(d<-.1))
                    item[v+'_worse01']=sum(common&(d>.1))
                scores.append(item)
    detail=out/'spectrum.csv'
    save(detail,scores)
    (out/'spectrum.csv.gz').write_bytes(gzip.compress(detail.read_bytes(),mtime=0))
    detail.unlink()
    summary=[]
    labels=sorted(set((x['id'],x['arm'],x['phase'])for x in scores))
    for name,arm,phase in labels:
        rows=[r for r in scores if r['id']==name and r['arm']==arm and r['phase']==phase]
        for delay in ['all']+sorted(set(x['delay']for x in rows)):
            group=[r for r in rows if r['delay']==delay or delay=='all']
            row=dict(id=name,arm=arm,phase=phase,delay=delay,trials=len(group))
            fields=list(group[0])
            for key in fields[fields.index('n'):]:row[key]=sum(x[key]for x in group)
            for v in versions:row[v+'_mae']=row[v+'_sum']/row['valid'] if row['valid'] else ''
            summary.append(row)
    save(out/'spectrum-summary.csv',summary)

if __name__=='__main__': score(*map(Path,sys.argv[1:]))
