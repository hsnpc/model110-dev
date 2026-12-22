"""Recheck streams after tightening entry or modifying active corrections only."""
import argparse
from collections import defaultdict
import hashlib
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from long import digest, read, ROOT, BASE, settle
from score import DEV1, FROZEN, save

hashfile = settle.rec.digest


def paired(before, stage, attr, keys):
    assert len(before) == len(stage)
    selected = set()
    for a, b in zip(before, stage, strict=True):
        row = tuple(a[k] for k in keys)
        assert row == tuple(b[k] for k in keys)
        if a[attr] != b[attr]:
            selected.add(row)
    return selected


def long_recheck(a):
    p = settle
    p.c.END = p.END
    src = a.stage/'long'
    data = a.work/'long'
    data.mkdir(exist_ok=True, parents=True)
    scratch = a.work/'traces'
    scratch.mkdir(exist_ok=True, parents=True)
    identity = json.loads((src/'identity.json').read_text())
    assert identity['core'] == a.anchor
    raw = read(src/'inputs.csv')
    archive = read(BASE/'inputs.csv')
    keys = ('id','mode','path','pcm_sha256')
    chosen = paired(archive, raw, 'stream_sha256', keys)
    assert len(raw) == 2772
    groups = defaultdict(list)
    for row in raw:
        groups[row['id']].append(row)
    catalog = {r['id']:r for r in read(a.audio/'catalog.csv')}
    roster = p.sources(a.audio) + p.synthetic()
    audit = []
    with tempfile.TemporaryDirectory() as tmp:
        exe = p.c.driver(a.app,a.core,Path(tmp))
        for item in roster:
            uid = item['id']
            entries = groups[uid]
            source = a.stage/'traces'/(uid+'.npz')
            dest = scratch/source.name
            if not any(k[0] == uid for k in chosen):
                shutil.copyfile(source, dest)
                continue
            with np.load(source,allow_pickle=False) as file:
                signals = dict(file)
            for path,pcm,*tail in p.prepare(a.audio,catalog.get(uid),item):
                for r in (q for q in entries if q['path'] == path):
                    key = tuple(r[k] for k in keys)
                    if key not in chosen:
                        continue
                    mode = r['mode']
                    assert hashlib.sha256(pcm.tobytes()).hexdigest() == key[3]
                    out = subprocess.check_output([exe,str(item['rate']),str(item['ref']),mode,'mic'],
                                                 input=pcm.tobytes())
                    stream = np.loadtxt(io.BytesIO(out), delimiter=',')
                    first = signals[path+'_'+mode]
                    assert digest(first) == r['stream_sha256']
                    # Only published pitch may differ. Check target, voicing and all rings.
                    np.testing.assert_array_equal(np.delete(stream,2,axis=1), np.delete(first,2,axis=1))
                    name = hashlib.sha256(out).hexdigest()
                    assert name == digest(stream)
                    audit.append(dict(id=uid,mode=mode,path=path,pcm_sha256=key[3],anchor=r['stream_sha256'],
                                      candidate=name,changed_hops=int(sum(first[:,2] != stream[:,2]))))
                    r['stream_sha256'] = name
                    signals[path+'_'+mode] = stream
            np.savez_compressed(dest,**signals)
        candidate_exe = hashfile(exe)
    assert len(audit) == len(chosen)
    assert len(groups) == len(roster)
    if audit:
        p.rec.csv_write(a.work/'long-follow.csv',audit)
    p.rec.csv_write(data/'inputs.csv',raw)
    shutil.copyfile(src/'panel.csv',data/'panel.csv')
    metadata = dict(stage=identity,core=hashfile(a.core),driver=candidate_exe,
                    fresh=len(audit),shared=len(raw)-len(audit),method='narrower-or-identical-activation')
    (data/'identity.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print('Long revision replayed', len(audit),'retained',len(raw)-len(audit))
    return counts(a,'long',len(raw),len(audit))


def counts(a,name,all_count,fresh):
    assert hashfile(a.core)==a.digest
    return dict(panel=name,streams=all_count,fresh=fresh,shared=all_count-fresh,
                anchor=a.anchor,core=a.digest)


def travel_recheck(a):
    directory = a.work/'observed/travel'
    subprocess.run([sys.executable,Path(__file__).with_name('travel.py'),'--app',a.app,'--audio',a.audio,
                    '--core',a.core,'--work',a.work/'travel','--out',directory,
                    '--controls',FROZEN/'travel-reference.npz','--refresh',a.stage,'--anchor',a.anchor],
                   check=True)
    report = directory/'travel-follow.csv'
    count = len(read(report)) if report.exists() else 0
    if report.exists():
        shutil.copyfile(report,a.work/report.name)
    return counts(a,'travel',2688,count)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('stage','work','app','core','audio'):
        cli.add_argument('--'+arg,type=Path,required=True)
    cli.add_argument('--anchor',required=True)
    sections = {'long':long_recheck,'travel':travel_recheck,'field':field_recheck,
                'beat-holdout':beat_holdout_recheck,'sweep':sweep_recheck,
                'synthetic':synthetic_recheck,'shapes':shapes_recheck}
    cli.add_argument('sections',nargs='+',choices=list(sections))
    a = cli.parse_args()
    if a.stage.resolve() == a.work.resolve():
        raise ValueError('Use a separate work directory.')
    subprocess.run([sys.executable,Path(__file__).resolve().parents[1]/'verify_scope.py',a.app],check=True)
    a.digest = hashfile(a.core)
    if a.anchor!='eb23ad7c176b2d5cf7119a6e567e98c7955b9cb7578b0b0408a5f9b8e80955a6' or a.digest!='b8b73a0d998ad886c6f934d79fffa2a633d741b75f8d1d57a7c2d3232aac9bf6':
        raise ValueError('Historical reproduction requires both frozen archive hashes. Use replay.sh otherwise.')
    a.work.mkdir(exist_ok=True,parents=True)
    for panel in a.sections:
        counts_row = sections[panel](a)
        save(a.work/(panel+'-provenance.csv'),[counts_row])


def grouped_frames(path):
    streams = defaultdict(list)
    with gzip.open(path,'rb') as f:
        header = next(f)
        for row in f:
            streams[row.split(b',')[0]].append(row)
    return header,streams


def synthetic_recheck(a):
    src = a.stage/'observed/controls/synthetic'
    old = DEV1/'controls/synthetic'
    dst = a.work/'observed/controls/synthetic'
    meta = json.loads((src/'run.json').read_text())
    assert meta['core_sha256']==a.anchor
    header,before = grouped_frames(old/'frames.csv.gz')
    new_header,after = grouped_frames(src/'frames.csv.gz')
    assert header==new_header and before.keys()==after.keys() and len(after)==546
    changed = [uid for uid in before if before[uid]!=after[uid]]
    source = ROOT/'tests/motion9/synthetic'
    with tempfile.TemporaryDirectory() as td:
        scratch=Path(td)
        ids = scratch/'selected.txt'
        ids.write_bytes(b'\n'.join(changed)+b'\n')
        assert changed
        subprocess.run([sys.executable,source/'run.py','--app-root',a.app,'--core-lib',a.core,
                        '--out',scratch,'--ids',ids],check=True)
        h,refs = grouped_frames(scratch/'frames.csv.gz')
        assert header==h and set(refs)==set(changed)
        audit=[]
        for uid,rows in refs.items():
            for p,q in zip(after[uid],rows,strict=True):
                x,y = p.split(b','),q.split(b',')
                assert x[:3]+x[4:]==y[:3]+y[4:]
            raw = lambda stream: hashlib.sha256(b''.join(stream)).hexdigest()
            audit.append(dict(id=uid.decode(),anchor=raw(after[uid]),candidate=raw(rows)))
            after[uid]=rows
        save(a.work/'synthetic-follow.csv',audit)
        cur=json.loads((scratch/'run.json').read_text())
    dst.mkdir(exist_ok=True,parents=True)
    with gzip.open(dst/'frames.csv.gz','wb') as sink:
        sink.write(header)
        for rows in after.values():
            sink.writelines(rows)
    shutil.copyfile(src/'plan.csv',dst/'plan.csv')
    (dst/'run.json').write_text(json.dumps(dict(**cur,anchor=a.anchor,shared=len(after)-len(changed)),indent=2)+'\n')
    subprocess.run([sys.executable,source/'score.py',dst],check=True)
    return counts(a,'synthetic',546,len(changed))


def transfer(a,name):
    folder = 'field' if name=='field' else 'controls/'+name
    src = a.stage/'observed'/folder
    dst = a.work/'observed'/folder
    old = DEV1/folder
    if name=='field':
        stage = read(src/'native/streams.csv')
        baseline = read(old/'native/streams.csv')
        assert all(r['core']==a.anchor for r in stage)
        assert not paired(baseline,stage,'sha256_18',('trace','clip','mode','pad','sha256_17'))
        total = len(stage)
    elif name=='sweep':
        assert json.loads((src/'identity.json').read_text())['core']==a.anchor
        new = read(src/'sweep-trials.csv')
        assert not paired(read(old/'sweep-trials.csv'),new,'stream_sha256',
                          ('job','path','mode','pcm_sha256'))
        total = len(new)
    elif name=='beat-holdout':
        assert json.loads((src/'run.json').read_text())['core_sha256']==a.anchor
        assert read(src/'plan.csv')==read(old/'plan.csv')
        x = gzip.decompress((src/'frames.csv.gz').read_bytes())
        y = gzip.decompress((old/'frames.csv.gz').read_bytes())
        assert x==y
        total = len(read(src/'plan.csv'))
    else:
        raise ValueError(name)
    # Keep original metadata so that carried-forward traces remain attributable.
    shutil.copytree(src,dst,dirs_exist_ok=True)
    return counts(a,name,total,0)


def field_recheck(a):
    return transfer(a,'field')


def beat_holdout_recheck(a):
    return transfer(a,'beat-holdout')


def sweep_recheck(a):
    return transfer(a,'sweep')


def shapes_recheck(a):
    src = a.stage/'observed/controls/shapes'
    dst = a.work/'observed/controls/shapes'
    dst.mkdir(exist_ok=True,parents=True)
    meta = json.loads((src/'identity.json').read_text())
    assert meta['core']==a.anchor
    old = read(FROZEN/'dev1-shapes.csv')
    rows = read(src/'trials.csv')
    keys = ('job','mode','path','pcm_sha256')
    chosen = paired(old,rows,'stream_sha256',keys)
    sys.path.insert(0,str(ROOT/'tests/release16/motion'))
    import shapes
    remade = {}
    audit = []
    with tempfile.TemporaryDirectory() as tmp:
        exe = shapes.driver(a.app,a.core,Path(tmp))
        for r in rows:
            if tuple(r[k] for k in keys) not in chosen:
                continue
            sr,ref,midi,sign,vib = [int(r[k]) for k in ('rate','reference','midi','direction','vib')]
            path = r['path']
            mode = r['mode']
            pcm,clock,center,base = shapes.wave(path,sr,ref,midi,sign,vib)
            assert hashlib.sha256(pcm.tobytes()).hexdigest()==r['pcm_sha256']
            payload = subprocess.check_output([exe,str(sr),str(ref),mode,'mic'],input=pcm.tobytes())
            trace = np.loadtxt(io.BytesIO(payload),delimiter=',')
            t = trace[:,0]/sr-shapes.LEAD
            post = t>=0
            t = t[post]
            guide = np.interp(t,clock,center)
            measured = settle.rec.as_cents(trace[post],base)
            update = shapes.score(path,sign,t,measured,guide)
            assert update.keys()<=r.keys()
            new_digest = hashlib.sha256(payload).hexdigest()
            audit.append(dict(job=r['job'],mode=mode,anchor=r['stream_sha256'],candidate=new_digest))
            r.update(**update,stream_sha256=new_digest)
            remade[r['job'],mode] = [shapes.num(z) for z in measured]
        probe=hashfile(exe)
    assert len(audit)==len(chosen)
    if audit:
        save(a.work/'shapes-follow.csv',audit)
    index = defaultdict(int)
    with gzip.open(src/'hops.csv.gz','rt') as previous,gzip.open(dst/'hops.csv.gz','wt',newline='') as sink:
        reader=csv.reader(previous)
        writer=csv.writer(sink)
        writer.writerow(next(reader))
        for row in reader:
            key = tuple(row[:2])
            if key in remade:
                row[-1]=remade[key][index[key]]
                index[key]+=1
            writer.writerow(row)
    assert all(index[k]==len(v) for k,v in remade.items())
    settle.rec.csv_write(dst/'trials.csv',rows)
    (dst/'identity.json').write_text(json.dumps(dict(core=a.digest,probe=probe,stage=meta,
                                    shared=len(rows)-len(chosen)),indent=2)+'\n')
    return counts(a,'shapes',len(rows),len(chosen))


if __name__=='__main__':
    main()
