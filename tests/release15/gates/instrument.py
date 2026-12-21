"""Inject host-only diagnostics at known v014 scorer exits and tracker transitions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TESTS = HERE.parents[1]
sys.path.append(str(TESTS / 'release14/field'))
from build import build

EXPECTED = dict(scoring='fd19d7f6663ca98abfda249f9da6e1252dc478a991eb66b61781374265053177',
                selection='bc1e1d9204303da17194af4b797e6d16539234a5abea77f02a3c599403a15d00',
                mono_engine='345a95f8ff21e0bebda43456801a9a604b20118b6836e445b8dfd3161d4ea217')
CLIP = 'fdb950ee6c3e2e8ea87a2507b7e3a6c520c3b351ba19a29806788fcbfee0c24f'
OFFSETS = [0, 1024, 2048]
MODES = ['standard', 'prostrong', 'basic']
PROBES = (1739, 1605, 1617)
RATE = 48000
HOP = 1144

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))

def inventory():
    rows = read(HERE / 'inventory.csv')
    assert len(rows) == 43 and sum(r['proposed_action']=='Trace first' for r in rows)==15
    return {int(r['v014_scoring_line']):r for r in rows}

# Limit diagnostics to the chromatic treble passage. Every hop, including
# those outside the diagnostic passage, is still processed by the engine.
RANGE = '(ctx_.sequence_ >= 770 && ctx_.sequence_ <= 1270)'
REJECT = r"""
    const auto reject = [&](int line, double seed, double refined, const Peak* pk,
                             double margin, int reasons) {
        if (RANGE && refined >= 850.0) {
            std::fprintf(stderr, "%llu X %d %.17g %.17g %.8g %d %.7g %.7g %.7g %.7g %.7g %.7g %.7g %d\n",
                static_cast<unsigned long long>(ctx_.sequence_), line, seed, refined, peaks.bin,
                static_cast<int>(onsetActive), peaks.bgNoiseRatio, peaks.rawHiFlatness,
                pk ? pk->amplitude / std::max(1e-12, baseGate) : 0.0,
                pk ? pk->snr : 0.0, pk ? pk->coherence : 0.0, pk ? pk->sharpness : 0.0,
                margin, reasons);
        }
    };
""".replace('RANGE', RANGE)

OBS = r"""
    const auto observe = [&](char stage) {
        if (!RANGE) return;
        std::fprintf(stderr, "%llu %c", static_cast<unsigned long long>(ctx_.sequence_), stage);
        for (const auto& c : hop.stateObs) if (c.valid)
            std::fprintf(stderr," %.17g %.17g", c.hz, c.score);
        std::fputc('\n', stderr);
    };
""".replace('RANGE', RANGE)

PEAKS = r"""
    if (RANGE && hop.shortTreblePeaks) {
        const auto& sh = *hop.shortTreblePeaks;
        std::fprintf(stderr,"%llu S", static_cast<unsigned long long>(ctx_.sequence_));
        for (const auto& pk : sh.peaks) if (pk.hz >= 850.0)
            std::fprintf(stderr, " %.17g %.17g", pk.hz, pk.snr);
        std::fputc('\n', stderr);
    }
