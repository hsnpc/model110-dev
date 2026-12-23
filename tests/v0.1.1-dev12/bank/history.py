"""Verify the dev10 and dev11 captures against their frozen inputs, tables and callback hashes."""
import gzip, json, sys
from pathlib import Path
from collections import Counter
from reference import batches, content_hash, REF, read, rings

current=Path(sys.argv[1])
older=REF.parents[1]
if len(sys.argv)!=4:
    raise SystemExit("Pass the dev12 working tree, then dev10 and dev11 capture directories.")
prior={}
for tag,path in zip(['dev10','dev11'],sys.argv[2:],strict=True):
    archive=older/('v0.1.1-'+tag)/'bank'
    history=Path(path)
    info=json.loads((archive/'coverage.json').read_text())
    core=info[tag+'_core']
    assert rings.sha((history/'native/core.a').read_bytes())==core
    assert content_hash(current/'results/inputs.csv.gz')==content_hash(archive/'inputs.csv.gz')==content_hash(REF/'inputs.csv.gz')
    for k,n in [('paired-hashes',9),('control-hashes',16)]:
        original={item['table']:item['dev9'] for item in read(REF/(k+'.csv'))}
        records=list(read(archive/(k+'.csv')))
        assert len(original)==len(records)==n
        for item in records:
            table=history/'results'/item['table']
            assert content_hash(table)==item[tag]==original[item['table']]==item['dev9']
    count=Counter()
    for name,rows in batches(history/'results/runs.csv.gz'):
        data=gzip.decompress((history/'lab/cache'/core/name).read_bytes()).strip().split(b'\n\n')
        for row,raw in zip(rows,data,strict=True):
            assert rings.sha(raw)==row['sha']
            count.update(streams=1,callbacks=raw.count(b'\n'))
    assert count['streams']==69390 and count['callbacks']==4841472
    print(tag,core,dict(count),'Verified 12,988 source buffers, 9 bank tables, 16 control tables and every native stream.',flush=True)
    for key,total,field in [('ocarina',324,'sha'),('muted',864,'mono')]:
        old=list(read(REF/(key+'-streams.csv')))
        new=list(read(archive/(key+'-streams.csv')))
        assert len(old)==len(new)==total
        for a,b in zip(old,new,strict=True):
            assert all(a[k]==b[k] for k in ['pcm','strobe','rate','mode','pad','frames','align'])
            assert a['dev9_'+field]==b['dev9_'+field]==b[tag+'_'+field]
        print(tag,key,total,'Historical input, MONO and strobe recordings match.',flush=True)
