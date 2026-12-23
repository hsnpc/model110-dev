"""Audit one assembled dev16 APK. Requires Android Build Tools and readelf in PATH."""
import hashlib, re, subprocess, sys, tempfile, zipfile
from pathlib import Path

app, apk = [Path(p).resolve() for p in sys.argv[1:3]]
variant = sys.argv[3]
assert variant in ('debug', 'release')
main = app / 'app/src/main'
expected_version = re.search(r'versionName "([^"]+)"', (app / 'app/build.gradle').read_text()).group(1)
print(variant, apk.name, 'sha256', hashlib.sha256(apk.read_bytes()).hexdigest())

def inspect(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT)

info = inspect('aapt2', 'dump', 'badging', apk)
for part in ["name='com.model110.tuner'", "versionName='" + expected_version + "'", "versionCode='19'", "minSdkVersion:'26'", "targetSdkVersion:'36'", "launchable-activity: name='com.model110.tuner.MainActivity'"]:
    assert part in info, part
assert ('application-debuggable' in info) == (variant == 'debug')
print(info.splitlines()[0])
inspect('zipalign', '-P', '16', '-c', '4', apk)
print('ZIP alignment passed')
if variant == 'debug':
    print(inspect('apksigner', 'verify', '--verbose', apk).strip())
abis = {'arm64-v8a': 'AArch64', 'armeabi-v7a': 'ARM', 'x86_64': 'X86-64'}
symbols = set(re.findall(r'native \w+ (native\w+)\(', (main/'java/com/model110/tuner/MainActivity.java').read_text()))
if variant == 'release':
    symbols -= {'nativeTraceWeb', 'nativeTraceCommand'}
with zipfile.ZipFile(apk) as z, tempfile.TemporaryDirectory() as tmp:
    assert z.testzip() is None
    assert {n for n in z.namelist() if n.startswith('lib/')} == {f'lib/{abi}/lib{lib}.so' for abi in abis for lib in ('tuner110', 'c++_shared', 'oboe')}
    assert z.read('classes.dex').startswith(b'dex\n')
    for asset in (main / 'assets').rglob('*'):
        if asset.is_file():
            assert z.read(asset.relative_to(main).as_posix()) == asset.read_bytes(), asset
    print('DEX present. Compressed archive and packaged WebView assets verified')
    for abi, machine in abis.items():
        for lib in ('tuner110', 'c++_shared', 'oboe'):
            file = Path(tmp) / 'lib.so'
            file.write_bytes(z.read(f'lib/{abi}/lib{lib}.so'))
            header = inspect('readelf', '-h', file)
            assert machine in header, (abi, lib)
            seg = inspect('readelf', '-lW', file)
            aligns = {int(line.split()[-1], 16) for line in seg.splitlines() if line.lstrip().startswith('LOAD ')}
            assert aligns and (abi == 'armeabi-v7a' or min(aligns) >= 16384), (abi, lib, aligns)
            print(abi, lib, 'ELF minimum LOAD alignment', min(aligns))
            if lib == 'tuner110':
                exported = set(re.findall(r'Java_com_model110_tuner_MainActivity_(native\w+)', inspect('readelf', '--dyn-syms', '-W', file)))
                assert symbols == exported, (symbols - exported, exported - symbols)
                print(abi, 'JNI exports verified', len(symbols))
print('PASS', variant)
