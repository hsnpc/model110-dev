"""Generate explicit weak-wake, preset and locked-note tests for v014 scoring exits."""
from collections import Counter
import csv
import io
import os
from pathlib import Path
import argparse
import subprocess
import numpy as np
from instrument import HERE, EXPECTED, RATE, HOP, MODES, sha
from score import save, near, longest, first_three

SITES = [983,985,1079]

def build(app,lib,work):
    cpp=app/'app/src/main/cpp'
    code=(work/'play.cpp').read_text()
    key='    play(argv[3], config, mic);'
    assert code.count(key)==1
    added=r'''
    const std::string_view route = std::getenv("ROUTE");
    const double aim = std::atof(std::getenv("TARGET"));
    if (route == "preset") {
        config.stringCount = 2;
        config.targetsHz[0] = aim;
        config.targetsHz[1] = aim*1.5;
        config.monoSnapRangeCents = 120.0;
    }
    if (route == "lock") {
        config.lockedTargetHz = aim;
        config.monoSnapRangeCents = 120.0;
    }
'''
    player=work/'contexts.cpp'
    player.write_text('#include <cstdlib>\n'+code.replace(key,added+key))
    source=(cpp/'mono/scoring.cpp').read_text()
    assert sha(source.encode())==EXPECTED['scoring']
    lines=source.splitlines(keepends=True)
    for site in SITES:
        line=lines[site-1]
        assert line.count('continue;')==1
        lines[site-1]=line.replace('continue;',f'''{{ std::fprintf(stderr, "%llu {site} %.17g\\n",
            static_cast<unsigned long long>(ctx_.sequence_), refinedHz);
            if (skip != {site}) continue; }}''')
    probe=work/'contexts_probe.cpp'
    source=''.join(lines)
    key='    for (auto& s : outStates)'
    assert source.count(key)==1
    source=source.replace(key,'    const int skip = std::atoi(std::getenv("SKIP"));\n'+key)
    probe.write_text('#include <cstdlib>\n#include <cstdio>\n'+source)
    for exe,inputs in [('original',[]),('diagnose',[probe])]:
        subprocess.run([os.getenv('CXX','g++'),'-O3','-Wall','-Wextra','-Werror','-std=c++17',
            '-I'+str(cpp),player,*inputs,lib,'-pthread','-o',work/exe],check=True)

def stimuli():
    rng=np.random.default_rng(1512)
    t=np.arange(22*HOP)/RATE
    for target in (440,1320,2640):
        for delta in (0,-66,66):
            f=target*2**(delta/1200)
            for scenario,amp,noise in [('soft',0.0019,0.),('soft_mix',0.0019,0.6),
                                       ('attack_mix',0.025,0.84),('attack',0.025,0.0),
                                       ('noise',0.025,1.0)]:
                if scenario=='noise' and delta!=0: continue
                wave=noise*rng.standard_normal(len(t))
                if scenario!='noise':
                    wave+=np.sin(2*np.pi*f*t)
                lead_hops=14 if scenario.startswith('soft') else 68
                lead=np.zeros(lead_hops*HOP)
                if lead_hops==68:
                    lead+=0.00004*rng.standard_normal(len(lead))
                pcm=np.r_[lead,wave*amp/15.5].astype('<f4').tobytes()
                for route in ('auto','preset','lock'):
                    yield dict(route=route,target_hz=target,shift_cents=delta,
                               input_hz=f,scenario=scenario,lead_hops=lead_hops,sha256=sha(pcm)),pcm

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('app','archive','work','out'):
        ap.add_argument('--'+k,required=True,type=Path)
    a=ap.parse_args()
    build(a.app,a.archive,a.work)
    trial=a.work/'test.f32'
    cases=[]
    effects=[]
    for desc,pcm in stimuli():
        trial.write_bytes(pcm)
        start=desc["lead_hops"]
        for mode in MODES:
            env=dict(os.environ,ROUTE=desc['route'],TARGET=str(desc['target_hz']))
            def play(name,k):
                return subprocess.run([a.work/name,'48000',mode,trial],capture_output=True,
                    env=dict(env,SKIP=str(k)),check=True)
            ref=play('original',0)
            traced=play('diagnose',0)
            assert traced.stdout==ref.stdout
            f=desc['input_hz']
            def stats(result):
                rows=list(csv.DictReader(io.StringIO(result.stdout.decode())))
                assert len(rows)==start+22
                window=rows[start:start+int(.5*RATE/HOP)]
                flags=[near(float(r['hz']),f) for r in window]
                target=[near(float(r['target_hz']),desc['target_hz']) for r in window]
                return dict(hit=int(longest(flags)>=3),frames=sum(flags),
                            first_three_ms=round(1000*(first_three(flags)+1)*HOP/RATE,2) if longest(flags)>=3 else '',
                            voiced=sum(int(r['tracked']) for r in window),target=sum(target))
            counts=Counter()
            close=Counter()
            for line in traced.stderr.splitlines():
                hop,k,refined=line.split()
                if start<int(hop)<=start+int(.5*RATE/HOP):
                    counts[int(k)]+=1
                    close[int(k)]+=int(near(float(refined),f))
            baseline=stats(ref)
            cases.append(dict(**desc,mode=mode,**baseline,
                **{f'hyp_{k}':counts[k] for k in SITES},**{f'near_{k}':close[k] for k in SITES}))
            for k in SITES:
                if not counts[k]: continue
                changed=stats(play('diagnose',k))
                effects.append(dict(**desc,mode=mode,bypass=k,
                    **{'base_'+key:value for key,value in baseline.items()},
                    **{'test_'+key:value for key,value in changed.items()}))
    save(a.out/'contexts.csv',cases)
    if effects: save(a.out/'context_effects.csv',effects)
    for k in SITES:
        rows=[r for r in cases if r[f'hyp_{k}']]
        tests=[r for r in effects if r['bypass']==k]
        print(k,len(rows),sum(r[f'near_{k}']>0 for r in rows),
              sum(r['test_hit']-r['base_hit'] for r in tests),flush=True)
if __name__=='__main__':
    main()
