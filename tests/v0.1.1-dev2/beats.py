"""Audit every native frame and store a lossless sparse delta against dev1."""
import csv
import gzip
import hashlib
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'validation/v0.1.1-dev1/beats'
sys.path.insert(0,str(HERE.parent/'v0.1.1-dev1/beats'))
from score import packed, read, save


def sha(bytes_):
    return hashlib.sha256(bytes_).hexdigest()


def identity(data):
    return sha(''.join(','.join(format(v,'.17g') for v in f)+'\n' for f in data).encode())


def audit(out, replay=False):
    table=read(out/'manifest.csv')
    rows=read(out/'trials.csv')
    previous=read(BASE/'trials.csv')
    changes=[]
    delta={}
    total=changed=changed_frames=fixed=0
    for key in ('strobe.csv','strobe-summary.csv','stationary.csv'):
        assert read(BASE/key)==read(out/key),key
    if replay:
        for r in read(out/'pitch-delta.csv'):
            delta.setdefault(int(r['index']),[]).append(r)
        native=iter((None,None) for _ in table)
    else:
        native=packed(out)
    for i,((row,a),(_,b),ref,r,z) in enumerate(zip(packed(BASE),native,table,rows,previous,strict=True)):
        total+=len(a)
        assert r['index']==z['index']==ref['index']==str(i)
        assert ref['pcm_sha256']==row['pcm_sha256']
        if replay:
            b=a.copy()
            for d in delta.pop(i,[]):
                j=int(d['frame'])
                assert int(d['sample'])==a[j,0] and float.fromhex(d['dev1'])==a[j,2]
                b[j,2]=float.fromhex(d['dev2'])
            assert identity(b)==ref['stream_sha256']
        assert a.shape==b.shape
        same=np.ascontiguousarray(a).view('<u8')==np.ascontiguousarray(b).view('<u8')
        different=np.flatnonzero(~same[:,2])
        assert same[:,:2].all() and same[:,3:].all()
        if ref['path']=='fixed':
            fixed+=1
            assert not len(different)
        if len(different):
            changed+=1
        changed_frames+=len(different)
        assert (ref['stream_sha256']!=row['stream_sha256'])==bool(len(different))
        for j in different:
            assert a[j,1]==1
            changes.append(dict(index=i,frame=j,sample=int(a[j,0]),group=r['group'],
                                dev1=a[j,2].hex(),dev2=b[j,2].hex()))
    assert not delta and total==207120 and fixed==792
    if not replay:
        save(out/'pitch-delta.csv',changes)
        save(out/'audit.csv',[dict(streams=len(table),frames=total,changed_streams=changed,
                                  changed_hz=changed_frames,fixed_streams=fixed,
                                  changed_fixed=0,changed_other_fields=0)])
    print('verified',len(table),'streams,',total,'frames,',fixed,'identical fixed streams,',
          changed,'changed streams,',changed_frames,'published Hz values changed')


if __name__=='__main__':
    audit(Path(sys.argv[1]), '--restore' in sys.argv)
