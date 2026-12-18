"""Compile the unmodified app core and a batch driver with per-trial parameters."""
from pathlib import Path
import argparse, json, sys, os, subprocess
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'real'))
from measure import build,sha,DEV

def compile_driver(app,root):
    root.mkdir(parents=True,exist_ok=True)
    exe,info=build(app.resolve(),root)
    base=(HERE.parent/'real/play.cpp').read_text()
    base=base[:base.index('int main(')]
    main=r"""
int main() try {
    std::string path;
    int strong, rate;
    double ref, lock;
    while (std::cin >> strong >> rate >> ref >> lock) {
        if (std::cin.get() != '\t' || !std::getline(std::cin, path))
            throw std::runtime_error("Bad job");
        model110::Config config;
        config.sampleRate=rate;
        config.mode=model110::Mode::mono;
        config.inputProfile=model110::InputProfile::mic;
        config.noiseSuppression=strong ? model110::NoiseSuppression::strong
                                       : model110::NoiseSuppression::standard;
        config.gateDbfs=strong ? -68.0 : -66.0;
        config.responseMode=model110::ResponseMode::standard;
        config.referenceHz=ref;
        config.stringCount=0;
        config.lockedTargetHz=lock;
        config.monoSnapRangeCents=0.0;
        play(path,config,false);
        std::putchar('\n');
    }
    return std::cin.eof() ? 0 : 2;
} catch (const std::exception& e) {
    std::fprintf(stderr,"%s\n",e.what());
    return 1;
}
"""
    src=root/'jobs.cpp'
    src.write_text(base+main)
    subprocess.run([os.getenv('CXX','g++'),'-O3','-std=c++17','-Wall','-Wextra','-Werror',
           '-I'+str(app.resolve()/'app/src/main/cpp'),src,root/'core.a','-pthread','-o',root/'jobs'],check=True)
    info['batch_driver_sha256']=sha(src)
    info['binary_sha256']=sha(root/'jobs')
    (root/'build.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-root',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    p.add_argument('--out',type=Path,default=DEV/'build/range')
    a=p.parse_args()
    compile_driver(a.app_root,a.out)