""".replace('RANGE', RANGE)

# Each margin is a selected scalar subtest, independent of the logical
# combination that triggered an exit. Missing margins are represented by NaN.
MARGINS = {
    143: 'initialFit.peaks[0] ? initialFit.peaks[0]->snr - 2.35 : NAN',
    988: 'static_cast<double>(tonalHarmCnt) - 1.0',
    1076: 'std::max(meanSharpness, p0Sharp) - ((cleanMidHigh1f || crispSingle815to1150) ? 0.58 : 0.62)',
    1084: 'lagClarity - 0.64',
    1094: 'meanSharpness - minSharpReq',
    1617: 'p0Pre ? p0Pre->snr - minP0SnrReq : NAN',
    1646: 'p0Mid->amplitude / localNb815 - minNbConc',
    1655: 'p0 ? p0->amplitude / std::max(1e-12,baseGate) - 0.30 : NAN',
    1661: 'p0->amplitude / localNbRms - 0.50',
    1667: 'p0->snr - 8.20',
    1684: 'p0->snr - (peaks.rawHiFlatness >= 0.56 ? 10.50 : 8.50)',
    1739: 'p0->snr - minGenSnr',
    1758: 'combScore - 0.05',
}
BITS = {
    1076: '(!sharpMainlobe && !confirmedLine) + 2*(!periodicPersist) + 4*(!cleanConcentration)',
    1739: '(subTonalCount >= 2) + 2*(subRawLowCount >= 1) + 4*(lowBodyRms >= highSpikeRms * 0.14) + 8*(!cleanDiscreteHiPeak) + 16*(!noMidOvertoneComb) + 32*(p0->sharpness < minGenSharp) + 64*(p0->snr < minGenSnr)',
}

def patch(source, name, bypass=0):
    if sha(source.encode()) != EXPECTED[name]:
        raise ValueError('Source identity mismatch for ' + name)
    def insert(key, value):
        nonlocal source
        assert source.count(key) == 1, key
        source = source.replace(key,value)
    if name == 'scoring':
        lines = source.splitlines(keepends=True)
        for n in inventory():
            assert lines[n-1].count('continue;') == 1
            if bypass:
                if n != bypass:
                    continue
                assert n in PROBES
                action = '{ if (refinedHz <= 1150.0) continue; }'
            else:
                hz = 'seedF' if n == 143 else 'refinedHz'
                fit = 'initialFit' if n < 223 else 'fit'
                action = (f'{{ reject({n}, seedF, {hz}, {fit}.peaks[0], '
                          f'{MARGINS.get(n,"NAN")}, {BITS.get(n,"0")}); continue; }}')
            lines[n-1] = lines[n-1].replace('continue;', action)
        source = ''.join(lines)
        if not bypass:
            key = '    for (auto& s : outStates)'
            insert(key, REJECT + key)
    elif name == 'mono_engine':
        key = '    analyseMidrange(hop, nsdf);'
        insert(key, OBS + key)
        for key,stage in [('analyseMidrange(hop, nsdf);','A'),('mergeShortWindow(hop, bootShort);','B'),
                          ('updatePersistence(hop);','D'),('suppressOvertones(hop);','F'),
                          ('verifyTreble(hop);','G'),('reconcileResonance(hop, nsdf);','H')]:
            insert(key, key + f" observe('{stage}');" + (PEAKS if stage=='B' else ''))
        key = '    recoverPartialSeries(published, hop, nsdf, establishedHz);'
        insert(key, f'    if ({RANGE}) ' + r'''std::fprintf(stderr,"%llu P %.17g 0\n",
        static_cast<unsigned long long>(ctx_.sequence_), published.mono.hz);
''' + key)
    elif name == 'selection':
        key = '    const bool effOnsetForHmm ='
        insert(key, OBS + "    observe('L');\n" + key)
        key = '    if (!win.valid) {'
        insert(key, f'    if ({RANGE}) ' + r'''std::fprintf(stderr,"%llu W %.17g %.17g\n",
        static_cast<unsigned long long>(ctx_.sequence_), win.valid ? win.hz : 0.0, win.score);
''' + key)
    return '#include <cmath>\n#include <cstdio>\n' + source

def compile_probe(cpp, archive, work, bypass):
    name = f'skip{bypass}' if bypass else 'trace'
    sources = []
    for unit in (['scoring'] if bypass else list(EXPECTED)):
        src = (cpp / 'mono' / (unit + '.cpp')).read_text()
        out = work / f'{name}-{unit}.cpp'
        out.write_text(patch(src,unit,bypass))
        sources.append(out)
    subprocess.run([os.getenv('CXX','g++'), '-O3', '-std=c++17', '-Wall','-Wextra','-Werror',
                    '-I'+str(cpp),work/'play.cpp',*sources,archive,'-pthread','-o',work/name],check=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('app','archive','pcm','work'):
        p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--bypass',nargs='+',type=int,choices=PROBES)
    p.add_argument('--candidate',action='store_true',help='Skip comparison against archived v014 full-stream hash on a candidate.')
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args()
    w=a.work.resolve()
    w.mkdir(exist_ok=True,parents=True)
    raw=a.pcm.read_bytes()
    assert sha(raw)==CLIP
    cpp=a.app/'app/src/main/cpp'
    refs={(r['mode'],int(r['pad'])):r['sha256'] for r in read(HERE / 'reference_streams.csv')}
    if a.candidate and a.bypass:
        p.error('Bypasses are paired only against v014')
    if not a.bypass:
        (w/'core.sha256').write_text(sha(a.archive.read_bytes())+'\n')
        build(a.app,a.archive,w/'play')
        for pad in OFFSETS:
            (w/f's{pad}.f32').write_bytes((bytes(4*pad)+raw)[:31*RATE*4])
    for skip in (a.bypass or [0]):
        compile_probe(cpp,a.archive,w,skip)
        def run(job):
            mode,pad=job
            name=f'{mode}-{pad}'
            pcm=w/f's{pad}.f32'
            args=['48000',mode,pcm]
            if skip:
                out=subprocess.check_output([w/f'skip{skip}',*args])
                (w/f'skip{skip}-{name}.csv').write_bytes(out)
            else:
                base=subprocess.check_output([w/'play',*args])
                if not a.candidate and (mode,pad)==('standard',0):
                    full=subprocess.check_output([w/'play','48000',mode,a.pcm])
                    assert sha(full)==refs[mode,pad] and full.startswith(base)
                    (w/'full.sha256').write_text(sha(full)+'\n')
                r=subprocess.run([w/'trace',*args],capture_output=True,check=True)
                assert base==r.stdout
                (w/f'base-{name}.csv').write_bytes(base)
                (w/f'trace-{name}.log').write_bytes(r.stderr)
            return skip,name
        with ThreadPoolExecutor(a.jobs) as pool:
            for result in pool.map(run, [(m,pad) for pad in OFFSETS for m in MODES]):
                print(*result,flush=True)

if __name__=='__main__':
    main()
