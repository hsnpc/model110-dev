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

CODE = 14
VERSION = f'0.0.{CODE}'
EXPECTED_JAR = '497c8c2a7e5031f6aa847f88104aa80a93532ec32ee17bdb8d1d2f67a194a9c7'
ASSETS = 'app/src/main/assets'
CPP = 'app/src/main/cpp'


def check_bindings(java, jni, package):
    # The bridge uses non-overloaded static methods and scalar/String parameters.
    types = dict(boolean='jboolean', int='jint', long='jlong', float='jfloat',
                 double='jdouble', String='jstring', void='void')
    signatures = {}
    declarations = re.findall(r'\bstatic native (\w+) (\w+)\(([^)]*)\);', java)
    for result, name, args in declarations:
        assert name not in signatures
        params = [types[arg.split()[0]] for arg in args.split(',') if arg.strip()]
        signatures[name] = [types[result], 'JNIEnv*', 'jclass', *params]
    pattern = r'JNIEXPORT\s+(\w+)\s+JNICALL\s+Java_' + package.replace('/', '_')
    exports = re.findall(pattern + r'_MainActivity_(\w+)\(([^)]*)\)', jni)
    assert signatures and len(exports) == len(signatures)
    assert set(signatures) == {name for _, name, _ in exports}
    for result, name, args in exports:
        actual = [result, *(arg.split()[0] for arg in args.split(','))]
        assert signatures[name] == actual, (name, signatures[name], actual)
    return signatures


def check_project(root):
    app = root / 'app'
    src = app / 'src/main'
    gradle = (app / 'build.gradle').read_text()
    for key, value in (("compileSdk", 36), ("targetSdk", 36), ("minSdk", 26)):
        assert re.findall(r"\b"+key+r"\s+(\d+)", gradle) == [str(value)]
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
    assert apk_id == "com.model110.tuner"
    package = apk_id.replace('.', '/')
    java = (src / 'java' / package / 'MainActivity.java').read_text()
    if 'BuildConfig.DEBUG' in java:
        assert re.search(r'\bbuildFeatures\s*\{[^}]*\bbuildConfig\s+true\b', gradle)
    jni = (root / CPP / 'android_jni_bridge.cpp').read_text()
    bindings = check_bindings(java, jni, package)
    assets = root / ASSETS
    for name in ('app.js', 'presets.js'):
        subprocess.run(['node', '--check', str(assets / name)], check=True)
    html = (assets / 'index.html').read_text()
    assert re.findall(r'm90-version-pill[^>]*>(v[\d.]+)<', html) == ['v' + VERSION]
    labels = re.findall(r'm90-changelog-ver[^>]*>(v[\d.]+)<', html)
    assert labels == [f'v0.0.{i}' for i in range(CODE, 0, -1)]
    digests = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in [app / 'build.gradle', assets / 'index.html', assets / 'app.js', assets / 'styles.css']}
    return dict(input_sha256=digests, versionName=VERSION, versionCode=CODE, applicationId=apk_id,
                xml_files_parsed=len(xml_files), matching_jni_names=len(bindings),
                jni_source_signatures=bindings,
                wrapper_sha256=EXPECTED_JAR, node_syntax=['app.js', 'presets.js'], release_entries=labels)


