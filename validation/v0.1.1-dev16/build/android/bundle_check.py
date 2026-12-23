"""Check release AAB contents without installing or signing a package."""
import hashlib, sys, zipfile
from pathlib import Path

app, bundle = [Path(p).resolve() for p in sys.argv[1:3]]
print(bundle.name, 'sha256', hashlib.sha256(bundle.read_bytes()).hexdigest())
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    entries = set(z.namelist())
    assert {'base/dex/classes.dex','BundleConfig.pb','base/manifest/AndroidManifest.xml','base/resources.pb'} <= entries
    assert {f for f in entries if f.startswith('base/lib/')} == {f'base/lib/{abi}/lib{lib}.so' for abi in ('arm64-v8a', 'armeabi-v7a', 'x86_64') for lib in ('oboe', 'tuner110', 'c++_shared')}
    assets = app/'app/src/main/assets'
    for p in assets.rglob('*'):
        if p.is_file():
            assert z.read('base/assets/' + p.relative_to(assets).as_posix()) == p.read_bytes()
print('PASS release bundle archive, manifest, DEX, resources, native libraries and WebView assets')
