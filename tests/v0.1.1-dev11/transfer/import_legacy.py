"""Check a dev9/dev10 transfer reference and prepare the cached dev9 portion for a repeat."""
from pathlib import Path
from collections import Counter
import sys,shutil
from hashlib import sha256
D=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/v0.1.1-dev10/transfer'))
from freeze import read
from compact import save

S=D/'validation/v0.1.1-dev10/transfer'
def collect(folder):
    groups={}
    def add(name,file,n,fields,pcm='pcm',left='dev9',right='dev10'):
        rows=read(folder/file)
        if name=='sources':
            fixed=[r for r in rows if r['guide']=='fixed']
            old,new=[[r for r in fixed if r['build']==v]for v in (left,right)]
            rows=[]
            for x,y in zip(old,new,strict=True):
                assert all(x[k]==y[k] for k in ('key','mode','path','pcm'))
                rows.append(dict(x,dev9=x['stream'],dev10=y['stream']))
        assert len(rows)==n
        keys=fields.split()
        result={tuple(z[k] for k in keys):(z[pcm],z[left],z[right])for z in rows}
        assert len(result)==n,name
        groups[name]=result
    add('mirror','mirrored.csv.gz',2016,'id path mode')
    add('schedules','streams.csv.gz',3072,'schedule key mode path',left='raw9',right='raw10')
    add('historical','historical/streams.csv.gz',2646,'key mode path',pcm='pcm_sha')
    add('plateau','plateau/streams.csv',48,'key mode path')
    add('recorders','recorders/streams.csv.gz',714,'id path mode')
    add('sources','sources/observations.csv.gz',792,'key mode path')
    add('alignment','crest-hashes.csv.gz',1296,'id mode path rate align27')
    add('gain','levels/streams.csv',144,'key mode requested_db')
    add('short','directions/streams.csv.gz',1008,'id tag')
    add('long','long-pause/streams.csv.gz',720,'id tag')
    add('signed','relative/streams.csv.gz',2016,'id tag')
    add('extra','reflected-offsets/streams.csv.gz',648,'id path mode align27')
    return groups

def digest(rows):
    return sha256(repr(sorted(rows.items())).encode()).hexdigest()

def copy(work,out,cache):
    out.mkdir(parents=True,exist_ok=True)
    work.mkdir(parents=True,exist_ok=True)
    rows=[]
    groups=collect(S)
    for name,z in groups.items():
        assert all(a==b for pcm,a,b in z.values())
        rows.append(dict(panel=name,count=len(z),ids_pcm_dev9_dev10=digest(z)))
    save(out/'prior.csv',rows)
    print('dev9 and dev10 archived outputs',sum(len(z) for z in groups.values()))
    assert sum(len(z) for z in groups.values())==14472+648
    for panel in ['directions','long-pause','relative']:
        (out/panel).mkdir(exist_ok=True)
        shutil.copyfile(S/panel/'plan.csv',out/panel/'plan.csv')
        for f in (S/panel).glob('baseline*'):shutil.copyfile(f,out/panel/f.name)
    if not cache:return
    def compare(label,path,pcm,stream,tag=1):
        a=Counter((row[pcm],row[stream]) for row in read(cache/path))
        b=Counter((z[0],z[tag])for z in groups[label].values())
        assert a==b,label
    compare('mirror','reflect/dev5/inputs.csv','pcm_sha256','stream_sha256')
    compare('historical','history/dev9/streams.csv','pcm_sha','raw_sha')
    compare('recorders','recorders/dev9/inputs.csv','pcm_sha256','stream_sha256')
    compare('sources','sources/dev9/streams.csv','pcm_sha','raw_sha')
    compare('short','directions/dev9/streams.csv','pcm','stream')
    compare('long','long-pause/dev9/streams.csv','pcm','stream')
    compare('signed','relative/dev9/streams.csv','pcm','stream')
    compare('signed','relative/dev10/streams.csv','pcm','stream',2)
    a=Counter()
    items=sorted({k[0]for k in groups['schedules']})
    for panel in items:
        a.update((q['pcm'],q['raw'])for q in read(cache/panel/'dev9/streams.csv'))
    assert a==Counter((z[0],z[1])for z in groups['schedules'].values())
    for panel in items+['directions','long-pause','relative','history','recorders','sources','reflect']:
        label='dev5' if panel=='reflect' else 'dev9'
        shutil.copytree(cache/panel/label,work/panel/label)
    shutil.copytree(cache/'crest',work/'crest')
    print('Reference cache checked. Previous builds and fixture hashes retained.')
if __name__=='__main__':
    copy(*map(Path,sys.argv[1:3]),Path(sys.argv[3])if len(sys.argv)>3 else None)
