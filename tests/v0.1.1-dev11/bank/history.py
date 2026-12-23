"""Recheck historical digests, including every archived block when available."""
import sys
import json
import gzip
from pathlib import Path
from collections import Counter

tests = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(tests/'v0.1.1-dev10/bank'))
from reference import batches, content_hash, REF, ident, read, rings

archive = REF.parents[1]/'v0.1.1-dev10/bank'
info = json.loads((archive/'coverage.json').read_text())
current = Path(sys.argv[1])
assert content_hash(current/'results/inputs.csv.gz') == content_hash(archive/'inputs.csv.gz') == content_hash(REF/'inputs.csv.gz')
print('12,988 source buffers agree with both historical manifests.', flush=True)
for k in ['paired-hashes','control-hashes']:
    records = list(read(archive/(k+'.csv')))
    assert len(records) == (9 if k=='paired-hashes' else 16)
    assert all(item['dev10']==item['dev9'] for item in records)
    original = {item['table']: item['dev9'] for item in read(REF/(k+'.csv'))}
    assert original == {item['table']: item['dev9'] for item in records}
    print(f'Confirmed {len(records)} {k} records in both archives.',flush=True)
for tag, path in zip(['dev9','dev10'],sys.argv[2:]):
    history = Path(path)
    core = info[tag+'_core']
    assert rings.sha((history/'native/core.a').read_bytes()) == core
    for k in ['paired-hashes','control-hashes']:
        for item in read(archive/(k+'.csv')):
            table = history/'results'/item['table']
            assert content_hash(table)==item[tag],(tag,table.name)
    count = Counter()
    for name, rows in batches(history/'results/runs.csv.gz'):
        data = gzip.decompress((history/'lab/cache'/core/name).read_bytes()).strip().split(b'\n\n')
        for row, raw in zip(rows,data,strict=True):
            assert rings.sha(raw)==row['sha']
            count.update(streams=1,callbacks=raw.count(b'\n'))
    assert count['streams']==69390 and count['callbacks']==4841472
    print(tag,core,dict(count),'All archived native outputs match.',flush=True)
for key, total, field in [('ocarina',324,'sha'),('muted',864,'mono')]:
    old = list(read(REF/(key+'-streams.csv')))
    new = list(read(archive/(key+'-streams.csv')))
    assert len(old)==len(new)==total
    for a,b in zip(old,new):
        assert all(a[k]==b[k] for k in ['pcm','strobe','rate','mode','pad','frames','align'])
        assert a['dev9_'+field]==b['dev9_'+field]==b['dev10_'+field]
    print(key,total,'Historical input, MONO and strobe recordings match.')
