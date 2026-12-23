"""Check dev16 against the published dev15 manifest. Run with a clean app project and a developer kit."""
import hashlib, re, subprocess, sys
from pathlib import Path

app, kit = map(lambda s: Path(s).resolve(), sys.argv[1:3])
manifest = kit / 'validation/v0.1.1-dev15/build/dev15.sha256'
original = {p[2:]: h for h, p in (line.split('  ', 1) for line in manifest.read_text().splitlines())}
code = app / 'app/build.gradle'
assets = app / 'app/src/main/assets'
labels = {'app/build.gradle': b'versionName "0.1.1-dev16"', 'app/src/main/assets/index.html': b'm90-version-pill font-mono-num">v0.1.1-dev16<'}
print('Checking release labels, UI, build configuration, and non-MONO sources')
def digest(data):
    return hashlib.sha256(data).hexdigest()
for path, sha in sorted(original.items()):
    if path == 'local.properties':
        if not (app / path).is_file():
            print('Ignoring absent developer-specific local.properties')
        else:
            print('local.properties present. Archived path settings preserved:', digest((app / path).read_bytes()) == sha)
        continue
    data = (app / path).read_bytes()
    if path == 'gradlew.bat':
        data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    if path in labels:
        assert data.count(labels[path]) == 1, path
        data = data.replace(labels[path], labels[path].replace(b'dev16', b'dev15'))
    if digest(data) != sha:
        assert path.startswith('app/src/main/cpp/mono/'), path
        print(f"Changed {path} {digest(data)}")
for p in sorted((app / 'app/src/main').rglob('*')):
    if p.is_file() and p.relative_to(app).as_posix() not in original:
        assert p.is_relative_to(app / 'app/src/main/cpp/mono'), p
        print(f"Added {p.relative_to(app)} {digest(p.read_bytes())}")
assert re.search(r'^ *versionCode 19$', code.read_text(), re.M)
html = (assets / 'index.html').read_text()
assert html.count('data-i18n="changelog') == 1 and html.count('m90-changelog-ver ') == 1
assert 'm90-changelog-ver font-mono-num">v0.1.0<' in html
assert {'/app/release/', '/local.properties'} <= set((app/'.gitignore').read_text().splitlines())
sys.stdout.flush()
subprocess.run(['node', '--check', assets/'app.js'], check=True)
subprocess.run(['node', kit/'tests/release19/history.cjs', app], check=True)
print('Verified versionCode 19, dev16 labels, public release 0.1.0, and archived non-MONO files')
