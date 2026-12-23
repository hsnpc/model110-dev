"""Audit source-level overlap separately from transformations and condition counts."""
from timbre import PRIOR,V,Path,sys,save
from freeze import read

def audit(audio,out):
    ids={r['id']:r['sha256']for r in read(audio/'sources.csv')}
    catalog=read(out/'plan.csv')
    main=[PRIOR.parent/'real/streams.csv',PRIOR/'relative/plan.csv',PRIOR/'directions/plan.csv',
          PRIOR/'long-pause/plan.csv',V/'series/plan.csv',V/'boundary/plan.csv']
    other=[PRIOR/t for t in ('plans.csv','plateau/plan.csv','historical/frames.csv.gz','sources/plan.csv',
                            'recorders/plan.csv','crest-hashes.csv.gz','mirrored.csv.gz','reflected-offsets/streams.csv.gz')]
    panels={}
    for file in main+other:
        records=read(file)
        missing={t['id'] for t in records if t['id'] not in ids}
        if missing:assert file==main[0] and len(missing)==36 and all(t.startswith('tone') for t in missing)
        key=str(file.relative_to(PRIOR.parent.parent))
        panels[key]={ids[t['id']]for t in records if t['id'] in ids}
    values=[]
    for row in catalog:
        sha=row['upstream']
        assert ids[row['id']]==sha
        tags={name:int(sha in roster)for name,roster in panels.items()}
        assert not any(list(tags.values())[:len(main)])
        values.append(dict(key=row['key'],id=row['id'],family=row['family'],upstream=sha,reused=max(tags.values()),**tags))
    save(out/'overlap.csv',values)
    print('Source files used elsewhere in transfer',sum(z['reused'] for z in values),'/',len(values))
if __name__=='__main__':audit(*map(Path,sys.argv[1:]))
