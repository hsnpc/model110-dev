"""Independent two-line transfer checks with preselected rates, timing and both dominant lines."""
from mirror import batch,inputs,settle,file_hash,save
import os,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory

def schedule():
    template=next(r for r in inputs() if r['shape']=='fixed'and r['index']==14)
    for j,hz in enumerate([173.17,208.8,240.82,291.66,321.19,381.55,429.75,518.3,659.8,899.4,1085.05,1552.33]):
        sr=(44100,48000)[j%2]
        q=dict(sr=sr,cents=0,pad=(2*j+1)%9,strength=(.7,.95,1.,.8)[j%4])
        spec=dict(template,hz=hz,sep=(2.44,3.58,4.75,5.97)[(j+j//4)%4],
                  ref=(392.,424.71,442.,488.)[j%4],phase=.734*j)
        for mirror in (0,1):yield j,q,mirror,spec

if __name__=='__main__':
    folder,arm,app,core=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4])
    with TemporaryDirectory() as tmp,ThreadPoolExecutor(int(os.environ.get('JOBS',1))) as pool:
        exe=settle.c.driver(app,core,Path(tmp))
        h=file_hash(core)
        rows=list(pool.map(lambda q:batch(exe,arm,h,*q,held=True),schedule()))
    save(folder/(arm+'.csv'),[r for summary,frames in rows for r in summary])
    save(folder/(arm+'-frames.csv'),[r for summary,frames in rows for r in frames])
