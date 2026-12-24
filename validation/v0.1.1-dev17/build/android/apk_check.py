"""Audit one assembled dev17 APK. Requires Android Build Tools and readelf in PATH."""
import hashlib, re, subprocess, sys, tempfile, zipfile
from pathlib import Path

app, apk = [Path(p).resolve() for p in sys.argv[1:3]]
variant = sys.argv[3]
assert variant in ('debug', 'release')
main = app / 'app/src/main'
expected_version = re.search(r'versionName "([^"]+)"', (app / 'app/build.gradle').read_text()).group(1)
assert expected_version in ('0.1.1-dev16', '0.1.1-dev17')
print(variant, apk.name, 'sha256', hashlib.sha256(apk.read_bytes()).hexdigest())

def inspect(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT)

info = inspect('aapt2', 'dump', 'badging', apk)
for part in ["name='com.model110.tuner'", "versionName='" + expected_version + "'", "versionCode='19'", "minSdkVersion:'26'", "targetSdkVersion:'36'", "launchable-activity: name='com.model110.tuner.MainActivity'"]:
    assert part in info, part
assert ('application-debuggable' in info) == (variant == 'debug')
print(info.splitlines()[0])
permissions = set(re.findall(r"^uses-permission: name='([^']+)'", info, re.M))
assert permissions == {'android.permission.MODIFY_AUDIO_SETTINGS', 'android.permission.RECORD_AUDIO'}, permissions
print('Permissions', *sorted(permissions))
inspect('zipalign', '-P', '16', '-c', '4', apk)
print('ZIP alignment passed')
verify = ['apksigner', '-J-enable-native-access=ALL-UNNAMED', 'verify', '--verbose', apk]
if variant == 'debug':
    print(inspect(*verify).strip())
else:
    result = subprocess.run(verify, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    assert result.returncode and 'DOES NOT VERIFY' in result.stdout, result.stdout
    assert b'APK Sig Block 42' not in apk.read_bytes()
    print('Unsigned release APK confirmed')
abis = {'arm64-v8a': 'AArch64', 'armeabi-v7a': 'ARM', 'x86_64': 'X86-64'}
source = (main/'java/com/model110/tuner/MainActivity.java').read_text()
symbols = set(re.findall(r'native \w+ (native\w+)\(', source))
bridges = set(re.findall(r'@JavascriptInterface\s+public \w+ (\w+)\(', source))
if variant == 'release':
    symbols -= {'nativeTraceWeb', 'nativeTraceCommand'}
    bridges -= {'observe'}
dex = subprocess.check_output(['dexdump', '-a', apk]).decode('utf-8', errors='replace')
annotated = set(re.findall(r"Annotations on method #\d+ '(\w+)'\s+VISIBILITY_RUNTIME Landroid/webkit/JavascriptInterface;", dex))
assert annotated == bridges, (bridges - annotated, annotated - bridges)
declared = set(re.findall(r"\(in Lcom/model110/tuner/MainActivity;\)\s+name\s+: '(native\w+)'\s+type\s+: '[^']+'\s+access\s+: [^\n]+NATIVE\b", dex))
assert declared == symbols, (symbols - declared, declared - symbols)
print('DEX native methods', len(declared), 'runtime JavascriptInterface methods', len(annotated))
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
            minimum = 4096 if abi == 'armeabi-v7a' and lib == 'c++_shared' else 16384
            assert aligns and min(aligns) >= minimum, (abi, lib, aligns)
            print(abi, lib, 'ELF minimum LOAD alignment', min(aligns))
            if lib == 'tuner110':
                exported = set(re.findall(r'Java_com_model110_tuner_MainActivity_(native\w+)', inspect('readelf', '--dyn-syms', '-W', file)))
                assert symbols == exported, (symbols - exported, exported - symbols)
                print(abi, 'JNI exports verified', len(symbols))
print('PASS', variant)
