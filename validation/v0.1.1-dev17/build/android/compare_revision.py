"""Compare two APK builds and verify Release APK/AAB native consistency."""
import csv
import hashlib
import re
import sys
import subprocess
import tempfile
from zipfile import ZipFile


def digest(archive, name):
    return hashlib.sha256(archive.read(name)).hexdigest()


def content_digest(archive, name):
    """Compare executable and read-only data independently of build IDs and debug info."""
    image = archive.read(name)
    with tempfile.NamedTemporaryFile() as shared_object:
        shared_object.write(image)
        shared_object.flush()
        listing = subprocess.check_output(['readelf', '-SW', shared_object.name], text=True)
    fingerprint = hashlib.sha256()
    for section in ('text', 'rodata'):
        region = re.search(r'\]\s+\.' + section + r'\s+PROGBITS\s+\w+\s+(\w+)\s+(\w+)', listing)
        assert region, (section, name)
        start, size = (int(x, 16) for x in region.groups())
        assert size > 0 and start + size <= len(image), name
        fingerprint.update(size.to_bytes(8, 'big'))
        fingerprint.update(image[start:start + size])
    return fingerprint.hexdigest()


writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow(['abi', 'lib', 'dev16_debug_sha256', 'dev17_debug_sha256', 'changed_debug',
                 'dev16_release_sha256', 'dev17_release_sha256', 'changed_release',
                 'dev17_bundle_sha256', 'same_release_bundle', 'dev16_debug_content',
                 'dev17_debug_content', 'dev16_release_content', 'dev17_release_content'])
old_debug, new_debug, old_release, new_release, bundle = sys.argv[1:]
with ZipFile(old_debug) as d16, ZipFile(new_debug) as d17, ZipFile(old_release) as r16, \
        ZipFile(new_release) as r17, ZipFile(bundle) as aab:
    for archive in r17, aab:
        assert not any(re.fullmatch(r'META-INF/[^/]+\.(RSA|DSA|EC)', f)
                       for f in archive.namelist())
    for abi in 'armeabi-v7a', 'arm64-v8a', 'x86_64':
        for lib in 'tuner110', 'oboe', 'c++_shared':
            name = f'lib/{abi}/lib{lib}.so'
            prev_d, curr_d, prev_r, curr_r = [digest(a, name) for a in (d16, d17, r16, r17)]
            packaged = digest(aab, 'base/' + name)
            contents = [content_digest(a, name) for a in (d16, d17, r16, r17)]
            writer.writerow([abi, lib, prev_d, curr_d, int(prev_d != curr_d),
                             prev_r, curr_r, int(prev_r != curr_r),
                             packaged, int(packaged == curr_r), *contents])
            assert (prev_d != curr_d) == (prev_r != curr_r) == (lib == 'tuner110')
            assert (contents[0] != contents[1]) == (contents[2] != contents[3]) == (lib == 'tuner110')
            assert packaged == curr_r
    assert r17.read('classes.dex') == aab.read('base/dex/classes.dex')
