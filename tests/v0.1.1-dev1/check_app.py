"""Check the two allowed differences against the closed-test r3 source inventory."""
from pathlib import Path
import hashlib, re, subprocess, sys
dev=Path(__file__).resolve().parents[2]
a=Path(sys.argv[1]).resolve()
def inventory(p):
    return {path.strip().removeprefix('./'):sha for sha,path in (s.split('  ',1) for s in p.read_text().splitlines())}
tag='v0.1.1-dev1'
expected=inventory(dev/'validation'/tag/'build/release-r3.sha256')
older=inventory(dev/'validation/v0.1.0/app-files.sha256')
assert set(older)==set(expected)
assert {p for p in expected if older[p]!=expected[p]}=={'app/src/main/assets/app.js','app/src/main/assets/index.html'}
updates={'app/build.gradle':(b'versionName "0.1.1-dev1"',b'versionName "0.1.0"'),
         'app/src/main/assets/index.html':(b'm90-version-pill font-mono-num">v0.1.1-dev1<',b'm90-version-pill font-mono-num">v0.1.0<')}
for path,checksum in expected.items():
    data=(a/path).read_bytes()
    if path in updates:
        new,old=updates[path]
        assert data.count(new)==1
        data=data.replace(new,old)
    assert hashlib.sha256(data).hexdigest()==checksum,path
gradle=(a/'app/build.gradle').read_text()
assert re.search('^ *versionCode 19$',gradle,re.M)
html=(a/'app/src/main/assets/index.html').read_text()
js=a/'app/src/main/assets/app.js'
assert html.count('data-i18n="changelog')==1 and html.count('m90-changelog-ver ')==1
assert 'm90-changelog-ver font-mono-num">v0.1.0<' in html
assert re.findall("changelog0100_1: '([^']+)'",js.read_text())==['First closed test launched','첫 비공개 테스트 시작']
assert {'/app/release/','/local.properties'}<=set((a/'.gitignore').read_text().splitlines())
subprocess.run(['node','--check',js],check=True)
subprocess.run(['node',dev/'tests/release19/history.cjs',a],check=True)
print(len(expected),'r3 files verified, only versionName and the current version pill changed.')
