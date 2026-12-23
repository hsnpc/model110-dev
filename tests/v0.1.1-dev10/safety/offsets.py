"""Measure the actual partial offsets seen by the dev9 plateau branch.

Use a temporary object. Reject the trace if a single public channel differs
from the ordinary dev9 capture on the same PCM.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

from boundary import D, MODES, recorded, generated, sha, save, short

FIELDS = ('end', 'recent', 'lag', 'gate', 'root', 'root_spread', 'fresh',
          'fresh_spread', 'second', 'second_spread', 'second_level',
          'third', 'third_spread', 'third_level')
TRACE = r"""
                std::fprintf(stderr, "%llu,%d", static_cast<unsigned long long>(end), int(recent));
                for (double v : {lag, gate, root.offset, root.spread, fresh.offset, fresh.spread,
                                 secondFit.offset, secondFit.spread, secondFit.level,
                                 thirdFit.offset, thirdFit.spread, thirdFit.level})
                    std::fprintf(stderr, ",%.17g", v);
                std::fprintf(stderr, "\n");
"""


def observer(app, core, work):
    cpp = app / 'app/src/main/cpp'
    original = (cpp / 'mono/settling.cpp').read_text()
    line = 'const auto thirdFit = localSlope(input_, end, 3 * hz, half);'
    assert original.count(line) == 1
    src = work / 'observer.cpp'
    src.write_text('#include <cstdio>\n' + original.replace(line, line + TRACE))
    obj = work / 'core_29.o'
    copy = work / 'observer.a'
    exe = work / 'observer'
    shutil.copyfile(core, copy)
    common = ['g++', '-O3', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-I' + str(cpp)]
    subprocess.run(common + ['-c', src, '-o', obj], check=True)
    subprocess.run(['ar', 'rcs', copy, obj], check=True)
    driver = D / 'tests/v0.1.1-dev2/continuity/driver.cpp'
    subprocess.run(common + [driver, copy, '-pthread', '-o', exe], check=True)
    return exe


def offsets(app, audio, scratch, dest):
    expected = short.read(scratch / 'boundary/dev9.csv')
    core = scratch / 'dev9/native/core.a'
    digest = (D / 'validation/v0.1.1-dev9/safety/dev9-native.sha256').read_text().split()[0]
    assert sha(core.read_bytes()) == digest

    def measure(task):
        j, mode, meta, pcm = task
        target = expected[j]
        assert mode == target['mode'] and sha(pcm.tobytes()) == target['pcm']
        proc = subprocess.run([exe, str(meta['sr']), str(meta['ref']), mode, 'direct', '0'],
                              input=pcm.tobytes(), capture_output=True, check=True)
        assert sha(proc.stdout) == target['stream']
        rows = []
        for line in proc.stderr.splitlines():
            q = dict(zip(FIELDS, map(float, line.split(b',')), strict=True))
            d2 = q['second'] - q['fresh']
            d3 = q['third'] - q['fresh']
            steady = (q['root_spread'] < .25 and q['fresh_spread'] < .25
                      and abs(q['root'] - q['fresh']) < .25)
            both = min(q['second_level'], q['third_level']) > q['gate']
            allowed = max(abs(d2), abs(d3)) < 1 or (steady and min(abs(d2), abs(d3)) < 1)
            coherent = (not q['recent'] and min(abs(d2),abs(d3)) < 1.
                        and d2*d2+d3*d3 < 2. and max(q['root_spread'],q['fresh_spread']) < .6
                        and max(q['third_spread'],q['second_spread']) < 1.
                        and min(q['second_level'],q['third_level']) > 3.*q['gate'])
            # The engine fits slopes on the decimated ring. Count raw input samples.
            sample = int(q['end']) * max(1, meta['sr'] // 12000)
            assert any(int(line.split(b',', 1)[0]) == sample for line in proc.stdout.splitlines())
            rows.append(dict(id=j, source=meta['source'], scene=meta['scene'], mode=mode,
                             align=meta['align'], order=meta['order'], shift=meta['shift'],
                             ms=(sample / meta['sr'] - meta['lead']) * 1000, **q,
                             d2=d2, d3=d3, norm2=d2*d2+d3*d3, dev9_checks_plateau=int(both and (allowed or coherent)), joint_only=int(both and coherent and not allowed)))
        return rows

    cases = list(recorded(audio)) + list(generated())
    tasks = [(3*i+k, mode, a, pcm) for i, (a, pcm, *_) in enumerate(cases)
             for k, mode in enumerate(MODES)]
    assert len(expected) == len(tasks) == 1044
    with tempfile.TemporaryDirectory() as tmp:
        exe = observer(app, core, Path(tmp))
        with ThreadPoolExecutor(int(os.environ.get('JOBS', '2'))) as pool:
            rows = [r for group in pool.map(measure, tasks) for r in group]
    assert rows
    dest.mkdir(exist_ok=True, parents=True)
    save(dest / 'offsets-dev9.csv', rows)
    print('Identical public streams', len(tasks), 'fit checks', len(rows), 'streams with checks',
          len({r['id'] for r in rows}))


if __name__ == '__main__':
    offsets(*map(Path, sys.argv[1:]))
