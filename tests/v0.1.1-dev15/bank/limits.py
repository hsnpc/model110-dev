"""Trace amplitude limits, pitch clamps and estimator selection on changed native streams."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import math
import os
from pathlib import Path
import subprocess
import tempfile

from reference import DEV, REF, ident, read, rings, write
import json


def instrument(app, core, tmp, candidate):
    src = app/'app/src/main/cpp'
    tmp.mkdir(exist_ok=True,parents=True)
    strobe = (src/'mono/strobe.cpp').read_text()

    def mark(text, anchor, extra):
        assert text.count(anchor)==1
        return text.replace(anchor, extra+'\n    '+anchor)

    strobe = mark(strobe, 'const double liMaxConf = lockIn_.maxConfidence();',
                  'const double beforeLimits = fusedCents;')
    strobe = mark(strobe, 'if (landing != 0.0) fusedCents =', 'const double limited = fusedCents;')
    tag = '''    const char* branch = "baseline";'''
    additional = []
    if candidate:
        # Record the proposal in the strobe path. Commit its label only
        # if the final MONO publication accepts that proposal.
        strobe = mark(strobe, 'auto& history = partialMotion_.previous;',
                      'const char* proposal = "none";')
        decisions = [
            ('corroboratedHz_ = prelimTarget * std::exp2(revised / 1200.0);','consensus_loss'),
            ('corroboratedHz_ = prelimTarget * std::exp2((outCents + correction) / 1200.0);','residual'),
            ('corroboratedHz_ = prelimTarget * std::exp2((outCents + 0.18 * (lockCents - outCents)) / 1200.0);','median_handoff')]
        if 'sustainedBass(' in (src/'mono/settling.cpp').read_text():
            decisions.append(('corroboratedHz_ = prelimTarget * std::exp2((outCents + 0.5 * (lockCents - outCents)) / 1200.0);','stretched_bass'))
        if 'corroboratedHz_ = supportedLock;' in strobe:
            decisions.append(('corroboratedHz_ = supportedLock;','supported_lock'))
        if 'corroboratedHz_ = carrier * std::exp2(step / 1200.0);' in strobe:
            decisions.append(('corroboratedHz_ = carrier * std::exp2(step / 1200.0);','clamped_residual'))
        # Keep each single-statement guard attached to its assignment.
        for expr,name in decisions:
            assert strobe.count(expr)==1
            strobe=strobe.replace(expr,'{ proposal = "' + name + '"; ' + expr + ' }')
        strobe=mark(strobe,'if (recovery != 0.0) corroboratedHz_',
                    'if (recovery != 0.0) proposal = pegActiveOrCatchingUp ? "masked_motion" : "resolved_root";')
        tag = '    const char* branch = proposal;'
        # A handoff may publish a measurement with no proposal on this callback.
        # Read the final decision, independently of the estimator's raw proposal.
        mono = (src/'mono/mono_engine.cpp').read_text()
        mono = mark(mono, 'double separation = 0.0;', """
        const char* selection = partialEstimate_.split ? "split" : "low";""")
        mono = mark(mono, 'hz = next;', 'selection = "split_follow";')
        mono = mark(mono, 'split = remaining > 0.0;', 'selection = "split_handoff";')
        mono = mark(mono, 'hz = lastMonoHz_ * std::exp2(residual / 1200.0);',
                    'selection = "low_handoff";')
        mono = mark(mono, 'pitch = tracked(hz, lastTargetHz_);', r"""
        std::fprintf(stderr, "P,%llu,%s\n", (unsigned long long)input_.inputSamples_, selection);""")
        corroboration = 'published.mono = tracked(corroboratedHz_, lastTargetHz_);'
        if corroboration in mono:
            assert mono.count(corroboration) == 1
            mono = mono.replace(corroboration, r"""{
                std::fprintf(stderr, "P,%llu,corroborated\n", (unsigned long long)input_.inputSamples_);
                published.mono = tracked(corroboratedHz_, lastTargetHz_);
            }""")
        else:
            alternative = 'published.mono = tracked(fallback, lastTargetHz_);'
            assert mono.count(alternative)==1
            mono = mono.replace(alternative, r"""{
                std::fprintf(stderr, "P,%llu,%s\n", (unsigned long long)input_.inputSamples_,
                             upper ? "upper_lock" : "corroborated");
                published.mono = tracked(fallback, lastTargetHz_);
            }""")
        diagnostic = tmp/'publication.cpp'
        diagnostic.write_text('#include <cstdio>\n'+mono)
        additional.append(diagnostic)
        settle=(src/'mono/settling.cpp').read_text()
        if 'sustainedBass(' in settle:
            for k,v in [('upperReacquisition','upper_reacquire'),('sustainedBass','sustained_bass'),
                        ('bassReversal','bass_reversal'),('clampedStack','clamp_handoff'),
                        ('splitSecond','split_second')]:
                if 'apply('+k+'(' not in settle:continue
                first=settle.index('apply('+k+'(')
                pos=settle.index('return;',first)
                settle=settle[:pos]+(r'{ std::fprintf(stderr, "P,%llu,'+v+
                                    r'\n", (unsigned long long)input_.inputSamples_); return; }')+settle[pos+7:]
            if 'clampRun_ = {end, pitch.targetHz,' in settle:
                settle=mark(settle,'clampRun_ = {end, pitch.targetHz,',
                            r'std::fprintf(stderr, "P,%llu,clamped_stack\n", (unsigned long long)input_.inputSamples_);')
            initial='start' if 'carrier, start ? 0u :' in settle else 'fresh'
            settle=mark(settle,'reversalRun_ = {end, pitch.targetHz, step, carrier,',
                        r'std::fprintf(stderr, "P,%llu,%s\n", (unsigned long long)input_.inputSamples_, '+initial+' ? "reversal" : "retire");')
            commit=('turn_ = plateau;' if 'turn_ = plateau;' in settle
                    else 'turn_ = {end, corrected, pitch.targetHz, now.level};')
            for expr,name in [
                (commit,'plateau_start'),
                ('turn_ = {end, next, pitch.targetHz, live.level, weak ? turn_.bridges + 1 : 0u};','plateau_continuation')]:
                settle=mark(settle,expr,r'std::fprintf(stderr, "P,%llu,'+name+
                            r'\n", (unsigned long long)input_.inputSamples_);')
            diagnostic=tmp/'turn.cpp' 
            diagnostic.write_text('#include <cstdio>\n'+settle)
            additional.append(diagnostic)
    tag += r'''
    std::fprintf(stderr, "S,%llu,%s", (unsigned long long)input_.inputSamples_, branch);
    for (const double v : {prelimTarget, cents(rawHz, prelimTarget), detCents, medCents,
            hasValidLock ? lockCents : -9999.0, beforeLimits, limited, fusedCents, prevKalX,
            outCents, landing, double(phaseAgrees), double(commonNull), double(pegActiveOrCatchingUp),
            double(onsetActive), double(repluckClampHops_)}) std::fprintf(stderr, ",%.17g", v);
    std::fputc('\n', stderr);'''
    strobe = mark(strobe, 'return prelimTarget * std::exp2(outCents / 1200.0);', tag)
    (tmp/'diagnostic.cpp').write_text('#include <cstdio>\n'+strobe)

    driver = (DEV/'tests/real/play.cpp').read_text()
    driver = driver.replace('suppression != "strong"', 'suppression != "strong" && suppression != "prostrong"')
    driver = driver.replace('strong = suppression == "strong";', 'strong = suppression != "standard";')
    driver = driver.replace('strong ? -68.0 : -66.0;', 'suppression == "strong" ? -68.0 : -66.0;')
    driver = mark(driver, 'inline float applySmoothPreGainBlock(',
                  'unsigned softKnee=0, reduced=0, rawRail=0, outRail=0, total=0;')
    driver = mark(driver, 'const float ex = ay - 0.78f;', '++softKnee;')
    driver = mark(driver, 'g = std::max(1.0f, 0.88f / std::abs(s));', '++reduced;')
    driver = mark(driver, 'if (mic) {', '''
        total += n;
        for (std::size_t i = 0; i < n; ++i) rawRail += std::abs(pcm[i]) >= 1.f;''')
    driver = mark(driver, 'engine.push(pcm.data(), n, emit, nullptr);', '''
        for (std::size_t i = 0; i < n; ++i) outRail += std::abs(pcm[i]) >= 1.f;''')
    driver = mark(driver, 'if (!any) throw', r'''
    std::fprintf(stderr, "A,%u,%u,%u,%u,%u\n", total, rawRail, outRail, softKnee, reduced);''')
    (tmp/'driver.cpp').write_text(driver)
    exe = tmp/'trace'
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),tmp/'driver.cpp',tmp/'diagnostic.cpp',
                    *additional,core,'-pthread','-o',exe],check=True)
    return exe


FIELDS = 'target_hz raw_c limited_c median_c phase_c blend_c clipped_c fused_c previous_c filtered_c landing_c agreed null following onset clamp_hops'.split()


def trace(exe, pcm, ref, digest):
    out = subprocess.run([exe,ref['rate'],ref['mode'],pcm,ref['route']],capture_output=True,check=True)
    assert rings.sha(out.stdout.strip())==digest
    audio, rows, paths, guesses = {}, {}, {}, {}
    for line in out.stderr.decode().splitlines():
        cells = line.split(',')
        if cells[0]=='P':
            sample = int(cells[1])
            assert sample in paths
            paths[sample] = guesses[sample] if cells[2] == 'corroborated' else cells[2]
        elif cells[0]=='A':
            audio = dict(zip('samples raw_rail input_rail soft_knee reduced'.split(),map(int,cells[1:]),strict=True))
        else:
            assert cells[0]=='S'
            sample = int(cells[1])
            assert sample not in rows
            values = dict(zip(FIELDS,map(float,cells[3:]),strict=True))
            if values['phase_c']==-9999.0:
                values['phase_c']=''
            rows[sample],paths[sample],guesses[sample] = values,'baseline',cells[2]
    assert audio
    return rows,paths,audio


def analyze(job):
    row,edits,players,root=job
    path=root/'lab/pcm'/'{id}-{rate}-{route}'.format(**row)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        if int(row['pad']):
            padded=Path(tmp)/'padded.f32'
            padded.write_bytes(bytes(4*int(row['pad']))+path.read_bytes())
            path=padded
        x,previous,a=trace(players[0],path,row,row['dev14_hash'])
        y,current,b=trace(players[1],path,row,row['dev15_hash'])
    assert x==y and a==b
    meta={k:row[k]for k in (*rings.KEY,'family','instrument','note')}
    info=meta|a|dict(steps=len(x),edits=len(edits))
    details=[]
    for z in edits:
        n=int(z['sample'])
        p=x[n]
        old,new=(1200*math.log2(float(z[k])/p['target_hz'])for k in ('dev14_hz','dev15_hz'))
        details.append(meta | dict(sample=n,ms=z['ms'],before=previous[n],after=current[n],dev14_c=old,dev15_c=new,
                       raw_limited=int(p['raw_c']!=p['limited_c']),blend_limited=int(p['blend_c']!=p['clipped_c']))|p)
    return info,details


def drivers(root):
    old=Path(os.environ['CORE14'])
    new=root/'native/core.a'
    digest=json.loads((REF.parents[1]/'v0.1.1-dev14/bank/coverage.json').read_text())['dev14_core']
    assert rings.sha(old.read_bytes())==digest
    return [instrument(Path(os.environ[v]),core,root/'limits'/v,True)
            for v,core in [('APP14',old),('APP15',new)]]


def changed(root,players):
    edits=defaultdict(list)
    for r in read(root/'compact/three-edits.csv'):
        if float(r['change_vs_dev14']):edits[ident(r)].append(r)
    for row in read(root/'compact/three-rings.csv'):
        if int(row['edits_vs_dev14']):
            subset=edits.pop(ident(row))
            assert len(subset)==int(row['edits_vs_dev14'])
            yield row,subset,players,root
    assert not edits


def assess(root, jobs):
    dest=root/'compact'
    players=drivers(root)
    info,details=[],[]
    with ThreadPoolExecutor(jobs)as ex:
        for row,data in ex.map(analyze,changed(root,players)):
            info.append(row)
            details.extend(data)
    if not details:return
    write(dest/'limits-streams.csv',info)
    write(dest/'limits-frames.csv',details)
    paths=defaultdict(Counter)
    for row in details:
        for key in [(row['before'],row['after']),('all','all')]:
            c=paths[key]
            c['edits']+=1
            for k in ['raw_limited','blend_limited','agreed','null','following','onset']:
                c[k]+=int(row[k])
            c['max_change_c']=max(c['max_change_c'],abs(row['dev14_c']-row['dev15_c']))
    write(dest/'limits-summary.csv',[dict(before=k[0],after=k[1],**v)for k,v in sorted(paths.items())])
    print('Verified pre-publication measurements',sum(r['steps']for r in info),'steps',
          len(info),'edited streams',dict(paths['all','all']),flush=True)


if __name__=='__main__':
    assess(Path(os.environ['SCRATCH'])/'next',int(os.getenv('JOBS',2)))
