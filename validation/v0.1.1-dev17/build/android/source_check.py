"""Check a clean dev17 app tree against the two archived source manifests."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

app, kit = (Path(p).resolve() for p in sys.argv[1:])
assets = app / 'app/src/main/assets'
mono = 'app/src/main/cpp/mono/'
labels = {
    'app/build.gradle': b'versionName "0.1.1-dev17"',
    'app/src/main/assets/index.html': b'm90-version-pill font-mono-num">v0.1.1-dev17<',
}


def read_manifest(path):
    return {name.removeprefix('./'): digest for digest, name in
            (line.split('  ', 1) for line in path.read_text().splitlines())}


def digest(data):
    return sha256(data).hexdigest()


previous = read_manifest(kit / 'validation/v0.1.1-dev16/build/android/dev16.sha256')
expected = read_manifest(Path(__file__).with_name('dev17.sha256'))
files = {p.relative_to(app).as_posix() for p in app.rglob('*')
         if p.is_file() and '.git' not in p.relative_to(app).parts}
assert not (files - expected.keys()), sorted(files - expected.keys())
for name in previous.keys() - expected.keys():
    assert name.startswith(mono) or name == 'local.properties', name
    print('Removed', name)
for name, digest17 in sorted(expected.items()):
    if name == 'local.properties' and name not in files:
        print('Ignored absent local SDK path')
        continue
    path = app / name
    assert path.is_file() and not path.is_symlink(), name
    data = path.read_bytes()
    if name == 'gradlew.bat':
        data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    assert digest(data) == digest17, name
    if name in labels:
        label = labels[name]
        assert data.count(label) == 1, name
        data = data.replace(label, label.replace(b'dev17', b'dev16'))
        print('Version label', name)
    if digest(data) != previous.get(name):
        assert name.startswith(mono), name
        print('Modified' if name in previous else 'Added', name, digest17)

assert re.search(r'^ *versionCode 19$', (app/'app/build.gradle').read_text(), re.M)
html = (assets/'index.html').read_text()
assert html.count('data-i18n="changelog') == html.count('m90-changelog-ver ') == 1
assert 'm90-changelog-ver font-mono-num">v0.1.0<' in html
assert {'/app/release/', '/local.properties'} <= set((app/'.gitignore').read_text().splitlines())
print('Verified', len(files), 'files, versionCode 19 and public release 0.1.0', flush=True)
subprocess.run(['node', '--check', assets/'app.js'], check=True)
subprocess.run(['node', kit/'tests/release19/history.cjs', app], check=True)
print('PASS dev17 source and UI handlers')
