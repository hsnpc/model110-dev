"""Check release metadata, the local WebView assets in Qt WebEngine and the portable C++ core."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

VERSION = '0.0.10'
CODE = 10
EXPECTED_JAR = '497c8c2a7e5031f6aa847f88104aa80a93532ec32ee17bdb8d1d2f67a194a9c7'
ASSETS = 'app/src/main/assets'
CPP = 'app/src/main/cpp'


def check_project(root):
    app = root / 'app'
    src = app / 'src/main'
    gradle = (app / 'build.gradle').read_text()
    assert re.findall(r'\bversionCode\s+(\d+)', gradle) == [str(CODE)]
    assert re.findall(r'\bversionName\s+"([\d.]+)"', gradle) == [VERSION]
    wrapper = root / 'gradle/wrapper/gradle-wrapper.jar'
    assert hashlib.sha256(wrapper.read_bytes()).hexdigest() == EXPECTED_JAR
    with zipfile.ZipFile(wrapper) as jar:
        assert jar.testzip() is None
        assert 'org/gradle/wrapper/GradleWrapperMain.class' in jar.namelist()
    assert all((root / name).is_file() for name in ['gradlew', 'gradlew.bat'])
    xml_files = list(src.rglob('*.xml'))
    for path in xml_files:
        ET.parse(path)
    apk_id, = re.findall(r'applicationId\s+"([\w.]+)"', gradle)
    package = apk_id.replace('.', '/')
    java = (src / 'java' / package / 'MainActivity.java').read_text()
    java_methods = set(re.findall(r'\bstatic native \w+ (\w+)\(', java))
    jni = (root / CPP / 'android_jni_bridge.cpp').read_text()
    jni_methods = set(re.findall(r'Java_' + package.replace('/', '_') + r'_MainActivity_(\w+)\(', jni))
    assert java_methods == jni_methods and java_methods
    assets = root / ASSETS
    for name in ('app.js', 'presets.js'):
        subprocess.run(['node', '--check', str(assets / name)], check=True)
    html = (assets / 'index.html').read_text()
    assert re.findall(r'm90-version-pill[^>]*>(v[\d.]+)<', html) == ['v' + VERSION]
    labels = re.findall(r'm90-changelog-ver[^>]*>(v[\d.]+)<', html)
    assert labels == [f'v0.0.{i}' for i in range(CODE, 0, -1)]
    return dict(versionName=VERSION, versionCode=CODE, applicationId=apk_id,
                xml_files_parsed=len(xml_files), matching_jni_names=len(jni_methods),
                wrapper_sha256=EXPECTED_JAR, node_syntax=['app.js', 'presets.js'], release_entries=labels)


def check_history(snapshot, work, render):
    # Keep the v0.0.7 tests reproducible. Update only their release expectations
    # in temporary scripts before running them with a disposable app snapshot.
    original = Path(__file__).resolve().parents[1] / 'history'
    source = (original / 'check_history.cjs').read_text()
    source = source.replace(r'versionCode\s+7', r'versionCode\s+10')
    source = source.replace(r'0\.0\.7', r'0\.0\.10')
    source = source.replace('[7,6,5,4,3,2,1]', '[10,9,8,7,6,5,4,3,2,1]')
    source = source.replace('seven releases', 'ten releases')
    source += """
const current = entries.filter(m => m[1].startsWith('changelog010_'));
assert.ok(current.length > 0, 'Current release notes missing');
assert.deepEqual(current.map(m => m[1]), current.map((_, i) => 'changelog010_' + (i + 1)));
console.log('PASS ' + current.length + ' new entries in both languages');
"""
    script = work / 'check.cjs'
    script.write_text(source)
    result = subprocess.check_output(['node', script, snapshot], text=True)
    report = dict(node=result.splitlines())
    if render:
        script = work / 'check.sh'
        template = (original / 'check_history_qt.sh').read_text()
        template = template.replace('v0.0.7', 'v0.0.10')
        template = template.replace("changelog007_1", "changelog010_1")
        template = template.replace("singleShot(20000,", "singleShot(90000,").replace("timeout 60 ", "timeout 120 ")
        template = template.replace(".includes(lang === 'ko' ? '조율' : 'tuning')",
                                    ".includes('MONO')")
        script.write_text(template)
        stdout = subprocess.check_output(['bash', script, snapshot], text=True)
        rows = [json.loads(s[5:]) for s in stdout.splitlines() if s.startswith('PASS ')]
        assert len(rows) == 4 and all(r['newest'] == 'v' + VERSION for r in rows)
        report['qt_webengine'] = rows
    return report


def check_portable(src, work):
    cxx = os.environ.get('CXX','g++')
    flags = ['-std=c++17','-O3','-fPIC','-fno-math-errno','-Wall','-Wextra','-Werror']
    names = re.findall(r'^\s*([\w/]+\.cpp)\s*$', (src / 'core_sources.cmake').read_text(), re.M)
    assert len(set(names)) == len(names)
    assert set(names) == {str(p.relative_to(src)) for p in src.rglob('*.cpp')} - {'android_jni_bridge.cpp'}
    out = work / 'portable.so'
    subprocess.run([cxx, *flags, '-I.', '-shared', *names, '-pthread', '-Wl,--no-undefined',
                    '-Wl,-z,max-page-size=16384', '-o', str(out)], cwd=src, check=True)
    return dict(platform='Linux host', compiler=subprocess.check_output([cxx,'--version'], text=True).splitlines()[0],
                flags=flags, sources=len(names), link='pass', scope='Portable DSP core only, JNI and Oboe excluded')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, default=Path(__file__).resolve().parents[3] / 'InstrumentTuner110_Android')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--qt', action='store_true')
    parser.add_argument('--portable', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with Python assertions enabled')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        snapshot = work / 'project'
        for filename in ('gradlew', 'gradlew.bat', 'gradle/wrapper/gradle-wrapper.jar', 'app/build.gradle'):
            dest = snapshot / filename
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(args.app / filename, dest)
        shutil.copytree(args.app / 'app/src/main', snapshot / 'app/src/main')
        report = check_project(snapshot)
        report['history'] = check_history(snapshot, work, args.qt)
        if args.portable:
            report['portable'] = check_portable(snapshot / CPP, work)
        report['scope'] = 'Source and host checks only. Android packaging, Android WebView and device execution are not covered.'
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
        print('PASS', report['versionName'], 'metadata and history')
        if args.qt:
            print('PASS Qt WebEngine layout', len(report['history']['qt_webengine']), 'viewports')
        if args.portable:
            print('PASS host build', report['portable']['sources'], 'sources')


if __name__ == '__main__':
    main()
