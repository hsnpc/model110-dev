"""Rebuild and replay one disabled MONO rule at a time on directly changed streams."""
import argparse
from pathlib import Path
import sys,subprocess,shutil,hashlib
import numpy as np
from audit import settle,read,key,write,ROOT
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev1/beats'))
from render import SCENES,seeds,render

def edits(source,branch):
    def once(before,after):
        nonlocal source
        assert source.count(before)==1,before
        source=source.replace(before,after)
    if branch=='support':
        once('return 0.20 * root.offset * support;', 'return 0.20 * root.offset;')
    elif branch=='stack':
        once('if ((noteTrackHops_ <= 8 || recentStack)', 'if (false && (noteTrackHops_ <= 8 || recentStack)')
    elif branch=='handoff':
        once('const bool recentStack = stackRun_', 'const bool recentStack = false && stackRun_')
    elif branch=='reversal':
        once('apply(measuredReversal(', 'false && apply(measuredReversal(')
    elif branch=='light':
        once('if (std::abs(low) <= 0.55', 'if (true || std::abs(low) <= 0.55')
    elif branch=='sparse':
        once('if (std::abs(lag) <= (recent ?', 'if (true || std::abs(lag) <= (recent ?')
    else:raise ValueError(branch)
    return source

def compare(audio,app,core,work,out):
    raw=read(out/'real/streams.csv')
    panel={key(r):r for r in raw if r['dev5']!=r['dev6']}
    assert len(raw)==2772
    data=[]
    def add(row,pcm,kind,label,path,modes):
        for mode in modes:
            assert modes[mode]['dev5']!=modes[mode]['dev6']
        data.append((row,pcm,kind,label,path,modes))
    catalog={r['id']:r for r in read(audio/'catalog.csv')}
    settle.c.END=settle.END
    for r in settle.sources(audio)+settle.synthetic():
        name=r['id']
        if not any(k[0]==name for k in panel):continue
        for path,pcm,*_ in settle.prepare(audio,catalog.get(name),r):
            modes={k[2]:v for k,v in panel.items() if k[:2]==(name,path)}
            if modes:add(r,pcm,'turns',name,path,modes)
    beats=read(out/'safety/beats/streams.csv')
    for j,seed in enumerate(seeds()):
        for i,(count,path,anchor) in enumerate(SCENES):
            first=(j*len(SCENES)+i)*3
            block=beats[first:first+3]
            modes={r['mode']:r for r in block if r['dev5']!=r['dev6']}
            if not modes:continue
            r=dict(seed,strings=count,path=path,anchor=anchor)
            pcm,_=render(r)
            assert hashlib.sha256(pcm.tobytes()).hexdigest()==block[0]['pcm_sha256']
            add(r,pcm,'beats',str(first),path,modes)
    cpp=app/'app/src/main/cpp'
    source=(cpp/'mono/settling.cpp').read_text()
    rows=[]
    for branch in ('support','stack','handoff','reversal','light','sparse'):
        wd=work/branch
        wd.mkdir(parents=True,exist_ok=True)
        src=wd/'variant.cpp'
        src.write_text(edits(source,branch))
        obj=wd/'core_29.o'
        lib=wd/'variant.a'
        shutil.copyfile(core,lib)
        subprocess.run(['g++','-O3','-Wall','-Wextra','-Werror','-std=c++17','-I'+str(cpp),
                        src,'-c','-o',obj],check=True)
        subprocess.run(['ar','rcs',lib,obj],check=True)
        exe=settle.c.driver(app,lib,wd)
        variant=hashlib.sha256(lib.read_bytes()).hexdigest()
        for r,pcm,kind,name,path,modes in data:
            for mode,h,sha,x in settle.c.traces(exe,pcm,r['rate'],r['ref']):
                if mode not in modes:continue
                a=modes[mode]
                rows.append(dict(disabled=branch,panel=kind,id=name,path=path,mode=mode,
                    different=int(sha!=a['dev6']),matches_baseline=int(sha==a['dev5']),
                    pcm=h,core=variant,stream=sha,dev5=a['dev5'],dev6=a['dev6']))
        own=[r for r in rows if r['disabled']==branch]
        print(branch,len(own),sum(r['different'] for r in own),sum(r['matches_baseline'] for r in own),flush=True)
        write(out/'real','branches.csv',rows)
    assert all(any(r['different'] for r in rows if r['panel']==kind and r['id']==name and
                   r['path']==path and r['mode']==m) for _,_,kind,name,path,modes in data for m in modes)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in 'audio app core work out'.split():p.add_argument('--'+k,required=True,type=Path)
    compare(**vars(p.parse_args()))
