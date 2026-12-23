"""Resolve any stream-only differences in the overlapping octave attack control."""
from pathlib import Path
import json, os, math, sys, subprocess, tempfile

import hashlib, csv
DEV = Path(__file__).resolve().parents[3]
def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))
def write(path, rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
def digest(data):
    return hashlib.sha256(data).hexdigest()


sys.path.insert(0,str(DEV/'tests/release15/octave'))
import pairs


def main(root, dest):
    name = 'field/pairs/v018.csv'
    prior, current = (list(read(p)) for p in (root/'base/controls/field/pairs/v018.csv', root/'results'/name))
    metadata = json.loads((root/'results'/name).with_suffix('.json').read_text())
    assert metadata['core_sha256']==digest((root/'native/core.a').read_bytes())
    changed = {}
    for i,(old,new) in enumerate(zip(prior,current,strict=True)):
        assert all(old[k]==new[k] for k in old if k!='stream_sha256')
        if old!=new:
            changed[new['case'], new['mode']] = (i,old,new)
    if not changed:
        return
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        players = []
        for version,build in [('9',root.parent/'base/native'),('14',root/'native')]:
            work = Path(tmp)/version
            work.mkdir()
            exe, sha = pairs.binary(build,Path(os.environ['APP'+version])/'app/src/main/cpp',work)
            assert sha==metadata['driver_sha256']
            players.append(exe)
        for info,pcm in pairs.variants(Path(os.environ['AUDIO'])):
            for mode in ('standard','strong'):
                key = info['case'],mode
                if key not in changed:
                    continue
                i,old,new = changed.pop(key)
                audio = Path(tmp)/'input.f32'
                pcm.tofile(audio)
                assert digest(audio.read_bytes()) == old['pcm_sha256'] == new['pcm_sha256']
                job = f"{int(mode=='strong')} {info['rate']} {info['a4']} 0\t{audio}\n"
                data = [subprocess.check_output([p],input=job.encode()).strip() for p in players]
                assert [digest(raw) for raw in data] == [old['stream_sha256'],new['stream_sha256']]
                for x,y in zip(*[v.splitlines() for v in data],strict=True):
                    if x==y:continue
                    a,b = x.split(b','),y.split(b',')
                    assert a[:2]==b[:2] and a[3:]==b[3:] and a[1]==b'1'
                    ms = 1000*(int(a[0])-info['onset'])/info['rate']
                    rows.append(dict(row=i,case=key[0],mode=mode,rate=info['rate'],sample=int(a[0]),
                                     ms_from_upper=ms,prior_hz=info['prior_hz'],guide_hz=info['guide_hz'],
                                     dev9_hz=float(a[2]),dev14_hz=float(b[2]),
                                     delta_cents=1200*math.log2(float(b[2])/float(a[2])),
                                     hit=new['hit'],stable_ms=new['stable_ms']))
            if not changed:break
    assert not changed and rows
    write(dest/'pair-edits.csv',rows)


if __name__ == '__main__':
    folder = Path(os.environ['SCRATCH'])/'next'
    main(folder, folder/'compact')
