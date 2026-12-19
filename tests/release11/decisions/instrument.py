"""Build diagnostic objects in a temporary directory. Each edit has a unique anchor."""
import os
import subprocess


def edit(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError('Source does not match the reviewed layout at ' + anchor)
    return text.replace(anchor, replacement)


def instrument(source, raw):
    if source == 'mono_engine':
        prefix = r'''
    trace11::sample = result.inputSamples;
    trace11::event("entry", hmm_.activeHz_, hmm_.voicedHops_, hop.prePllF0, hop.prePllConf, hop.prePllTracks);
'''
        raw = edit(raw, '    analyseMidrange(hop, nsdf);', prefix + '    analyseMidrange(hop, nsdf);')
        for call in ('analyseMidrange(hop, nsdf);', 'mergeShortWindow(hop, bootShort);',
                     'mergeLongWindow(hop, result, nsdf);', 'mergeSubBass(hop);',
                     'updatePersistence(hop);', 'suppressOvertones(hop);',
                     'verifyTreble(hop);', 'reconcileResonance(hop, nsdf);'):
            stage = call.split('(')[0]
            raw = edit(raw, call, call + f' trace11::states("{stage}", hop);')
        call = 'Frame published = selectAndPublish(hop, result, hmmEnvRms);'
        raw = edit(raw, call, call + ' trace11::event("selected", published.mono.hz);')
    elif source == 'selection':
        before = '    // Execute verified all-register causal legato handoff'
        series = '    checkSeriesTransitions(hop, hmmEnvRms, effAttackBlank);'
        anchor = series if series in raw else before
        raw = edit(raw, anchor, r'''
    trace11::states("preSeries", hop);
    trace11::event("proposed", legatoTargetHz_, legatoSwitchHops_);
    for (const auto& sl : suppressedLegato_)
        if (sl.hops && sl.hz > 0) trace11::event("suppressed", sl.hz, sl.hops);
''' + anchor)
        raw = edit(raw, before, r'''
    trace11::states("preOverride", hop);
    trace11::event("retained", legatoTargetHz_, legatoSwitchHops_);
''' + before)
        call = 'recordSuppressedLegatoNote(hmm_.activeHz_, curOldAmp, holdH);'
        raw = edit(raw, call, 'trace11::event("write", hmm_.activeHz_, holdH, curOldAmp); ' + call)
        call = '    const SwipeCandidate win = hmm_.step'
        raw = edit(raw, call, r'''
    trace11::states("hmmInput", hop);
    trace11::event("flags", verifiedLegatoState, effOnsetForHmm, effAttackBlank,
                   hop.hardPluckOnset, hop.semitoneSwitchOnset, hop.confirmedTrebleRestrike);
''' + call)
        call = '    if (!win.valid) {'
        raw = edit(raw, call, r'''
    trace11::event("winner", win.valid, win.hz, win.score, hmm_.activeHz_);
''' + call)
        call = '    followContinuingOutput(result,'
        raw = edit(raw, call, '    trace11::event("loop", filteredHz);\n' + call)
    elif source == 'transitions':
        anchor = '    return std::abs(cents(line, predicted)) < 12.0;'
        raw = edit(raw, anchor, r'''    trace11::event("fit", order, count, predicted, line, cents(line, predicted));
''' + anchor)
        call = '        if (!winner.valid || winner.stateIdx != next.stateIdx) continue;'
        raw = edit(raw, call, '        trace11::event("preview", next.hz, winner.valid, winner.hz);\n' + call)
        anchor = '        return measured;'
        raw = edit(raw, anchor, r'''        trace11::event("series", order, fundamental->hz, earlier->hz, hits, measured);
''' + anchor)
    elif source == 'scoring':
        # Keep original line numbers. A gate is reported only if the seed exits
        # before reaching state assignment. Inner-loop continues get overwritten.
        anchor = 'const double seedF = rawPool[idx];'
        begin = raw.index(anchor)
        end = raw.index('const int stateIdx = resolveHmmStateIndex', begin)
        body = raw[begin:end].replace('continue;', '{ exit11.site=__LINE__; continue; }')
        body = edit(body, anchor, anchor + ' trace11::Seed exit11{seedF, peaks.bin};')
        raw = raw[:begin] + body + ('exit11.site=0; trace11::event("score", peaks.bin, seedF, '
                                    'refinedHz, totalScore, effClarity); ') + raw[end:]
    return '#include "observe.hpp"\n#line 1\n' + raw


HEADER = r'''#pragma once
#include <cstdio>
namespace trace11 {
inline unsigned long long sample = 0;
inline bool focus() {return FOCUS_EXPRESSION;}
template<class ...T> void event(const char* tag, T... values) {
    if (!focus()) return;
    std::fprintf(stderr, "%llu %s", sample, tag);
    (std::fprintf(stderr, " %.12g", static_cast<double>(values)), ...);
    std::fputc('\n',stderr);
}
struct Seed {
    double hz, bin;
    int site = 0;
    ~Seed() { if (site) event("gate", bin, hz, site); }
};
template<class H> void states(const char* stage, const H& hop) {
    if (!focus()) return;
    for (const auto& c : hop.stateObs) if(c.valid)
        event(stage, c.stateIdx, c.hz, c.score, c.clarity,
              hop.fromShortTreble[c.stateIdx], hop.fromSubBass[c.stateIdx]);
}
}
'''

# The stock play driver omits harmonics. A callback-only observer linked
# directly to the untouched archive independently checks all four bands.
CALLBACK = r'''
    std::fprintf(stderr,"@%llu",static_cast<unsigned long long>(frame.inputSamples));
    for (const auto& h : frame.harmonics)
        std::fprintf(stderr," %d %.17g %.17g %.17g",int(h.detection),h.hz,h.phaseRad,h.confidence);
    std::fputc('\n',stderr);
'''


def build(cpp, archive, source, tmp, targets):
    expr = ' || '.join(f'(sample >= {lo} && sample <= {hi})' for lo, hi in targets)
    (tmp / 'observe.hpp').write_text(HEADER.replace('FOCUS_EXPRESSION', expr))
    driver = tmp / 'capture.cpp'
    marker = 'void emit(const model110::Frame& frame, void*) {'
    driver.write_text(edit(source.read_text(), marker, marker + CALLBACK))
    sources = []
    for name in ('mono_engine', 'selection', 'scoring', 'transitions'):
        src = cpp / 'mono' / (name + '.cpp')
        if name == 'transitions' and not src.exists():
            continue
        dst = tmp / src.name
        dst.write_text(instrument(name, src.read_text()))
        sources.append(dst)
    cmd = [os.environ.get('CXX', 'g++'), '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
           '-I' + str(cpp), driver]
    for label, files in [('observer', []), ('probe', sources)]:
        subprocess.run([*cmd, *files, archive, '-pthread', '-o', tmp / label], check=True)
