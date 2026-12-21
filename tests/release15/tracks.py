"""Archive and check pitch trajectories for paired v014 and v015 piano replays."""
import argparse
import gzip
import hashlib
import numpy as np
from pathlib import Path
from piano import HERE, load, dump, measure, profiles, s, meta, key, events

def store_traces(report, dirs):
    folder=report/'raw'
    folder.mkdir(exist_ok=True)
    for version,directory in zip(('14','15'), dirs):
        for p in directory.glob('*.csv'):
            (folder/('v0'+version+'-'+p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),6,mtime=0))

def longest(y, flag):
    best=run=0
    for i,yes in enumerate(flag):
        run=0 if not yes else run+1 if run and s.close(y[i],y[i-1]) else 1
        best=max(best,run)
    return best

def inspect(y,t,i):
    e=events[i]
    a,b,g=map(float,[e['onset_s'],e['next_s'],e['guide_hz']])
    sl=s.region(t,a,min(a+.5,b))
    z=y[sl]
    ok=s.close(z,g)
    old=s.close(z,float(events[i-1]['guide_hz']))&~ok if i else np.zeros_like(ok)
    off=(z>0)&~(ok|old)
    classes=np.full(len(z),'.')
    classes[z<=0]='-'
    classes[ok]='T'
    classes[old]='P'
    for flag,zz in zip(('O','D','H'),([2,.5],[1/k for k in range(3,9)],range(3,9))):
        for ratio in zz:
            classes[(classes=='.')&s.close(z,g*ratio)]=flag
    for k in range(2,min(5,i+1)):
        classes[(classes=='.')&s.close(z,float(events[i-k]['guide_hz']))]='R'
    classes[classes=='.']='?'
    stats={'trace':' '.join(f'{f:.3f}' for f in z),'classes':''.join(classes)}
    sel=(t[sl]-a)*1000
    for label,pos in [('first',0),('last',-1)]:
        stats[label+'_ms']=round(sel[ok][pos],3) if any(ok) else ''
    stats['no_output']=int(not any(z))
    stats['brief']=int(0<s.run(ok)[0]<3)
    stats['prior_return']=int(any(old&np.maximum.accumulate(ok)))
    for name,mask in [('other',off),('prior',old),('divisor',classes=='D'),('octave',classes=='O'),('harmonic',classes=='H')]:
        stats[name+'_max']=longest(z,mask)
    return stats

def run(report,verify):
    refs=load(HERE/'gates/reference_streams.csv')
    streams=load(report/'streams.csv')
    rows=[load(HERE/'piano014.csv.gz'),load(report/'trials.csv.gz')]
    assert len(refs)==len(streams)==36
    assert len(set(key(r) for r in rows[0]))==len(rows[0])==len(rows[1])==7884
    paired=[]
    for j,(a,b) in enumerate(zip(refs,streams)):
        m,pad=a['mode'],int(a['pad'])
        assert (m,a['pad'])==(b['mode'],b['pad'])
        obs=[]
        for v,r in enumerate([a,b]):
            raw=gzip.decompress((report/'raw'/f'v0{14+v}-{m}-{pad}.csv.gz').read_bytes())
            assert hashlib.sha256(raw).hexdigest()==r['sha256']
            x=measure(m,pad,raw)
            assert len(x)==len(events)==219
            for i,z in enumerate(x):
                frozen=rows[v][j*len(x)+i]
                assert all(str(val)==frozen[k] for k,val in z.items()),(m,pad,i,z,frozen)
            y=np.fromiter((float(line.split(b',')[2]) for line in raw.splitlines()[1:]),float)
            obs.append((x,y,s.stamp(meta,'94',pad,y)))
        for i,e in enumerate(events):
            base=obs[0][0][i]
            old,new=[o[0][i] for o in obs]
            group=base['group']
            if group=='C6-C8':group='C6-B6' if int(e['midi'])<96 else 'C7-C8'
            d=dict(mode=m,pad=pad,group=group,seq=base['seq'],note=e['note'],onset_s=e['onset_s'],guide_hz=e['guide_hz'])
            d['delay_ms']=round(new['strict_ms']-old['strict_ms'],3) if old['strict'] and new['strict'] else ''
            for v,(x,y,t) in enumerate(obs):
                stats=inspect(y,t,i)
                for k in ['strict','grace','strict_ms','gap','held','blank','near','other','other_run']:
                    stats[k]=x[i][k]
                d.update({k+'_'+str(v+14):value for k,value in stats.items()})
            paired.append(d)
    summary=[]
    for m in profiles:
        for g in ['C6-B6','C7-C8','C6-C8','c8_louder','c8_weaker','other']:
            p=[r for r in paired if r['mode']==m and (r['group']==g or (g=='C6-C8' and r['group'] in ('C6-B6','C7-C8')))]
            item=dict(mode=m,group=g,trials=len(p))
            for col in ['strict','grace','prior_return','no_output','brief','other_run','other_max','octave_max','divisor_max','harmonic_max','prior_max']:
                threshold=3 if col.endswith('_max') else 1
                x,y=np.array([[r[col+'_14'],r[col+'_15']] for r in p]).T>=threshold
                for title,f in [('14',x),('15',y),('added',y&~x),('lost',x&~y)]:item[col+'_'+title]=int(sum(f))
            diff=np.array([r['delay_ms'] for r in p if r['delay_ms']!=''])
            item['common']=len(diff)
            item['earlier_hop']=int(sum(diff < -23))
            item['later_hop']=int(sum(diff > 23))
            summary.append(item)
    review=[r for r in paired if r['classes_14']!=r['classes_15'] or r['strict_14']!=r['strict_15'] or
            (r['delay_ms']!='' and abs(r['delay_ms'])>23)]
    for name,records in [('paired.csv.gz',paired),('review.csv',review),('run_counts.csv',summary)]:
        if verify:
            assert [{k:str(v) for k,v in r.items()} for r in records]==load(report/name),name
        else:dump(report/name,records)
    print(len(paired),'paired piano windows checked against 72 original streams,',len(review),'for review')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--old',type=Path)
    ap.add_argument('--new',type=Path)
    ap.add_argument('--verify',action='store_true')
    args=ap.parse_args()
    if not args.verify:
        assert args.old and args.new
        store_traces(args.out,[args.old,args.new])
    run(args.out,args.verify)
