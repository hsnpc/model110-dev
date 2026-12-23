"""Map the prior driver's second slot to the dev11 native archive. Match every key and PCM."""
from import_legacy import Path,sha256,read,save,sys,S,collect,digest

def combine(scratch,out,core):
    ref=collect(S)
    y=collect(scratch)
    builds=[]
    for name in ['builds.csv','crest-builds.csv'] + [v+'/builds.csv' for v in (
        'directions','long-pause','relative','levels','recorders','historical','plateau','sources','reflected-offsets')]:
        rows=read(scratch/name)
        selected=[]
        for q in rows:
            tag=q.get('version',q.get('build',q.get('tag')))
            if tag not in ('dev9','dev10'):continue
            if tag=='dev10':assert q['core']==sha256(core.read_bytes()).hexdigest()
            if tag=='dev9':assert q['core']==read(S/'relative/builds.csv')[0]['core']
            selected.append(tag)
            builds.append(dict(panel=name,subset=q.get('schedule',''),
                           version={'dev9':'dev9','dev10':'dev11'}[tag],core=q['core'],driver=q.get('driver',q.get('player'))))
        assert set(selected)=={'dev9','dev10'},name
        for z in read(S/name):
            tag=z.get('version',z.get('build',z.get('tag')))
            if tag!='dev10':continue
            assert z['core']==read(S/'relative/builds.csv')[1]['core']
            builds.append(dict(panel=name,subset=z.get('schedule',''),version='dev10',
                               core=z['core'],driver=z.get('driver',z.get('player'))))
    save(out/'builds.csv',builds)
    save(out/'prior.csv',read(scratch/'prior.csv'))
    save(out/'paired-effects.csv',read(scratch/'paired-effects.csv'))
    totals=[];traces=[]
    assert ref.keys()==y.keys()
    for label,rows in ref.items():
        same=y[label]
        assert rows.keys()==same.keys()
        assert digest(rows)==next(z['ids_pcm_dev9_dev10']for z in read(scratch/'prior.csv')if z['panel']==label)
        total=dict(panel=label,streams=len(rows),changed_9_10=0,changed_10_11=0)
        for key,(pcm,a,b) in rows.items():
            newpcm,a2,c=same[key]
            assert a==a2 and newpcm==pcm,(label,key)
            total['changed_9_10']+=int(a!=b)
            total['changed_10_11']+=int(b!=c)
            traces.append(dict(panel=label,key='|'.join(key),pcm=pcm,dev9=a,dev10=b,dev11=c))
        totals.append(total)
        print(total)
    save(out/'coverage.csv',totals)
    save(out/'streams.csv.gz',traces)
    for fn in ('relative/summary.csv','relative/contrast.csv','relative/trials.csv.gz','relative/pairs.csv.gz',
               'directions/summary.csv','long-pause/summary.csv','recorders/summary.csv','sources/summary.csv'):
        original=read(S/fn)
        repeat=read(scratch/fn)
        key='build' if 'build' in original[0] else 'version'
        first=[r for r in original if r[key]=='dev9']
        assert first==[r for r in repeat if r[key]=='dev9'],fn
        only_candidate=[dict(r,**{key:'dev11'}) for r in repeat if r[key]=='dev10']
        assert len(first)==len(only_candidate)
        save(out/fn,original+only_candidate)
if __name__=='__main__':combine(*map(Path,sys.argv[1:]))
