"""Check all frame data, including recovered harmonics, with live changes and resets."""
from pathlib import Path
import argparse, csv, json, os, subprocess, sys, tempfile
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'thirds'))
from thirds import pcm

def probe(app, build, work):
    exe = work / 'probe'
    subprocess.run([os.environ.get('CXX','g++'), '-O2', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                    '-I' + str(app / 'app/src/main/cpp'), here/'probe.cpp', build/'core.a',
                    '-pthread', '-o', exe], check=True)
    frames = {}
    for rate in (44100, 48000):
        wave = work / 'wave.f32'
        pcm(351, rate, 'swell').tofile(wave)
        result = subprocess.run([exe, str(rate), wave], capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr)
        sizes = [int(s) for s in result.stderr.split()]
        for row in csv.reader(result.stdout.splitlines()):
            frames[(rate, *row[:4])] = row[4:]
    checks = 0
    for (rate, mode, strong, reset, sample), row in frames.items():
        if reset == '1' and row[0] == '0':
            assert frames[rate, mode, strong, '0', sample] == row, (mode, strong, sample)
            checks += 1
    return frames, dict(mono_bytes=sizes[0], lockin_bytes=sizes[1], reset_equal=checks)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('old_app','old_build','app','build','output'):
        p.add_argument('--'+name.replace('_','-'), type=Path, required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        old, info9 = probe(a.old_app, a.old_build, Path(tmp))
        new, info10 = probe(a.app, a.build, Path(tmp))
    assert old.keys() == new.keys()
    totals = {}
    for mode in ('live','locked','preset','pickup'):
        keys = [k for k in new if k[1] == mode]
        changed = [k for k in keys if old[k] != new[k]]
        if mode == 'live':
            assert changed
        else:
            assert not changed
        totals[mode] = dict(frames=len(keys), changed=len(changed),
                            references_changed=sorted({int(new[k][1]) for k in changed}))
    report = dict(v009=info9, v010=info10, checks=totals)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2)+'\n')
    print(report)

if __name__ == '__main__':
    main()
