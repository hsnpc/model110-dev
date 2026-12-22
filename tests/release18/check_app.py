"""Sanity checks for the packaged app, including a debug observer build on Linux."""
import argparse
import html.parser
from pathlib import Path
import re
import subprocess
import tempfile

class Entries(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.keys=[]
        self.versions=[]
        self.active=None
    def handle_starttag(self,tag,attrs):
        fields=dict(attrs)
        if tag=='li' and fields.get('data-i18n','').startswith('changelog'):
            self.active=(self.keys,fields['data-i18n'])
        if tag=='span' and set(fields.get('class','').split())&{'m90-changelog-ver','m90-version-pill'}:
            self.active=(self.versions,'v')
    def handle_data(self,s):
        if self.active is not None:
            self.active[0].append((self.active[1],s))
            self.active=None

def verify(app,debug):
    android=app/'app'
    gradle=(android/'build.gradle').read_text()
    for pattern in (r'versionCode 18$',r'versionName "0\.0\.18"$',r'targetSdk 36$',r'compileSdk 36$'):
        assert re.search(pattern,gradle,re.M)
    assert '/local.properties' in (app/'.gitignore').read_text().splitlines()
    assert '/app/release/' in (app/'.gitignore').read_text().splitlines()
    assert (app/'local.properties').read_text().strip().endswith(r'sdk.dir=D\:\\Android\\SDK')
    asset=android/'src/main/assets'
    subprocess.run(['node','--check',asset/'app.js'],check=True)
    en=(asset/'app.js').read_text()
    entries=Entries()
    entries.feed((asset/'index.html').read_text())
    assert [v for _,v in entries.versions[:3]]==['v0.0.18','v0.0.18','v0.0.17']
    assert len(entries.versions)==len(set(entries.versions))+1
    for i,(key,text) in enumerate(entries.keys[:3],1):
        assert key==f'changelog018_{i}'
        values=re.findall(r'^\s*'+key+r": '(.+)',",en,re.M)
        assert len(values)==2 and values[0]==text and re.search('[가-힣]',values[1])
    cpp=android/'src/main/cpp'
    units=re.findall(r'^\s*([\w./]+\.cpp)\s*$',(cpp/'core_sources.cmake').read_text(),re.M)
    assert units.count('mono/decay.cpp')==1 and len(units)==len(set(units))
    for file in ('mono/decay.cpp','mono/mono_engine.cpp','mono/mono_engine.hpp','mono/strobe.cpp','mono/scoring.cpp','mono/octave_decision.cpp'):
        assert not re.search('[가-힣]',(cpp/file).read_text())
    assert not list(app.rglob('*.ipp'))
    print('Release and history OK,',len(entries.versions)-1,'versions,',len(units),'translation units')
    if not debug:return
    root=Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory()as tmp:
        exe=Path(tmp)/'trace'
        cmd=['g++','-std=c++17','-DMODEL110_DEVICE_TRACE','-O1','-g0','-Wall','-Wextra','-Werror','-fno-math-errno',
             '-I'+str(cpp),*[cpp/unit for unit in units],'device_trace.cpp',root/'tests/real/play.cpp','-pthread','-o',exe]
        subprocess.run(cmd,cwd=cpp,check=True)
        pcm=Path(tmp)/'silence.f32'
        pcm.write_bytes(bytes(48000*4))
        lines=subprocess.check_output([exe,'48000','standard',pcm],text=True).splitlines()
        assert len(lines)>40 and all(t.split(',')[1]=='0'for t in lines[1:]if t)
        print('Debug observer and silent host input OK,',len([x for x in lines if x])-1,'hops')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('app',type=Path)
    parser.add_argument('--debug',action='store_true')
    a=parser.parse_args()
    verify(a.app.resolve(),a.debug)
