"""Replay unchanged MONO inputs with read-only diagnostic logging."""
from trace_build import WORK,F,D,composite
import subprocess,os,hashlib,csv,sys,gzip
import numpy as np
from pathlib import Path
T=WORK/'trace'
R=Path(os.environ['R'])
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def sha(d):return hashlib.sha256(d).hexdigest()
def cap(key,command,data,expected):
    dest=WORK/'logs'
    dest.mkdir(exist_ok=True)
    out=dest/(key+'.csv.gz')
    obs=dest/(key+'.log.gz')
    if not out.exists():
        run=subprocess.run(command,input=data,capture_output=True,check=True)
        assert sha(run.stdout)==expected,(key,sha(run.stdout),expected)
        obs.write_bytes(gzip.compress(run.stderr,1))
        out.write_bytes(gzip.compress(run.stdout,1))
    assert sha(gzip.decompress(out.read_bytes()))==expected
    return out
def field():
    original=(WORK/'pcm/2608.f32').read_bytes()
    rows=[r for r in read(F/'field/streams.csv') if r['clip']=='2608']
    assert len(rows)==27
    for r in sorted(rows,key=lambda r:(int(r['pad']),r['mode'])):
        key=r['trace']
        temp=WORK/'field_input.f32'
        temp.write_bytes(bytes(4*int(r['pad']))+original)
        cap(key,[T/'field','48000',r['mode'],temp],None,r['sha256_17'])
        print(key,'matched',flush=True)
    temp.unlink()
def motion():
    check={(r['id'],r['mode'],r['path']):r for r in read(F/'motion/composite-trials.csv')}
    i=0
    for row,ref,off,sr,direction in composite.choose(R):
        nominal,clock,am,synth=composite.render_source(R,row,off,ref,sr)
        for name,start,stop,amp in [('dry', .3,.3,0), ('fixed',.3,.3,0),
                    ('trough', .4,.6,3*direction), ('fast',.36,.44,18*direction),
                    ('slow',.22,.78,12*direction), ('late',.68,.80,5*direction)]:
            pcm,mapped=synth(np.interp(clock,[start,stop],[0,amp]), name!='dry')
            for mode in composite.MODES:
                k=(row['id'],mode,name);r=check[k]
                payload=pcm.tobytes()
                assert sha(payload)==r['pcm_sha256']
                cap('-'.join(k),[T/'probe',str(sr),str(ref),mode,'mic'],payload,r['stream_sha256'])
                i+=1
        print(i,'matched',flush=True)
    assert i==864
if __name__=='__main__':{'field':field,'motion':motion}[sys.argv[1]]()
