"""Verify each archived dev11 and dev12 replay, including every native callback digest."""
import gzip, json, sys
from pathlib import Path
from collections import Counter
from reference import batches, content_hash, REF, read, rings, ident, write

def compare(current, earlier, previous):
    earlier_arch = REF.parents[1] / 'v0.1.1-dev11/bank'
    previous_arch = REF.parents[1] / 'v0.1.1-dev12/bank'
    base={}
    for tag, folder, path in [('dev11',earlier_arch,earlier),('dev12',previous_arch,previous)]:
        coverage=json.loads((folder/'coverage.json').read_text())
        core=coverage[tag+'_core']
        assert rings.sha((path/'native/core.a').read_bytes())==core
        assert content_hash(current/'results/inputs.csv.gz') == content_hash(folder/'inputs.csv.gz') == content_hash(REF/'inputs.csv.gz')
        for panel,n in [('paired-hashes',9),('control-hashes',16)]:
            original = {r['table']:r['dev9'] for r in read(REF/(panel+'.csv'))}
            archived = list(read(folder/(panel+'.csv')))
            assert len(original)==len(archived)==n
            for r in archived:
                table=path/'results'/r['table']
                assert content_hash(table)==r[tag]
                assert r['dev9']==original[r['table']]
                if tag=='dev11':assert r[tag]==r['dev9']
        count=Counter()
        for name,rows in batches(path/'results/runs.csv.gz'):
            data=gzip.decompress((path/'lab/cache'/core/name).read_bytes()).strip().split(b'\n\n')
            for row,block in zip(rows,data,strict=True):
                assert rings.sha(block)==row['sha']
                count.update(streams=1,callbacks=block.count(b'\n'))
                if tag=='dev11':
                    base[ident(row)]=(row['sha'],row['first_ms'],row['early'],row['late'],row['end'])
                else:
                    old,*labels=base.pop(ident(row))
                    count.update(changed=int(old!=row['sha']))
                    assert labels==[row[k] for k in ('first_ms','early','late','end')]
        assert count['streams']==69390 and count['callbacks']==4841472
        if tag=='dev12':assert count['changed']==17 and not base
        print(tag,core,dict(count),'All input digests, 9 primary tables, 16 control tables and every native stream verified.',flush=True)
        for key,total,field in [('ocarina',324,'sha'),('muted',864,'mono')]:
            old=list(read(REF/(key+'-streams.csv')))
            new=list(read(folder/(key+'-streams.csv')))
            assert len(old)==len(new)==total
            for a,b in zip(old,new,strict=True):
                assert all(a[k]==b[k] for k in ['pcm','strobe','rate','mode','pad','frames','align'])
                assert a['dev9_'+field]==b['dev9_'+field]
            print(tag,key,total,'Input and strobe hashes verified. Changes in MONO against dev9',sum(v['dev9_'+field]!=v[tag+'_'+field] for v in new),flush=True)

if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
