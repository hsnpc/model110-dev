"""Restore dev9 from archived deltas. Verify every table against frozen digests."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
REF = DEV/'validation/v0.1.1-dev9/bank'
sys.path.insert(0,str(DEV/'tests/v0.1.1-dev3/bank'))
import baseline
from baseline import OLD, batches, content_hash, ident, read, write
from displacements import score
import rings

CORE = json.loads((REF/'probes/run.json').read_text())['core_sha256']
MAPPING = {r['candidate']:r['baseline'] for r in read(baseline.REF/'control-hashes.csv')}


def check_base(path):
    for row in read(REF/'paired-hashes.csv'):
        assert content_hash(path/row['table']) == row['dev9'], row['table']
    for row in read(REF/'control-hashes.csv'):
        assert content_hash(path.parent/MAPPING[row['table']]) == row['dev9'], row['table']
    print('Verified 9 dev9 bank tables and 16 auxiliary tables.', flush=True)


def write_as(target, original, rows):
    opener = gzip.open if target.suffix == '.gz' else open
    with opener(original, 'rb') as handle:
        term = '\r\n' if handle.readline().endswith(b'\r\n') else '\n'
    with opener(target, 'wt', newline='') as stream:
        w=csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator=term)
        w.writeheader()
        w.writerows(rows)


def restore(a):
    root, pcm = a.root, a.root/'lab/pcm'
    assert rings.sha((a.build/'core.a').read_bytes())==CORE
    assert content_hash(root/'results/inputs.csv.gz')==content_hash(REF/'inputs.csv.gz')
    out=root/'base'
    bank=out/'bank'
    bank.mkdir(exist_ok=True,parents=True)
    paths=[DEV/f'validation/v0.1.1-dev{i}/bank' for i in range(2,10)]
    for path in paths:
        assert not any(read(path/'changed-labels.csv')) and not any(read(path/'changed-arrivals.csv'))
    streams={}
    for i,path in enumerate(paths,2):
        for row in read(path/'changed-streams.csv'):
            streams.setdefault(ident(row),[]).append((row[f'dev{i-1}'],row[f'dev{i}']))
    stream_map={ident(r):r['sha256'] for r in read(DEV/'validation/v018/bank/stream-hashes.csv.gz')}
    runs=list(read(OLD/'bank/runs.csv.gz'))
    assert len(runs)==len(stream_map)==69390
    changed={}
    for r in runs:
        key=ident(r)
        for before,after in streams.pop(key,[]):
            assert r['sha']==before
            r['sha']=after
            r['stream_changed']=int(after!=stream_map[key])
            if key[0]=='native':
                changed[key[1:-1]]=r
    assert not streams
    write_as(bank/'runs.csv.gz',OLD/'bank/runs.csv.gz',runs)
    assert content_hash(bank/'runs.csv.gz')==next(read(REF/'paired-hashes.csv'))['dev9']

    # Recompute each affected late upper-partial run from the dev9 core and input.
    # Let the legacy decay package import its own score helper.
    sys.modules.pop("score",None)
    score.rescreen.start(argparse.Namespace(work=root/'lab',app=a.app,audio=a.audio,out=out))
    late=list(read(OLD/'bank/late-upper.csv'))
    checked={}
    for j,item in enumerate(late):
        key=score.rescreen.key(item)
        if key not in changed:
            continue
        source=changed[key]
        clip,rate,route,mode=key
        assert mode != 'prostrong'
        raw=subprocess.check_output([a.build/'play',rate,mode,pcm/f'{clip}-{rate}-{route}',route]).strip()
        assert rings.sha(raw)==source['sha']
        c=score.b.catalog[clip]
        t,hz=score.clock(raw,int(rate),0,float(c['available_ms']),None)
        revised=list(score.rescreen.runs(source,t,score.b.whole(source),hz,c))
        late[j],=[r for r in revised if r['i']==int(item['i'])]
        checked[key]=source['sha']
    write_as(bank/'late-upper.csv',OLD/'bank/late-upper.csv',late)
    print('Replayed',len(checked),'streams with a late upper run.',flush=True)
    def tick(row):
        return tuple(row[k] for k in ('id','rate','route','mode','ms'))
    for name,digits in [('errors.csv.gz',7),('bass-errors.csv.gz',4)]:
        table=OLD/'bank'/name
        data=list(read(table))
        for i,path in enumerate(paths,2):
            changes={tick(r):r for r in read(path/'guide-changes.csv') if (r['source']=='spectral')==(digits==7)}
            if not changes:
                continue
            values={tick(r):r for r in read(path/'changed.csv') if r['panel']=='native'}
            for r in data:
                key=tick(r)
                if key in changes:
                    entry=changes.pop(key)
                    assert float(r['hz'])==round(float(values[key][f'dev{i-1}_hz']),digits)
                    assert r['error']==entry[f'dev{i-1}_c'] and entry['tick']==r['tick']
                    r.update(error=entry[f'dev{i}_c'],hz=round(float(values[key][f'dev{i}_hz']),digits))
            assert not changes
        write_as(bank/name,table,data)
    for row in read(REF/'paired-hashes.csv'):
        table=bank/row['table']
        if not table.exists():
            table.symlink_to(OLD/'bank'/row['table'])
    deltas={}
    for i,path in enumerate(paths[1:],3):
        for row in read(path/'control-differences.csv'):
            deltas.setdefault(row['table'],[]).append((i,row))
    for name,key in MAPPING.items():
        src,dst=OLD/key,out/key
        dst.parent.mkdir(exist_ok=True,parents=True)
        if name not in deltas:
            dst.symlink_to(src)
        else:
            data=list(read(src))
            for i,r in deltas.pop(name):
                item=data[int(r['row'])]
                assert item[r['column']]==r[f'dev{i-1}']
                item[r['column']]=r[f'dev{i}']
            write_as(dst,src,data)
    assert not deltas
    (out/'controls/probes/run.json').symlink_to(REF/'probes/run.json')
    check_base(bank)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('root','build','app','audio'):
        parser.add_argument('--'+field,required=True,type=lambda s:Path(s).resolve())
    restore(parser.parse_args())
