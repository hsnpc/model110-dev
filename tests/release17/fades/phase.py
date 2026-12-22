"""Audit the relative strobe phase on newly emitted readings using a second host callback."""
import argparse
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import os
import subprocess
from render import DEV, HERE, MODES, read, sha

CALLBACK = r'''
    if (tracked) {
        for (const auto& h : frame.harmonics) {
            if (h.detection != model110::Detection::tracked) continue;
            std::fprintf(stderr,"%llu,%u,%.17g,%.17g,%.17g,%.17g\n",
                static_cast<unsigned long long>(frame.inputSamples), h.order,
                h.hz, h.targetHz, h.phaseRad, h.amplitude);
        }
    }
'''


def main(a):
    assert sha(a.core)==json.loads((a.out/'v017.json').read_text())['core']
    original=(DEV/'tests/real/play.cpp').read_text()
    body=original[:original.index('void play(')]
    marker='    std::printf("%llu,'
    assert body.count(marker)==1
    src=a.build/'phase_probe.cpp'
    src.write_text(body.replace(marker,CALLBACK+marker)+'\n}  // namespace\n'+(HERE/'driver.cpp').read_text())
    exe=a.build/'phase_probe'
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(a.app/'app/src/main/cpp'),src,a.core,'-pthread','-o',exe],check=True)
    jobs={r['job']:r for r in read(a.out/'inputs.csv')}
    expected={(r['job'],r['mode']):r['stream_sha256']for r in read(a.out/'v017-trials.csv')}
    cache={}
    rows=[]
    fields=['job','mode','id','scene','hop','sample','order','measured_hz','target_hz','phase_rad','prior_phase_rad','residual_rad']
    for row in read(a.out/'frames.csv'):
        if row['prior']!='-'or row['now']!='+' or row['window']!='late':continue
        key=row['job'],row['mode']
        r=jobs[row['job']]
        path=a.build/'pcm'/(row['job']+'.f32')
        assert sha(path)==r['pcm_sha256']
        if key not in cache:
            spec=f"{MODES.index(row['mode'])} {r['rate']} {int(r['route']=='mic')} {r['ref']} {r['next_ref']} {r['switch_sample']}\t{path}\n"
            ret=subprocess.run([exe],text=True,capture_output=True,input=spec,check=True)
            assert sha256(ret.stdout.rstrip().encode()).hexdigest()==expected[key]
            cache[key]={(int(s),int(k)):tuple(map(float,(f,t,p,m))) for s,k,f,t,p,m in csv.reader(io.StringIO(ret.stderr))}
        probe=cache[key]
        sr=int(r['rate'])
        step={44100:1050,48000:1144}[sr]
        origin=int(r['lead'])+round((.63 if row['scene']=='restart' else .5)*sr)
        if row['scene']=='live':origin=int(r['switch_sample'])+1
        sample=((origin+step-1)//step+int(row['hop']))*step
        for k in range(1,5):
            if (sample,k) not in probe:continue
            f,t,p,m=probe[sample,k]
            assert math.isfinite(p) and m>=0 and f>0 and t>0
            prev=probe.get((sample-step,k))
            residual=math.remainder(p-prev[2]-math.tau*(f-t)*step/sr,math.tau) if prev else ''
            rows.append(dict(job=row['job'],mode=row['mode'],id=row['id'],scene=row['scene'],
                             hop=row['hop'],sample=sample,order=k,measured_hz=f,target_hz=t,
                             phase_rad=p,prior_phase_rad=prev[2]if prev else '',residual_rad=residual))
    with (a.out/'phase.csv').open('w',newline='')as dst:
        w=csv.DictWriter(dst,fields,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('New harmonic observations',len(rows),'with comparable phase',sum(r['residual_rad']!='' for r in rows))
    print('Largest measured phase residual in rad',max([abs(r['residual_rad'])for r in rows if r['residual_rad']!=''],default='unavailable'))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('app','core','out','build'):
        p.add_argument('--'+key,type=Path,required=True)
    main(p.parse_args())
