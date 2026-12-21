"""Record Linux thread CPU time beside the historical sidecar wall-time benchmark."""
import argparse
import csv
import hashlib
import json
import statistics
import subprocess
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2]/'gemini/suites/test_v005_treble_sidecar_48k.cpp'


def measure(args):
    # Build a separate probe from the original test signal generator. Do not
    # modify the suite on disk or let these measurements override its verdict.
    text = SOURCE.read_text()
    intro = text[:text.index('int main()')]
    begin = text.index('    // Test 6: 48 kHz Single-Core Real-Time')
    end = text.index('        char buf[220];', begin)
    body = text[begin:end].replace('const double cpuIdle   = ', '').replace('const double cpuBass   = ', '')
    body = body.replace('const double cpuMixed  = ', '').replace('const double cpuTreble = ', '')
    assert body.count('benchCpuPercent(')==4
    start, finish = [f'const auto t{i} = std::chrono::steady_clock::now();' for i in range(2)]
    assert intro.count(start) == intro.count(finish) == 1
    intro = intro.replace(start, 'timespec a{}, b{}; clock_gettime(CLOCK_THREAD_CPUTIME_ID,&a); ' + start)
    intro = intro.replace(finish, finish + '''
        clock_gettime(CLOCK_THREAD_CPUTIME_ID,&b);
        double threadPct = (b.tv_sec-a.tv_sec+1e-9*(b.tv_nsec-a.tv_nsec))*100/audioSec;
        double wallPct = std::chrono::duration<double>(t1-t0).count()*100/audioSec;
        std::printf("%.6f,%.6f\\n",threadPct,wallPct);''')
    driver = '#include <ctime>\n' + intro + 'int main() {\n' + body + '    }\n    return 0;\n}\n'
    versions = ('v015','v016')
    rows, meta = [], {}
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        src = tmp/'dual.cpp'
        src.write_text(driver)
        for tag, app, core in zip(versions,[args.old_app,args.app],[args.old_core,args.core]):
            subprocess.run(['g++','-O3','-std=c++17','-I',app/'app/src/main/cpp','-I',SOURCE.parent,
                             src,core,'-pthread','-o',tmp/tag],check=True)
            meta[tag] = hashlib.sha256(core.read_bytes()).hexdigest()
        meta['source'] = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        meta['driver'] = hashlib.sha256(src.read_bytes()).hexdigest()
        summary=[]
        for label, order in [('forward',versions),('reverse',versions[::-1])]:
            for tag in order:
                data = subprocess.check_output([tmp/tag],text=True).splitlines()
                assert len(data) == 12
                for i, scene in enumerate(['idle','bassMid','mixed','continuousTreble']):
                    runs=[list(map(float, line.split(','))) for line in data[3*i:3*i+3]]
                    assert all(0 < cpu < 1000 and 0 < wall < 1000 for cpu,wall in runs)
                    rows.extend([[label,tag,scene,j+1,*run] for j,run in enumerate(runs)])
                    medians = [statistics.median(x) for x in zip(*runs)]
                    summary.append([label,tag,scene,*medians])
                print(label,tag,flush=True)
    args.out.mkdir(exist_ok=True,parents=True)
    (args.out/'builds.json').write_text(json.dumps(meta,indent=2)+'\n')
    for name, extra, data in [('raw',['run'],rows),('median',[],summary)]:
        with (args.out/(name+'.csv')).open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['order','version','scene',*extra,'thread_pct','wall_pct'])
            w.writerows(data)
    print((args.out/'median.csv').read_text())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for p in ('app','old-app','core','old-core','out'):
        parser.add_argument('--'+p,required=True,type=Path)
    measure(parser.parse_args())
