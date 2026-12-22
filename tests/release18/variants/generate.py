"""Build observer variants from the installed v017/v018 sources, never in the app."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import hashlib

here=Path(__file__).resolve().parent
def replace_slice(source, first, end, replacement):
    a=source.index(first)
    b=source.index(end, a)
    return source[:a]+replacement+source[b:]

def generate(name, args):
    work=args.work/name
    work.mkdir(exist_ok=True,parents=True)
    strobe='mono/strobe.cpp'
    rev=lambda root:(root/'app/src/main/cpp'/strobe).read_text()
    prev=rev(args.previous)
    full=rev(args.app)
    meta=json.loads((args.old_bin/'build.json').read_text())
    if name.startswith('a') and name[1:].isdigit():
        source=subprocess.run(['patch','--silent','-o','-',str(args.previous/'app/src/main/cpp'/strobe),str(here/(name+'.patch'))],
                          check=True,text=True,capture_output=True).stdout
    elif name=='published':
        # Use the same carrier test as the filter experiment but only at publication time.
        start=full.index('// A plateau needs')
        last=full.index('}  // namespace',start)
        source=prev.replace('}  // namespace',full[start:last]+'}  // namespace',1)
        line='    const bool checkLag = automaticMic'
        snippet="""    if (automaticMic && noteTrackHops_ >= 12 && !onsetActive &&
        cand.clarity > 0.72 && cand.snrProm > 0.35 && peaks.spectralRms >= baseGate * 1.3 &&
        std::abs(delta) > 0.4 && std::abs(delta) < 26.0) {
        const double shift = settledCarrier(input_, base, baseGate, delta);
        if (std::abs(shift) >= 1.2 && std::abs(shift) < 25.0) {
            const double proposed = base * std::exp2(shift / 1200.0);
            if (insideChromaticRange(proposed, ctx_.config_.referenceHz) &&
                std::abs(cents(proposed, target)) <= chromaticMarginCents)
                frame.mono = tracked(proposed, target);
        }
    }
"""
        source=source.replace(line,snippet+line,1)
    elif name=='postdip':
        source=replace_slice(full,'// A plateau needs','}  // namespace','')
        source=replace_slice(source,'    // Re-open the existing tracker','    const bool pegActiveOrCatchingUp','')
        source=source.replace('    if (landing != 0.0) fusedCents = monoKalman_.x + landing;\n','')
    elif name=='plateau':
        def section(s, first, last):
            a=s.index(first)
            return s[a:s.index(last,a)]
        source=prev
        for first,last in [('// A plateau needs','}  // namespace'),
                           ('    // Re-open the existing tracker','    const bool pegActiveOrCatchingUp'),
                           ('    if (landing != 0.0)','    const double prevKalX =')]:
            source=source.replace(last,section(full,first,last)+last,1)
    elif name=='strobe':
        source=full
    else:
        raise ValueError(name)
    (work/'strobe.cpp').write_text(source)
    obj=work/('core_'+str(meta['core_files'].index(strobe))+'.o')
    archive=work/'core.a'
    shutil.copyfile(args.old_bin/'core.a',archive)
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(args.app/'app/src/main/cpp'),
                '-c',work/'strobe.cpp','-o',obj],check=True)
    subprocess.run(['ar','rcs',archive,obj],check=True)
    print(name,hashlib.sha256(archive.read_bytes()).hexdigest(),flush=True)

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for k in ('work','old-bin','app','previous'):
        p.add_argument('--'+k,required=True,type=Path)
    p.add_argument('variants',nargs='+')
    a=p.parse_args()
    for label in a.variants:generate(label,a)
