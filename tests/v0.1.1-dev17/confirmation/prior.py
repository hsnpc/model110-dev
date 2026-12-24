"""Recheck the 216 interruption streams and the prior 48-file confirmation panel."""
from confirm_inputs import *
import pandas as pd

def interrupts(version):
    roster = {r['id']: r for r in p.sources(AUDIO)}
    prior = read(V16/'controls/harmonica.csv')
    assert len(prior)==216
    results=[]
    cache={}
    for row in prior:
        r=roster[row['id']]
        sr=r['rate']
        pad=round(r['pad_index']*HOP[sr]/9)
        if row['pcm'] not in cache:
            nom,t,_,make=p.c.render_source(AUDIO,catalog[r['id']],r['off'],440,sr)
            side,branch,shape=int(row['side']),int(row['branch']),row['shape']
            onset=int(row['at'])/1000
            u=t-onset
            trajectory=np.interp(t,*p.CURVES['reverse'])*side*r['amount']
            command=branch*10*np.clip(u/.065,0.,1.)
            x,mapped=make(trajectory+command,False)
            if shape=='dip':x=x*(1-.45*np.sin(np.pi*np.clip(u/.130,0,1))**2)
            if shape=='mute':x=x*np.clip((abs(u-.060)-.037)/.010,0,1)
            if shape=='attack':x=x+.8*np.interp(u-.035,t,x,left=0.)*np.clip((u-.015)/.030,0.,1.)
            raw=bytes(4*pad)+x.astype('<f4').tobytes()
            assert sha(raw)==row['pcm']
            cache[row['pcm']]=raw
        buf=replay((CANDIDATE_HOME if version=='17' else WORK/('dev'+version))/'probe',cache[row['pcm']],sr,r['ref'],row['mode'])
        a=parse(buf)
        assert len(a)==int(row['frames'])
        if version=='16':
            assert row['native16']==sha(buf)
        else:
            orig=read(CACHE/'interrupt16.csv')[len(results)]
            assert row['native16']==orig['trace']
            assert orig['aux']==sha(np.delete(a,2,axis=1).tobytes())
        results.append(dict(**{k:v for k,v in row.items() if k not in ('native15','edits')},
                            trace=sha(buf),aux=sha(np.delete(a,2,axis=1).tobytes())))
    write_csv((CACHE if version=='16' else OUT)/('interrupt'+version+'.csv'),results)
    print('interrupts',version,len(results),'changed vs dev16',sum(x['native16']!=x['trace'] for x in results))


def historical():
    sys.path.insert(0,str(T16/'confirmation'))
    assert sha((T16/'confirmation/replay.py').read_bytes())=='b8dba63d396cfba9dde9849971780407d0bbe14fd8828f41c0e365fd7f09fdfe'
    from replay import replay as legacy
    legacy('17',OUT/'prior',FIXED_CACHE/'control-cache')
    for tag in 'jobs cold recordings controls paired fixed synthetic'.split():
        a=pd.read_csv(V16/f'confirmation/{tag}16.csv')
        b=pd.read_csv(OUT/f'prior/{tag}17.csv')
        assert len(a)==len(b) and list(a.columns)==list(b.columns)
        if tag=='jobs':
            assert a[['key','label','pcm','mode','mixed','frames']].equals(b[['key','label','pcm','mode','mixed','frames']])
            assert int(b[['lock','target','strobe']].values.sum())==0
            assert int(b.mixed.sum())==120
            print('prior',len(a),'changed',(a.stream!=b.stream).sum(),'frames',b.frames.sum())
            d=b.copy()
            d['stream16']=a.stream
            d.rename(columns={'stream':'stream17','pitch':'changes_vs15'},inplace=True)
            d.to_csv(OUT/'prior'/'jobs.csv.gz',index=False)
            (OUT/'prior/jobs17.csv').unlink()
        elif tag=='recordings':
            key=['key','id','family','path','mode','amount','guide']
            d=a.merge(b,on=key,suffixes=('16','17'),validate='1:1')
            assert len(d)==len(a)
            d.to_csv(OUT/'prior'/'paired-scores.csv.gz',index=False)
            for version,g in [('16',a),('17',b)]:
                g=g[g.guide=='dev15']
                print(version,g['arrived eligible_after departed over5_run unresolved terminal3 hold valid'.split()].sum().to_dict())


if __name__=='__main__':
    if sys.argv[1]=='prior':
        historical()
    else:
        interrupts(sys.argv[1])
