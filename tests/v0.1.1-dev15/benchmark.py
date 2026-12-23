"""Alternating warm runs, one host thread, one build at a time."""
import sys,csv,subprocess,tempfile,os
from pathlib import Path
from statistics import median
def run(root):
    core={}
    for tag in ('BASE','FINAL'):
        cpp=Path(os.environ[tag+'_APP'])/'app/src/main/cpp'
        core[tag]=root/tag
        subprocess.run([os.getenv('CXX','g++'),'-Wall','-Wextra','-Werror','-std=c++17','-O3','-I'+str(cpp),
                        Path(__file__).resolve().parent.parent/'v0.1.1-dev3/observer/benchmark.cpp',os.environ[tag+'_CORE'],'-pthread','-o',core[tag]],check=True)
    out=Path(sys.argv[1])
    with (out/'benchmark.csv').open('w') as f,(out/'timing.csv').open('w') as g:
        w=csv.writer(f,lineterminator='\n'); s=csv.writer(g,lineterminator='\n')
        w.writerow(['scene','round','build','callbacks','checksum','thread_percent'])
        s.writerow(['scene','dev14_median_pct','dev15_median_pct','delta_points','dev14_min','dev14_max','dev15_min','dev15_max'])
        for kind in ('silent','bass','steady','turn','modulation','treble','cycle'):
            d={tag:[] for tag in core}
            sums={tag:set() for tag in core}
            for cycle,order in enumerate([tuple(core),tuple(reversed(core))]):
                for tag in order:
                    rows=subprocess.check_output([core[tag],kind,'3'],text=True).splitlines()
                    assert len(rows)==3
                    for row in rows:
                        sc,i,n,v,cost=row.split(',')
                        w.writerow([sc,cycle*3+int(i),'dev14' if tag=='BASE' else 'dev15',n,v,cost])
                        d[tag].append(float(cost))
                        sums[tag].add(v)
                    f.flush()
            assert all(len(s)==1 for s in sums.values())
            a,b=d.values();m=median(a);n=median(b)
            s.writerow([kind,round(m,5),round(n,5),round(n-m,5),min(a),max(a),min(b),max(b)])
            print(kind,m,n,flush=True)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:run(Path(tmp))
