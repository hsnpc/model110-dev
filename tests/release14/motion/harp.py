#!/usr/bin/env python3
"""Audit all emitted bands and repeat the v013 diagnostic on 2603 Standard +256."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from report import DEV, V13, check, rows, sha, read
R13 = DEV/'tests/release13'
sys.path.insert(0,str(R13/'isolation'))
from bands import HOP, Trial, TURNS, summarize, save
from score import timing

REFERENCE = V13/'isolation'
REF_SHA = next(r['band_csv_sha256'] for r in rows(REFERENCE/'streams.csv') if r['variant']=='v013')


def capture(app, build, pcm, folder, version):
    folder.mkdir(parents=True,exist_ok=True)
    check(sha(pcm)==read(R13/'field/sources.json')['2603']['pcm_sha256'],pcm)
    player = (DEV/'tests/real/play.cpp').read_text()
    i = player.index('    const bool tracked = frame.mono.detection')
    player = player[:i]+r'''    std::fprintf(stderr,"%llu,%d,%.12f,%.12f",static_cast<unsigned long long>(frame.inputSamples),
                int(frame.mono.detection == model110::Detection::tracked),frame.mono.hz,frame.mono.targetHz);
    for (const auto& h : frame.harmonics)
        std::fprintf(stderr,",%.12f,%.8f,%.6f,%.6f",h.hz,h.cents,h.phaseRad,h.confidence);
    std::fputc('\n', stderr);
''' + player[i:]
    with TemporaryDirectory() as tmp:
        cpp,exe,wave = (Path(tmp)/name for name in ('driver.cpp','driver','lead.f32'))
        cpp.write_text(player)
        wave.write_bytes(bytes(4*256)+pcm.read_bytes())
        subprocess.run([os.environ.get('CXX','g++'), '-std=c++17', '-O3', '-I'+str(app/'app/src/main/cpp'),
                        cpp,build/'core.a','-pthread','-o',exe],check=True)
        stream = subprocess.run([exe,'48000','standard',wave,'mic'],capture_output=True,check=True)
        normal = subprocess.check_output([build/'play','48000','standard',wave,'mic'])
        check(normal==stream.stdout,'Diagnostic changed the six standard MONO fields')
    # Match the historical CSV header for exact v013 stream verification.
    body = normal.splitlines()[0]+b'\n'+stream.stderr
    if version=='v013':
        check(hashlib.sha256(body).hexdigest()==REF_SHA, 'v013 harmonic reference')
    (folder/(version+'.csv.gz')).write_bytes(gzip.compress(body,mtime=0))
    info=dict(core_sha256=sha(build/'core.a'), play_sha256=sha(build/'play'),
              pcm_sha256=sha(pcm), mono_sha256=hashlib.sha256(normal).hexdigest(),
              frames_sha256=hashlib.sha256(body).hexdigest())
    (folder/(version+'.json')).write_text(json.dumps(info,indent=2)+'\n')
    print(info,flush=True)


def compare(folder,out):
    out.mkdir(parents=True,exist_ok=True)
    clock = Trial('2603','standard',256).clock()
    bands, delays, streams = [],[],[]
    for version in ('v013','v014'):
        raw = gzip.decompress((folder/(version+'.csv.gz')).read_bytes())
        info = read(folder/(version+'.json'))
        check(hashlib.sha256(raw).hexdigest()==info['frames_sha256'],version)
        data = np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
        check(data.shape==(len(clock),20) and np.isfinite(data).all(),'Harmonic records')
        np.testing.assert_array_equal(data[:,0], HOP*np.arange(1,len(clock)+1))
        if version=='v013':
            check(info['frames_sha256']==REF_SHA,version)
            reference=data
        streams.append(dict(variant=version,hops=len(data),voicing_changes=int(sum(data[:,1]!=reference[:,1])),
                            hz_changes=int(sum(data[:,2]!=reference[:,2])),
                            band_record_changes=int(np.any(data[:,4:]!=reference[:,4:],axis=1).sum())))
        bands.extend(summarize(data,version,clock))
        for turn in TURNS:
            row=dict(variant=version,turn=turn['turn'],cross_s=int(turn['cross_tick'])/48000)
            result=timing(clock,data[:,2],turn)
            row.update(mono_ms=result['delay_ms'],mono_reversal=result['reversal'])
            for i in range(4):
                row[f'h{i+1}_ms']=timing(clock,data[:,4+4*i]/(i+1),turn)['delay_ms']
            delays.append(row)
    save(out/'streams.csv',streams)
    for filename, data in (('bands.csv',bands),('crossings.csv',delays)):
        save(out/filename,data)
        baseline = lambda d: [r for r in rows(d/filename) if r['variant']=='v013']
        check(baseline(out)==baseline(REFERENCE),filename)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compare',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--build',type=Path)
    p.add_argument('--app',type=Path)
    p.add_argument('--pcm',type=Path)
    p.add_argument('--tag',choices=('v013','v014'))
    a=p.parse_args()
    if a.compare:
        compare(a.compare,a.out)
    elif a.build and a.app and a.pcm and a.tag:
        capture(a.app.resolve(),a.build.resolve(),a.pcm,a.out,a.tag)
    else:
        p.error('Use --compare or specify --build, --app, --pcm and --tag')
