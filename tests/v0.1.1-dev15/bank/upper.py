"""Measure root and partial support when the upper-partial fallback is eligible."""
from pathlib import Path
from collections import Counter
import os
import subprocess
import sys
import tempfile

from reference import DEV, read, write, rings, ident

# Prior screens identified isolated admissions on three natural excerpts.
# Revisit both routes, rates and all primary noise/gain settings on each one.
SCREENS=('kw_039_L','meta_033_4','meta_034_1')
FIELDS='sample phase_hz gate root_level root_offset root_spread'.split()
for k in (3,4,5):
    FIELDS.extend(f'h{k}_{a}' for a in ('level','spread3','spread2','difference','offset','stretch'))
FIELDS.extend(['root_ok','matches'])


def drivers(root,app,folder,prepare):
    src=app/'app/src/main/cpp'
    core=root/'native/core.a'
    strobe=(src/'mono/strobe.cpp').read_text()
    first=strobe.index('    if (low.level < gate',strobe.index('static bool upperLock('))
    end=strobe.index('    unsigned confirming',first)
    # Delay only the veto for diagnostic readings. Keep the decision unchanged.
    predicate=strobe[first:end].strip()
    assert predicate.endswith(') return false;')
    condition=predicate.removeprefix('if ').removesuffix(' return false;')
    strobe=strobe[:first]+'    const bool rejected = '+condition+';\n'+strobe[end:]
    marker='    return confirming >= 2;'
    assert strobe.count(marker)==1
    strobe=strobe.replace(marker,r'''
    std::fprintf(stderr,"U,%llu,%.17g,%.17g,%.17g,%.17g,%.17g",
                 (unsigned long long)in.inputSamples_,hz,gate,low.level,low.offset,low.spread);
    for (unsigned k=3; k<=5; ++k) {
        const auto a=localSlope(in,in.end_,hz*k,3*n);
        const auto b=localSlope(in,in.end_,hz*k,2*n);
        const double stretch=model.stretchAtOrder(k-1);
        std::fprintf(stderr,",%.17g,%.17g,%.17g,%.17g,%.17g,%.17g",
                     a.level,a.spread,b.spread,a.offset-b.offset,a.offset-stretch,stretch);
    }
    std::fprintf(stderr,",%u,%u\n",unsigned(!rejected),confirming);
    return !rejected && confirming >= 2;''')
    mono=(src/'mono/mono_engine.cpp').read_text()
    marker='published.mono = tracked(fallback, lastTargetHz_);'
    assert mono.count(marker)==1
    mono=mono.replace(marker,r'''{
            if (upper) std::fprintf(stderr,"P,%llu\n", (unsigned long long)input_.inputSamples_);
            published.mono = tracked(fallback, lastTargetHz_);
        }''')
    options=['g++','-std=c++17','-O3','-I'+str(src)]
    extras=[]
    for label,text in [('phase',strobe),('final',mono)]:
        path=folder/(label+'.cpp')
        path.write_text('#include <cstdio>\n'+text)
        obj=path.with_suffix('.o')
        subprocess.run([*options,'-c',path,'-o',obj],check=True)
        extras.append(obj)
    unmodified=prepare.c.driver(app,core,folder)
    for name,driver in [('long',folder/'composite.cpp'),('natural',root/'limits/APP15/driver.cpp')]:
        subprocess.run([*options,driver,*extras,core,'-pthread','-o',folder/name],check=True)
    return unmodified


def collect(meta,log):
    readings={}
    applied=set()
    for line in log.decode().splitlines():
        parts=line.split(',')
        if parts[0]=='A':
            continue
        if parts[0]=='P':
            applied.add(parts[1])
            continue
        assert parts[0]=='U'
        row=dict(zip(FIELDS,parts[1:],strict=True))
        assert row['sample'] not in readings
        readings[row['sample']]=row
    assert applied<=readings.keys()
    for s,r in readings.items():
        yield meta|r|dict(eligible=int(int(r['root_ok']) and int(r['matches'])>=2),published=int(s in applied))


def natural(root,folder):
    dest=root/'compact'
    audited=Counter()
    audited.update(ident(r)for r in read(dest/'limits-frames.csv')if r['after']=='upper_lock')
    starts=read(dest/'strobes.csv.gz')
    for r in starts:
        if ident(r)not in audited and not (r['id']in SCREENS and r['panel']=='native'):
            continue
        path=root/'lab/pcm'/'{id}-{rate}-{route}'.format(**r)
        if int(r['pad']):
            padded=folder/'pad.f32'
            padded.write_bytes(bytes(4*int(r['pad']))+path.read_bytes())
            path=padded
        result=subprocess.run([folder/'natural',r['rate'],r['mode'],path,r['route']],
                              capture_output=True,check=True)
        stream=rings.sha(result.stdout.strip())
        assert stream==r['mono']
        meta={k:r[k]for k in rings.KEY}
        info=meta|dict(pcm=rings.sha(path.read_bytes()),stream=stream)
        rows=list(collect(meta,result.stderr))
        yield info|dict(probes=len(rows),published=sum(a['published']for a in rows)),rows


def control(folder,prepare,unmodified):
    audio=Path(os.environ['AUDIO'])
    key='iowa_piano_mf_db2'
    prepare.c.END=prepare.END
    case=next(r for r in prepare.sources(audio) if r['id']==key)
    source=next(r for r in prepare.rec.read(audio/'catalog.csv')if r['id']==key)
    case['amount']*=-1
    for name,pcm,*_ in prepare.prepare(audio,source,case):
        if name!='reverse':continue
        for mode in prepare.c.MODES:
            args=[str(case['rate']),str(case['ref']),mode,'mic']
            data=pcm.tobytes()
            base=subprocess.check_output([unmodified,*args],input=data)
            observed=subprocess.run([folder/'long',*args],input=data,capture_output=True,check=True)
            assert base==observed.stdout
            meta=dict(panel='mirror_reverse',id=key,rate=case['rate'],route='motion_mic',mode=mode,
                      pad=round(case['pad_index']*{44100:1050,48000:1144}[case['rate']]/9))
            rows=list(collect(meta,observed.stderr))
            info=meta|dict(pcm=rings.sha(data),stream=rings.sha(base))
            yield info|dict(probes=len(rows),published=sum(a['published']for a in rows)),rows


def run(root,dest=None):
    sys.path.insert(0,str(DEV/'tests/release18/motion'))
    import panel as prepare
    dest=dest or root/'compact'
    with tempfile.TemporaryDirectory(dir=root)as tmp:
        folder=Path(tmp)
        player=drivers(root,Path(os.environ['APP15']),folder,prepare)
        runs=[*natural(root,folder),*control(folder,prepare,player)]
    write(dest/'upper-streams.csv',[r for r,steps in runs])
    write(dest/'upper-support.csv',[q for r,steps in runs for q in steps])
    print('Partial support',len(runs),'starts,',sum(r['probes']for r,steps in runs),
          'inspections,',sum(r['published']for r,steps in runs),'publications.')


if __name__=='__main__':
    run(Path(os.environ['SCRATCH'])/'next')
