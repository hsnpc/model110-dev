"""Append one recorded bank using the existing loss-checked crop and label audit."""
from native import DEV
from prepare import write,convert
from summarize import read
from pathlib import Path
import argparse,os

def extend(manifest,audio,dest):
    dest.mkdir(exist_ok=True,parents=True)
    (audio/'clips').mkdir(exist_ok=True)
    old=read(audio/'clips.csv'); raw=read(audio/'sources.csv')
    keys={x['id'] for x in old}
    seen={x['clip_sha256'] for x in old}
    added=[]; dropped=[]
    for rec in read(manifest):
        name=rec['id']
        if name in keys:raise ValueError('Repeated ID '+name)
        keys.add(name)
        try:
            clip=convert(rec,manifest.parent,audio)
        except ValueError as exc:
            if 'onset' not in str(exc).lower() and 'Invalid audio' not in str(exc):raise
            dropped.append(dict(id=name,reason=str(exc)))
            continue
        if clip['clip_sha256'] in seen:
            dropped.append(dict(id=name,reason='duplicate cropped FLAC'))
            (audio/clip['clip']).unlink()
            continue
        seen.add(clip['clip_sha256'])
        added.append(clip)
        raw.append({k:rec[k] for k in raw[0]})
    if dropped:write(dest/'omissions.csv',dropped)
    if not added:raise ValueError('Empty bank')
    write(dest/'added.csv',added)
    for filename,rows in [('sources.csv',raw),('clips.csv',old+added)]:
        tmp=audio/(filename+'.tmp')
        write(tmp,rows); tmp.replace(audio/filename)
    print(len(added),'added,',len(dropped),'omitted,',len(old+added),'total')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path);p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); extend(a.manifest,a.audio,a.out)
