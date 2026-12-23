"""Build an isolated partial, expiry or expiry-plus-entry host core."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess


def section(text, first, after):
    assert text.count(first) == 1
    start = text.index(first)
    return text[start:text.index(after,start)]


def variant(old, final, stage):
    begin = 'bool MonoEngine::followCycle('
    end = '// A new direction can outrun'
    prev = section(old,begin,end)
    current = section(final,begin,end)
    if stage=='B':
        return final.replace(current,prev)
    if stage=='A':
        entry = section(current,'        // Restore part of the measured excursion',
                        '        cycle_ = {end, pitch.targetHz, fit.live')
        current = current.replace(entry,'')
    return old.replace(prev,current)


def build(args):
    cpp = Path('app/src/main/cpp')
    file = cpp/'mono/settling.cpp'
    a,b = [(p/file).read_text() for p in (args.app4,args.app5)]
    args.out.mkdir(exist_ok=True,parents=True)
    source = args.out/'settling.cpp'
    source.write_text(variant(a,b,args.stage))
    obj = args.out/'core_29.o'
    core = args.out/'core.a'
    assert args.core4.resolve()!=core.resolve()
    assert 'core_29.o' in subprocess.check_output(['ar','t',args.core4],text=True).split()
    shutil.copyfile(args.core4,core)
    subprocess.run([os.getenv('CXX','g++'),'-O3','-Wall','-Wextra','-Werror','-std=c++17',
                    '-I'+str(args.app4/cpp),'-c',source,'-o',obj],check=True)
    subprocess.run(['ar','rcs',core,obj],check=True)
    print(args.stage,hashlib.sha256(core.read_bytes()).hexdigest())


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=('A','B','AD'))
    for field in ('app4','app5','core4','out'):
        p.add_argument('--'+field,type=Path,required=True)
    build(p.parse_args())
