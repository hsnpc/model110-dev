"""Retain identical data once and preserve exact changed rows in large replay files."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil

DEV=Path(__file__).resolve().parents[3]
BASE=DEV/'validation/v009/regression'
REPORT=DEV/'validation/v010/regression'
INDEX='replay-files.json'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def content(path):
    data=path.read_bytes()
    return gzip.decompress(data) if path.suffix=='.gz' else data

def pack(source,archive):
    archive.mkdir(parents=True,exist_ok=True)
    entries={}
    for p in sorted(source.rglob('*')):
        if p.is_dir():continue
        name=p.relative_to(source)
        out=archive/name
        if out.exists():raise FileExistsError(out)
        out.parent.mkdir(parents=True,exist_ok=True)
        ref=BASE/name
        # Keep all reports and short files directly readable.
        data=content(p)
        item=entries[name.as_posix()]=dict(storage='full',sha256=sha(data))
        if ref.exists() and len(data)>125000 and p.name.endswith(('.csv','.csv.gz','.tsv')):
            old=content(ref)
            if old==data:
                item.update(storage='v009')
                continue
            a,b=old.splitlines(keepends=True),data.splitlines(keepends=True)
            if len(a)==len(b):
                diff=[[i,y.decode('utf-8')] for i,(x,y) in enumerate(zip(a,b)) if x!=y]
                encoded=json.dumps(diff,ensure_ascii=False).encode('utf-8')
                if len(encoded)<len(data)//3:
                    item.update(storage='changed-lines',reference_sha256=sha(old),changed_lines=len(diff))
                    out.with_name(p.name+'.lines.json.gz').write_bytes(gzip.compress(encoded,mtime=0))
                    continue
        shutil.copyfile(p,out)
    (archive/INDEX).write_text(json.dumps(entries,indent=2)+'\n')

def verify(archive,restore=None):
    entries=json.loads((archive/INDEX).read_text())
    counts={}
    for key,item in entries.items():
        name=Path(key)
        if name.is_absolute() or '..' in name.parts:raise ValueError(key)
        how=item['storage']
        counts[how]=counts.get(how,0)+1
        if how=='full':data=content(archive/name)
        elif how=='v009':data=content(BASE/name)
        elif how=='changed-lines':
            base=content(BASE/name)
            if sha(base)!=item['reference_sha256']:raise ValueError('Bad reference '+key)
            lines=base.splitlines(keepends=True)
            diff=json.loads(content(archive/(key+'.lines.json.gz')))
            if len(diff)!=item['changed_lines']:raise ValueError('Bad number of lines '+key)
            for i,text in diff:lines[i]=text.encode('utf-8')
            data=b''.join(lines)
        else:raise ValueError(how)
        if sha(data)!=item['sha256']:raise ValueError('Output mismatch in '+key)
        if restore:
            out=restore/name
            out.parent.mkdir(exist_ok=True,parents=True)
            with out.open('xb') as f:f.write(gzip.compress(data,mtime=0) if out.suffix=='.gz' else data)
    print(len(entries),'verified files',counts)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--pack',type=Path,help='New replay directory to compact into a fresh --archive')
    g.add_argument('--restore',type=Path,help='Output directory for expanded replay')
    p.add_argument('--archive',type=Path,default=REPORT)
    a=p.parse_args()
    if a.pack:
        if a.archive.resolve()==REPORT.resolve() or (a.archive/INDEX).exists():
            p.error('Specify a fresh --archive path')
        pack(a.pack,a.archive)
    verify(a.archive,a.restore)
