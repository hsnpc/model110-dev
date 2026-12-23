"""Post-hoc component study. Build two temporary archives and compare complete output bytes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,os,csv,hashlib,subprocess,shutil,json
import numpy as np
from audit import settle as p, read, write, ROOT
from scenes import inputs,render

audio,app,core,work,out=map(Path,sys.argv[1:])
work.mkdir(exist_ok=True,parents=True)
cpp=app/'app/src/main/cpp'
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(core.read_bytes())==json.loads((out/'build/primary.json').read_text())['core']
meta=json.loads((core.parent/'build.json').read_text())
history=ROOT/'validation/v0.1.1-dev11'
cmd=[os.environ.get('CXX','g++'),'-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp)]
drivers={}
receipts=[]
for arm,target,before,after in [
    ('split_only','mono/strobe.cpp','const bool available = isMic && !partialMotionBlocked_', 'const bool available = false && isMic && !partialMotionBlocked_'),
    ('consensus_only','mono/partial_motion.cpp','// Compare each surviving order','return delta;\n    // Compare each surviving order')]:
    path=work/arm
    path.mkdir(exist_ok=True)
    original=(cpp/target).read_text()
    assert original.count(before)==1
    changed=original.replace(before,after)
    if arm=='consensus_only':
        # No split state is updated, so retire() must take the legacy 0.75 path.
        assert 'quiet_ < 3) return 0.75' in changed
    source=path/Path(target).name
    source.write_text(changed)
    obj=path/('core_'+str(meta['core_files'].index(target))+'.o')
    lib=path/'core.a'
    shutil.copyfile(core,lib)
    subprocess.run(cmd+['-c',source,'-o',obj],check=True)
    subprocess.run(['ar','rcs',lib,obj],check=True)
    assert subprocess.check_output(['ar','t',core])==subprocess.check_output(['ar','t',lib])
    drivers[arm]=p.c.driver(app,lib,path)
    receipts.append(dict(arm=arm,target=target,obj=obj.name,original=sha(original.encode()),edited=sha(changed.encode()),archive=sha(lib.read_bytes())))
write(out/'build','isolation.csv',receipts)
def test(panel,trial,pcm,rate,ref,mode,old,new):
    row=dict(panel=panel,trial=trial,mode=mode,pcm=sha(pcm),dev11=old,dev12=new)
    for arm,driver in drivers.items():
        raw=subprocess.check_output([driver,str(rate),str(ref),mode,'mic'],input=pcm)
        row[arm]=sha(raw)
    return row
workers=int(os.environ.get('JOBS','2'))
pair=next(r for r in inputs() if r['shape']=='fixed' and r['index']==14)
def neighbor(r):
    sr=int(r['sr'])
    spec=dict(pair,rate=sr,hz=pair['hz']*np.exp2(int(r['cents'])/1200),strength=float(r['strength']),lead=round(pair['lead']*sr/pair['rate']))
    pcm,*_=render(spec)
    raw=np.pad(pcm,(round(int(r['pad'])*{44100:1050,48000:1144}[sr]/9),0)).tobytes()
    assert sha(raw)==r['pcm']
    return test('neighbor','/'.join(r[k]for k in ['sr','cents','strength','pad']),raw,sr,pair['ref'],'standard',r['dev11'],r['dev12'])
with ThreadPoolExecutor(workers)as pool: rows=list(pool.map(neighbor,read(out/'controls/neighbors.csv')))
print('Neighbor isolation done',len(rows),flush=True)
write(out/'controls','isolation.csv',rows)
p.c.END=p.END
cat={r['id']:r for r in read(audio/'catalog.csv')}
index=lambda path:{(r['id'],r['path'],r['mode']):r for r in read(path)}
base=index(history/'real/streams.csv')
current=index(out/'real/streams.csv')
manifest=index(core.parent.parent/'panel/long/inputs.csv')
def test_source(row):
    name=row['id']
    ret=[]
    for path,pcm,*_ in p.prepare(audio,cat.get(name),row):
        raw=pcm.tobytes()
        for mode in p.MODES:
            k=name,path,mode
            assert sha(raw)==manifest[k]['pcm_sha256']
            ret.append(test('primary',name+'/'+path,raw,row['rate'],row['ref'],mode,base[k]['dev11'],current[k]['dev12']))
    return ret
result=[]
with ThreadPoolExecutor(workers)as pool:
    for items in pool.map(test_source,p.sources(audio)+p.synthetic()):
        result.extend(items)
        if len(result)%420==0: print(len(result),flush=True)
write(out/'real','isolation.csv',result)
for group in (rows,result):
    print(len(group),'whole streams')
    for k in ('dev11','dev12'):
        print(k,[(arm,sum(x[arm]!=x[k]for x in group))for arm in drivers])
