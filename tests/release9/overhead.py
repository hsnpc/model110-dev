"""Measure host CPU time for matched direct native-recording replays.

This measures child process CPU time, including the replay driver and CSV
formatting, without counting time a process spends descheduled. It is not
a device CPU, audio thread latency or thermal benchmark.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import resource
import statistics
import subprocess


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('cache', 'old', 'new', 'out'):
        p.add_argument('--' + k, type=Path, required=True)
    a = p.parse_args()
    manifest = json.loads((a.cache / 'manifest.json').read_text())
    cases = sorted(manifest['cases'])
    # Deterministic coverage across the catalog, decided before replay.
    selected = [cases[i * len(cases) // 64] for i in range(64)]
    paths = [a.cache.resolve() / manifest['cases'][k]['file'] for k in selected]
    assert all(digest(f) == manifest['cases'][k]['sha256'] for k, f in zip(selected, paths))
    batch = ('\n'.join(map(str, paths)) + '\n').encode()
    seconds = sum(f.stat().st_size for f in paths) / 4 / 48000
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for mode in ('standard', 'strong'):
        for seq, ver in enumerate(('v008','v009','v009','v008'), 1):
            exe = a.old if ver == 'v008' else a.new
            t = cpu()
            subprocess.run([exe.resolve(), '48000', mode, '-'], input=batch,
                           stdout=subprocess.DEVNULL, check=True)
            used = cpu()-t
            rows.append(dict(mode=mode, version=ver, order=seq, cases=len(paths),
                             audio_seconds=seconds, cpu_seconds=used,
                             cpu_percent_of_real_time=100*used/seconds,
                             player_sha256=digest(exe)))
    with (a.out/'times.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = {}
    for mode in ('standard', 'strong'):
        summary[mode] = {v:statistics.median(r['cpu_percent_of_real_time'] for r in rows
                      if r['mode']==mode and r['version']==v) for v in ('v008','v009')}
    (a.out/'summary.json').write_text(json.dumps(dict(summary=summary, selected=selected,
        cached_manifest_sha256=digest(a.cache/'manifest.json'), scope=__doc__),indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    main()
