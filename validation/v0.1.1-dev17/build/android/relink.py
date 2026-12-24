"""Check Ninja compilation and link identity for the frozen MONO update."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import csv
import re
import subprocess
import sys


def build_id(path):
    notes = subprocess.check_output(['readelf','-n',path], text=True)
    return re.search(r'Build ID: ([0-9a-f]+)',notes).group(1)


app=Path(sys.argv[1]).resolve()
manifest=Path(__file__).with_name('dev17.sha256')
expected={name.removeprefix('./'):h for h,name in (line.split('  ',1) for line in manifest.read_text().splitlines())}
for name,h in expected.items():
    if name!='local.properties':
        assert sha256((app/name).read_bytes()).hexdigest()==h,name
src=app/'app/src/main/cpp/mono/settling.cpp'
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow(['build','abi','settling_sha256','object_sha256','seconds_after_source',
                 'linked_build_id','apk_build_id','bundle_build_id'])
out=app/'app/build/outputs'
with TemporaryDirectory() as tmp, ZipFile(out/'bundle/release/app-release.aab') as bundle:
    for variant,apk in [('Debug','debug/app-debug.apk'),('RelWithDebInfo','release/app-release-unsigned.apk')]:
        with ZipFile(out/'apk'/apk) as package:
            for abi in ['arm64-v8a','armeabi-v7a','x86_64']:
                obj,=(app/'app/.cxx'/variant).glob(f'*/{abi}/CMakeFiles/tuner110_core.dir/mono/settling.cpp.o')
                lib,=(app/'app/build/intermediates/cxx'/variant).glob(f'*/obj/{abi}/libtuner110.so')
                assert src.stat().st_mtime_ns <= obj.stat().st_mtime_ns <= lib.stat().st_mtime_ns
                path=f'lib/{abi}/libtuner110.so'
                packed=Path(tmp)/'packaged.so'
                packed.write_bytes(package.read(path))
                actual=build_id(packed)
                linked=build_id(lib)
                assert linked==actual
                embedded=''
                if variant=='RelWithDebInfo':
                    packed.write_bytes(bundle.read('base/'+path))
                    embedded=build_id(packed)
                    assert linked==embedded
                writer.writerow([variant,abi,sha256(src.read_bytes()).hexdigest(),
                                 sha256(obj.read_bytes()).hexdigest(),
                                 round(obj.stat().st_mtime-src.stat().st_mtime,3),
                                 linked,actual,embedded])
