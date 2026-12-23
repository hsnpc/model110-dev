"""Natural note direction on independent, same-source 100 ms spectral intervals."""
import gzip
from collections import Counter, defaultdict
from pathlib import Path
from math import log2
import sys
from reference import REF,batches,read,write,rings,ident

def guides(root):
    tracks=defaultdict(dict)
    for row in read(root/'results/spectral.csv.gz'):
        if row['eligible']=='1':
            tracks[row['id']][int(row['ms'])]=tuple(float(row[k])for k in ['short_hz','long_hz','guide'])
    grouped=defaultdict(list)
    for name,source in tracks.items():
        for m,(sa,la,ha) in source.items():
            if m+100 not in source:continue
            sb,lb,hb=source[m+100]
            s,l=1200*log2(sb/sa),1200*log2(lb/la)
            if max(abs(s),abs(l))<=.25:
                kind='still'
            elif s*l>0 and min(abs(s),abs(l))>=1:
                kind='up' if s>0 else 'down'
            else:continue
            grouped[name].append((m,m+100,ha,hb,1200*log2(hb/ha),kind))
    return grouped

def editmap(folder,tag):
    result=defaultdict(dict)
    for r in read(folder/'changed.csv'):
        result[ident(r)][int(r['sample'])]=float(r['dev9_hz']),float(r[tag+'_hz'])
    return result

def run(root,baseline=None):
    source=guides(root)
    folder=root/'compact'
    prior=REF.parents[1]/'v0.1.1-dev12/bank'
    ed12=editmap(prior,'dev12')
    ed13=ed12 if baseline else editmap(folder,'dev13')
    core=rings.sha((root/'native/core.a').read_bytes())
    stats=defaultdict(Counter)
    detail=[]
    for name,rows in batches(root/'results/runs.csv.gz'):
        cache=root/'lab/cache'/core/name
        raw=gzip.decompress(cache.read_bytes()).strip().split(b'\n\n')
        for row,block in zip(rows,raw,strict=True):
            assert rings.sha(block)==row['sha']
            marks=source[row['id']]
            if not marks:continue
            pcm=int(row['pad'])
            sr=int(row['rate'])
            hop=1050 if sr==44100 else 1144
            key=ident(row)
            e12,e13=ed12.get(key,{}),ed13.get(key,{})
            frames={int(line[0]):(line[1],line[2],line[3]) for line in (x.split(b',') for x in block.splitlines()[1:])}
            for delay in (0,1.5):
                values={}
                for t in {t for e in marks for t in e[:2]}:
                    desired=pcm+sr//2+sr*t//1000+round(hop*delay)
                    k=((desired+(hop-1)//2)//hop)*hop
                    if k not in frames or frames[k][0]!=b'1':continue
                    measured=float(frames[k][1])
                    old,new=e13.get(k,(measured,measured))
                    assert new==measured
                    same,mid=e12.get(k,(old,old))
                    assert same==old
                    values[t]=(frames[k][2],old,mid,new)
                for a,b,left,right,motion,kind in marks:
                    c=stats[row['family'],delay,kind]
                    c['scheduled']+=1
                    if a not in values or b not in values:
                        c['unavailable']+=1
                        continue
                    if values[a][0]!=values[b][0]:
                        c['target_switch']+=1
                        continue
                    if any(abs(1200*log2(f/reference))>50 for t,reference in [(a,left),(b,right)] for f in values[t][1:]):
                        c['off_note']+=1
                        continue
                    c['valid']+=1
                    obs=[]
                    for j,tag in enumerate(['dev11','dev12','dev13'],1):
                        d=1200*log2(values[b][j]/values[a][j])
                        obs.append(d)
                        c[tag+'_sum']+=abs(d-motion)
                        c[tag+'_wrong']+=int((d>.25 and kind=='down') or (d<-.25 and kind=='up'))
                        c[tag+'_flat']+=int(abs(d)<=.25)
                        c[tag+'_over1']+=int(abs(d-motion)>1.)
                    if len(set(obs))>1:
                        c['changes']+=1
                        detail.append(dict(zip(rings.KEY,key))|dict(family=row['family'],note=row['note'],start_ms=a,lag_hops=delay,
                                    kind=kind,reference=motion,dev11=obs[0],dev12=obs[1],dev13=obs[2]))
    total=defaultdict(Counter)
    for (fam,lag,kind),values in stats.items():
        total['all',lag,kind].update(values)
    result=[]
    for (family,lag,kind),c in sorted((stats|total).items()):
        assert c['scheduled']==sum(c[k] for k in ('unavailable','target_switch','off_note','valid'))
        item=dict(family=family,lag_hops=lag,direction=kind)
        for k in ('scheduled','unavailable','target_switch','off_note','valid','changes'):
            item[k]=c[k]
        for v in ('dev11','dev12','dev13'):
            item[v+'_mae']=c[v+'_sum']/c['valid'] if c['valid'] else ''
            for metric in ('_wrong','_flat','_over1'):
                item[v+metric]=c[v+metric]
        result.append(item)
        if family=='all':
            print('Direction',item,flush=True)
    assert len(result)==54
    if baseline:
        fields=[k for k in result[0] if not k.startswith('dev13') and k!='changes']
        write(baseline,[{k:r[k] for k in fields} for r in result])
        return
    if (root/'direction-baseline.csv').exists():
        for old,new in zip(read(root/'direction-baseline.csv'),result,strict=True):
            assert all(old[k]==str(new[k]) for k in old if k not in ('valid','off_note') and not k.startswith('dev'))
            if old['valid']==str(new['valid']):
                assert all(old[k]==str(new[k]) for k in old)
        (folder/'direction-baseline.csv').write_bytes((root/'direction-baseline.csv').read_bytes())
    write(folder/'direction.csv',result)
    columns=[*rings.KEY,'family','note','start_ms','lag_hops','kind','reference','dev11','dev12','dev13']
    write(folder/'direction-changes.csv',detail,columns)

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
