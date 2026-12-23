"""Locate late plateau handoffs on the trombone D4 recording at three matched offsets."""
import math
import os
from pathlib import Path
import subprocess
import tempfile
import numpy as np

from reference import read, write, rings
from displacements import score
from peaks import partials
import limits


def examine(root,players):
    dest=root/'compact'
    ident='orch_trombonevib_062_v1_ef6765'
    nominal=440*2**(-7/12)
    pcm=root/'lab/pcm'
    signal=np.fromfile(pcm/(ident+'-48000-direct'),dtype='<f4')[24000:].astype(float)
    def cents(hz):
        return 1200*math.log2(float(hz)/nominal)
    tags=['dev14','dev15']
    rows=[]
    for item in read(dest/'three-rings.csv'):
        if not (item['panel']=='balanced' and item['rate']=='44100' and item['id']==ident and
                item['route']=='direct' and item['mode']=='strong' and item['pad']in ('233','350','817')):
            continue
        pad=int(item['pad'])
        data=bytes(4*pad)+(pcm/(ident+'-44100-direct')).read_bytes()
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            file=Path(tmp)/'input'
            file.write_bytes(data)
            guides={}
            paths={}
            state=[]
            for tag,exe in zip(tags,players,strict=True):
                values,paths[tag],gain=limits.trace(exe,file,item,item[tag+'_hash'])
                state.append((values,gain))
                raw=subprocess.check_output([exe,'44100','strong',file,'direct'],stderr=subprocess.DEVNULL)
                assert rings.sha(raw.strip())==item[tag+'_hash']
                guides[tag]={int(s):cents(hz) for s,flag,hz,*_ in (line.split(b',')for line in raw.splitlines()[1:])if flag==b'1'}
            assert state[0]==state[1]
        for sample in range(40950,48301,1050):
            ms=(sample-pad)/44.1-500
            measured=score.reference(ident,ms,nominal,signal)['guide']
            local=partials(signal,ms,nominal)
            row={k:item[k]for k in rings.KEY}
            row.update(sample=sample,ms=ms,relative_to_hz=nominal,long_c=cents(measured))
            for k in range(1,6):
                row[f'short_order{k}_c']=cents(local[k]) if k in local else ''
            for tag in tags:
                row[tag+'_path']=paths[tag][sample]
                row[tag+'_c']=guides[tag][sample]
            rows.append(row)
    assert len(rows)==24
    write(dest/'plateau.csv',rows)


if __name__=='__main__':
    root=Path(os.environ['SCRATCH'])/'next'
    examine(root,limits.drivers(root))
