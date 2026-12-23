"""Continuous replay of 12 additional phone recordings. Only identities, counts and deltas are retained."""
import os,sys,subprocess,hashlib,io,csv,json
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from audit import read,write,ROOT
source,work,out=map(Path,sys.argv[1:])
work.mkdir(exist_ok=True,parents=True)
prior={r['video']:r for i in ('009','010') for r in read(ROOT/('validation/v'+i+'/field/manifest.csv'))}
for r in json.loads((ROOT/'tests/release13/field/sources.json').read_text()).values():
    prior[r['video_name']]=r
other={'2592':'Chromaharp tuning','2593':'Chromaharp tuning','2599':'Kalimba','2602':'Kalimba','2603':'Chromaharp tuning'}
vs=['9','10','11','12']
sha=lambda b:hashlib.sha256(b).hexdigest()
player=Path(__file__).with_name('field_player.cpp')
for v in vs:
    src=Path(os.environ['APP'+v])/'app/src/main/cpp'
    subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(src),player,os.environ['CORE'+v],'-pthread','-o',work/v],check=True)
def replay(clip):
    file=source/('100003'+clip+'.mp4')
    raw=work/(clip+'.f32')
    cmd=['ffmpeg','-v','error','-y','-i',file,'-vn','-ac','1','-ar','48000','-f','f32le',raw]
    subprocess.run(cmd,check=True)
    frozen=prior.get(file.name,{})
    vhash=sha(file.read_bytes())
    phash=sha(raw.read_bytes())
    if frozen:assert frozen['video_sha256']==vhash,clip
    info=dict(clip=clip,instrument=other.get(clip,frozen.get('instrument')),video=vhash,pcm=phash,
              seconds=raw.stat().st_size/4/48000,previous_pcm=int(phash==frozen['pcm_sha256']) if frozen else '')
    cap={}
    for v in vs:
        output=subprocess.check_output([work/v,'48000','standard',raw])
        a=cap[v]=np.loadtxt(io.BytesIO(output),delimiter=',',skiprows=1)
        assert a.shape[1]==10
        np.testing.assert_array_equal(a[:,0],cap['9'][:,0])
        info['dev'+v]=sha(output)
    info['hops']=len(a)
    delta=[]
    for version in vs[:-1]:
        b=cap[version]
        for key,mask in [('tracked',a[:,1]!=b[:,1]),('hz',a[:,2]!=b[:,2]),('target',a[:,3]!=b[:,3]),('harmonics',np.any(a[:,6:]!=b[:,6:],axis=1))]:
            info['vs'+version+'_'+key]=int(sum(mask))
        np.testing.assert_array_equal(a[:,4:6],b[:,4:6])
        for i in np.flatnonzero(np.any(a!=b,axis=1)):
            delta.append(dict(clip=clip,base=version,sample=a[i,0],prior=b[i,2],dev12=a[i,2],tracked=a[i,1],target=a[i,3]))
    print(clip,len(a),len(delta),flush=True)
    return info,delta
ids=['2541','2584','2585','2586','2587','2588','2589','2592','2593','2599','2602','2603']
with ThreadPoolExecutor(max_workers=int(os.getenv('JOBS','2'))) as pool:results=list(pool.map(replay,ids))
write(out,'older.csv',[q for q,d in results])
write(out,'older-edits.csv',[r for q,d in results for r in d])
print('Checked',sum(q['hops'] for q,d in results),'callbacks and',sum(q['seconds'] for q,d in results),'seconds')
