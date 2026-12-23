"""Compare two dev16 debug APKs and verify final Release APK/AAB native consistency."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import csv, sys
old_path,new_path,release_path,bundle_path=map(Path,sys.argv[1:])
keys=['armeabi-v7a','arm64-v8a','x86_64']
libs=['tuner110','oboe','c++_shared']
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow(['abi','lib','changed_debug','debug_sha256','release_sha256','bundle_sha256','same_release_bundle'])
digest=lambda z,f:sha256(z.read(f)).hexdigest()
with ZipFile(old_path) as old, ZipFile(new_path) as new, ZipFile(release_path) as release, ZipFile(bundle_path) as bundle:
    for abi in keys:
        for lib in libs:
            name=f'lib/{abi}/lib{lib}.so'
            prior=digest(old,name)
            current=digest(new,name)
            optimized=digest(release,name)
            packaged=digest(bundle,'base/'+name)
            diff=prior!=current
            writer.writerow([abi,lib,int(diff),current,optimized,packaged,int(optimized==packaged)])
            assert diff==(lib=='tuner110')
            assert optimized==packaged
    assert not any(f.startswith('META-INF/') and f.endswith(('.RSA','.DSA','.EC')) for z in [release,bundle] for f in z.namelist())
