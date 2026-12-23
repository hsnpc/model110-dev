"""Replay bookend controls, matched signed turns and raw component bounds separately."""
from collections import defaultdict
from pathlib import Path
from statistics import mean
import sys
from legacy import ROOT, read, save

def score(out, arms):
    ref = read(out/'dev11.csv')
    held=out.name=='held'
    assert len(ref)==(312 if held else 400)
    summaries, contrasts, directional = [], [], []
    for arm in arms:
        trials = read(out/(arm+'.csv'))
        old = [q for q in trials if q['mirror']=='0' and q['shape']!='upper']
        assert len(old)==(108 if held else 136)
        if not held and arm in ('dev11','dev12'):
            saved = read(ROOT/'validation/v0.1.1-dev12/safety/turns'/(arm+'.csv'))
            assert all({key:a[key] for key in b}==b for a,b in zip(old,saved,strict=True))
        by_key=defaultdict(list)
        for row in read(out/(arm+'-frames.csv')):
            by_key[row['index'],row['mirror'],row['shape'],float(row['amount'])].append(row)
        assert len(by_key)==len(ref)
        for a,b in zip(trials,ref,strict=True):
            assert all(a[k]==b[k]for k in ('index','mirror','shape','amount','pcm','n','start'))
            assert len(by_key[a['index'],a['mirror'],a['shape'],float(a['amount'])])==int(a['n'])
        for mirror in ('0','1'):
            for shape in ('fixed','all','one','upper'):
                which=[i for i,r in enumerate(trials) if r['mirror']==mirror and r['shape']==shape]
                z=dict(arm=arm,mirror=mirror,shape=shape,runs=len(which))
                for name in ('sha','labels'):
                    for tag in arms[:2]:
                        other=read(out/(tag+'.csv'))
                        z[name+'_vs_'+tag]=sum(trials[i][name]!=other[i][name] for i in which)
                for field in list(ref[0])[list(ref[0]).index('n'):]:
                    z[field]=sum(int(trials[i][field]) for i in which)
                summaries.append(z)
                if shape=='fixed':continue
                for lo,hi in ((0,100),(100,240),(240,450),(450,1000)):
                    signed,errors,bias=[],[],[]
                    by_dir={'up':[], 'down':[]}
                    requested=0
                    for i in which:
                        r=trials[i]
                        x=float(r['amount'])
                        if x<=0:continue
                        rows=[by_key[r['index'],mirror,sh,amt]for sh,amt in ((shape,x),(shape,-x),('fixed',0.))]
                        for up,dn,dry in zip(*rows,strict=True):
                            assert up['time']==dn['time']==dry['time']
                            t=float(up['time'])*1000.
                            if not lo<=t<hi:continue
                            requested+=1
                            for key,line in [('up',up),('down',dn)]:
                                if not line['pitch']: continue
                                p=float(line['pitch'])
                                by_dir[key].append((max(0.,float(line['lo'])-p),max(0.,p-float(line['hi']))))
                            if not (up['pitch'] and dn['pitch']):continue
                            u,d=float(up['pitch']),float(dn['pitch'])
                            signed.append((u-d)/2)
                            errors.append(abs(signed[-1]-min(1.,t/75.)*x))
                            if dry['pitch']:bias.append(abs(.5*(u+d)-float(dry['pitch'])))
                    key=dict(arm=arm,mirror=mirror,shape=shape,start_ms=lo,stop_ms=hi,requested=requested)
                    contrasts.append(dict(**key,matched=len(signed),negative=sum(x<0 for x in signed),
                        opposite01=sum(x<-.1 for x in signed),mean_response=mean(signed)if signed else '',
                        mae=mean(errors)if errors and shape=='all'else '',bias_n=len(bias),abs_bias=mean(bias)if bias else ''))
                    for direction,vals in by_dir.items():
                        directional.append(dict(**key,direction=direction,tracked=len(vals),below1=sum(l>1 for l,h in vals),
                            above1=sum(h>1 for l,h in vals),outside5=sum(l+h>5 for l,h in vals),peak=max((l+h for l,h in vals),default='')))
    for name,records in [('summary',summaries),('contrast',contrasts),('bounds',directional)]:
        save(out/(name+'.csv'),records)
    for r in summaries:print(*r.values())
    for r in contrasts:
        if r['shape']=='all'and r['start_ms']<450:print(*r.values())

if __name__=='__main__':score(Path(sys.argv[1]),sys.argv[2:])
