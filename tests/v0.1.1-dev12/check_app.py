"""Verify the development label and audit the package against the previous inventory."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys

dev = Path(__file__).resolve().parents[2]
app = Path(sys.argv[1]).resolve()
before = dev / 'validation/v0.1.1-dev11/build/dev11.sha256'
inventory = {p.removeprefix('./'): h for h,p in
             (line.split('  ',1) for line in before.read_text().splitlines())}
mono = 'app/src/main/cpp/mono/'
expected = {mono + f for f in ['strobe.cpp', 'mono_engine.hpp', 'mono_engine.cpp']}
labels = {'app/build.gradle': b'versionName "0.1.1-dev12"',
          'app/src/main/assets/index.html': b'm90-version-pill font-mono-num">v0.1.1-dev12<'}
expected.add('app/src/main/cpp/core_sources.cmake')
extra = {mono + f for f in ('partial_motion.hpp','partial_motion.cpp')}
actual = {str(f.relative_to(app)) for f in app.rglob('*') if f.is_file()}
assert actual == set(inventory) | extra
assert len(actual) == 97
inventory.update({k:None for k in extra})
expected |= extra
changed = set()
rows = []
for path, digest in sorted(inventory.items()):
    data = (app/path).read_bytes()
    rows.append(hashlib.sha256(data).hexdigest() + '  ./' + path)
    if path in labels:
        new = labels[path]
        assert data.count(new) == 1
        data = data.replace(new, new.replace(b'dev12', b'dev11'))
    if hashlib.sha256(data).hexdigest() != digest:
        changed.add(path)
assert changed == expected, changed
gradle = (app/'app/build.gradle').read_text()
assert re.search('^ *versionCode 19$', gradle, re.M)
html = (app/'app/src/main/assets/index.html').read_text()
js = app/'app/src/main/assets/app.js'
assert html.count('data-i18n="changelog') == 1 and html.count('m90-changelog-ver ') == 1
assert 'm90-changelog-ver font-mono-num">v0.1.0<' in html
assert {'/app/release/','/local.properties'} <= set((app/'.gitignore').read_text().splitlines())
subprocess.run(['node','--check',js],check=True)
subprocess.run(['node',dev/'tests/release19/history.cjs',app],check=True)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text('\n'.join(rows)+'\n')
print(len(rows),'source files checked. Closed test history unchanged. Changes:')
print('\n'.join(sorted(changed | labels.keys())))
