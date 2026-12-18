"""Compare a disposable range-limited MONO prototype to the stock replay."""
from run import *
import sys
import os
import shutil
from types import SimpleNamespace

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-root',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--root',type=Path,required=True,help='Path to native.csv, probes.csv and catalog.csv')
    p.add_argument('--build',type=Path,default=DEV/'build/range',help='Stock driver build, including jobs.cpp')
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--reuse',type=Path,help='Prior edge.py work folder with compiled guarded variant')
    a=p.parse_args()
    sys.path.insert(0,str(DEV/'tests/edges'))
    import edge
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        if a.reuse:
            variant=a.reuse.resolve()/'guarded'
        else:
            for name in ['wide','guarded']:
                edge.build(a.app_root.resolve()/'app/src/main/cpp',folder,name,min(a.jobs,3))
            variant=folder/'guarded'
        src=a.build/'jobs.cpp'
        exe=folder/'jobs'
        subprocess.run([edge.CXX,*edge.FLAGS,'-I'+str(variant/'src'),src,variant/'core.a','-pthread','-o',exe],check=True)
        info=dict(variant='guarded',binary_sha256=sha(exe),batch_driver_sha256=sha(src),core_sha256=sha(variant/'core.a'))
        (folder/'build.json').write_text(json.dumps(info,indent=2))
        plan=read(a.root/'native.csv')+[r for r in read(a.root/'probes.csv') if r['suite']=='reference' and float(r['a4']) in (390,415,490)]
        write(folder/'plan.csv',plan)
        run(SimpleNamespace(audio=a.audio,build=folder,plan=folder/'plan.csv',out=a.out,jobs=a.jobs))

if __name__=='__main__':main()
