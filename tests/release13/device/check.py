"""Host checks for the debug-only numeric trace. No Android runtime or microphone required."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
app = Path(sys.argv[1]).resolve() / 'app'
src = app / 'src/main'
cpp = src / 'cpp'
cmake = (cpp / 'CMakeLists.txt').read_text()
assert '$<$<CONFIG:Debug>:MODEL110_DEVICE_TRACE>' in cmake
assert '$<$<CONFIG:Debug>:device_trace.cpp>' in cmake
java = (src / 'java/com/model110/tuner/MainActivity.java').read_text()
assert 'buildConfig true' in (app / 'build.gradle').read_text()
assert 'if (BuildConfig.DEBUG) webView.addJavascriptInterface(new TraceBridge()' in java
assert 'if (BuildConfig.DEBUG && args != null)' in java
jni = (cpp / 'android_jni_bridge.cpp').read_text()
callback = jni.split('onAudioReady(')[-1].split('onErrorAfterClose(')[0]
assert 'device_trace' not in callback
# Compile the serializer in isolation from Oboe and the Android runtime.
serializer = jni.split('#include <oboe/Oboe.h>')[1].split('inline float applySmoothPreGainBlock')[0]
serializer = serializer.split('bool extractJsonString')[0] + 'const char* modeToJson' + serializer.split('const char* modeToJson')[1]
with tempfile.TemporaryDirectory() as temp:
    test = Path(temp) / 'test.cpp'
    test.write_text('#include "tuner.hpp"\n' + serializer + '\n}\n' + (here / 'native.cpp').read_text())
    for debug in (False, True):
        # Exercise the Android-independent Java dispatch with a minimal Activity stand-in.
        java_trace = java[java.index('    private static native String nativeTraceCommand'):
                          java.index('    @SuppressLint("SetJavaScriptEnabled")')]
        java_test = Path(temp) / 'MainActivity.java'
        java_test.write_text('''import java.io.*;
@interface JavascriptInterface {}
class Activity {
    public void dump(String prefix, FileDescriptor fd, PrintWriter writer, String[] args) {}
}
class BuildConfig { static final boolean DEBUG = ''' + str(debug).lower() + '''; }
public class MainActivity extends Activity {
''' + java_trace + '}')
        subprocess.run(['java', 'com.sun.tools.javac.Main', '-source', '17', '-target', '17', '-Xlint:-options', java_test], check=True)
        bytecode = (Path(temp) / 'MainActivity.class').read_bytes()
        assert (b'model110-start' in bytecode) == debug
        assert (b'model110-dump' in bytecode) == debug
        assert (b'model110-clear' in bytecode) == debug
        flags = ['-DMODEL110_DEVICE_TRACE'] if debug else []
        cmd = ['g++', '-std=c++17', '-Wall', '-Wextra', '-pthread', '-I', cpp, *flags]
        obj = Path(temp) / 'transport.o'
        subprocess.run([*cmd, '-c', cpp / 'realtime_tuner.cpp', '-o', obj], check=True)
        assert ('device_trace' in subprocess.check_output(['nm', '-C', obj], text=True)) == debug
        binary = Path(temp) / 'check'
        subprocess.run([*cmd, test, *([cpp / 'device_trace.cpp'] if debug else []), '-o', binary], check=True)
        lines = subprocess.check_output([binary], text=True).splitlines()
        if not debug:
            baseline, = lines
            continue
        assert lines[0] == baseline
        frame = json.loads(lines[1])
        assert frame.pop('traceSession') == 1 and frame == json.loads(baseline)
        assert lines[2] == 'MODEL110 total=5 overwritten=0'
        rows = list(csv.DictReader(lines[3:9]))
        assert ''.join(r['stage'] for r in rows) == 'PJARH'
        assert [r['seq'] for r in rows] == ['9','9','9','9','10']
        assert all(int(a['us']) <= int(b['us']) for a,b in zip(rows, rows[1:]))
        fields = ['input','center','queued','dropped','device','rate','gain','hz','h1','c1']
        assert [float(rows[0][k]) for k in fields] == [4576,2048,1456,23,13,48000,2.5,260.24,260.24,0.78]
        assert [rows[3][key] for key in ('accepted_seq','band1_source','band1_bps')] == ['9','1','-2.02']
        assert all(r['band1_source']=='0' for r in rows if r['stage']!='R')
        fixture = Path(temp) / 'example.txt'
        fixture.write_text('ACTIVITY header\n' + '\n'.join('    ' + row for row in lines[2:10]) + '\n')
        export = Path(temp) / 'export.csv'
        summary = json.loads(subprocess.check_output([sys.executable, here / 'inspect_trace.py', fixture,
                             '--near-hz', '260.24', '--csv', export]))
        assert summary['near_published'] == summary['near_readout'] == 1
        assert summary['polls_without_decision'] == summary['polls_without_render'] == 0
        assert summary['publish_to_poll_ms']['n'] == summary['poll_to_draw_ms']['n'] == 1
        assert list(csv.DictReader(export.read_text().splitlines())) == rows
        print('PASS host-side adb text parser, numeric summary and CSV export on simulated dumpsys output')
        assert lines[10] == 'MODEL110 total=4100 overwritten=4'
        assert [int(r['seq']) for r in csv.DictReader(lines[11:-1])] == list(range(5,4101))
        print('PASS Java trace dispatch with Activity stub, Debug-only commands absent from Release bytecode')
        print('PASS transport objects, serializer parity, opt-in, route, gain, publish, hold, poll, JS receipts, stale session, clear, ring wrap')
subprocess.run(['node','--check',src / 'assets/app.js'], check=True)
subprocess.run(['node',here / 'web.cjs',src / 'assets/app.js'], check=True)