def check_history(snapshot, work, render):
    # Keep the v0.0.7 tests reproducible. Update only their release expectations
    # in temporary scripts before running them with a disposable app snapshot.
    original = Path(__file__).resolve().parents[1] / 'history'
    source = (original / 'check_history.cjs').read_text()
    prefix = f'changelog{CODE:03d}_'
    source = source.replace(r'versionCode\s+7', rf'versionCode\s+{CODE}')
    source = source.replace(r'0\.0\.7', re.escape(VERSION))
    source = source.replace('[7,6,5,4,3,2,1]', str(list(range(CODE, 0, -1))))
    source = source.replace('seven releases', f'{CODE} releases')
    source += """
const prefix = '__PREFIX__';
const keys = entries.map(m => m[1]).filter(k => k.startsWith(prefix));
assert.ok(keys.length > 0, 'Current release notes missing');
assert.deepEqual(keys, keys.map((_, i) => prefix + (i + 1)));
const current = {};
for (const lang of ['en','ko']) {
  assert.deepEqual(Object.keys(dictionary[lang]).filter(k => k.startsWith(prefix)), keys);
  current[lang] = keys.map(k => dictionary[lang][k]);
}
console.log('PASS ' + keys.length + ' new entries in both languages');
console.log(JSON.stringify(current));
""".replace('__PREFIX__', prefix)
    script = work / 'check.cjs'
    script.write_text(source)
    result = subprocess.check_output(['node', script, snapshot], text=True)
    lines = result.splitlines()
    report = dict(node=lines[:-1], current_notes=json.loads(lines[-1]))
    if render:
        script = work / 'check.sh'
        template = (original / 'check_history_qt.sh').read_text()
        template = template.replace('v0.0.7', 'v' + VERSION)
        template = template.replace("singleShot(20000,", "singleShot(360000,").replace("timeout 60 ", "timeout 510 ")
        # Require the first release block to render all strings from the selected locale.
        start = template.index("&& e('aboutHistoryView').querySelector('[data-i18n=")
        end = template.index("    e('btnAboutBack').click();", start)
        expected = json.dumps(report['current_notes'], ensure_ascii=False)
        template = template[:start] + """
      && JSON.stringify(Array.from(e('aboutHistoryView').querySelector('.m90-changelog-entry')
          .querySelectorAll('li'), li => li.textContent)) === JSON.stringify((__EXPECTED__)[lang]);
""".replace('__EXPECTED__', expected) + template[end:]
        script.write_text(template)
        stdout = subprocess.check_output(['bash', script, snapshot], text=True)
        rows = [json.loads(s[5:]) for s in stdout.splitlines() if s.startswith('PASS ')]
        assert len(rows) == 4 and all(r['newest'] == 'v' + VERSION for r in rows)
        assert {(r['lang'], r['appMode']) for r in rows} == {
            (lang, mode) for lang in ('en','ko') for mode in ('basic','pro')}
        report['qt_webengine'] = rows
    return report


def check_portable(src, work):
    cxx = os.environ.get('CXX','g++')
    flags = ['-std=c++17','-O3','-fPIC','-fno-math-errno','-Wall','-Wextra','-Werror']
    names = re.findall(r'^\s*([\w/]+\.cpp)\s*$', (src / 'core_sources.cmake').read_text(), re.M)
    assert len(set(names)) == len(names)
    platform = {'android_jni_bridge.cpp', 'device_trace.cpp'}
    cmake = (src / 'CMakeLists.txt').read_text()
    assert '$<$<CONFIG:Debug>:device_trace.cpp>' in cmake
    assert set(names).isdisjoint(platform)
    assert set(names) | platform == {str(p.relative_to(src)) for p in src.rglob('*.cpp')}
    out = work / 'portable.so'
    subprocess.run([cxx, *flags, '-I.', '-shared', *names, '-pthread', '-Wl,--no-undefined',
                    '-Wl,-z,max-page-size=16384', '-o', str(out)], cwd=src, check=True)
    return dict(platform='Linux host', compiler=subprocess.check_output([cxx,'--version'], text=True).splitlines()[0],
                flags=flags, sources=len(names), link='pass', excluded_sources=sorted(platform),
                scope='Portable DSP core only, JNI, Android debug tracing and Oboe excluded')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, default=Path(__file__).resolve().parents[3] / 'InstrumentTuner110_Android')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--qt', action='store_true')
    parser.add_argument('--java', action='store_true', help='Parse Java sources with the JDK compiler')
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
        if args.java:
            files = sorted((snapshot / 'app/src/main/java').rglob('*.java'))
            checker = Path(__file__).with_name('CheckSyntax.java')
            detail = subprocess.check_output(['java', checker, *files], text=True)
            report['java_syntax'] = detail.strip()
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
