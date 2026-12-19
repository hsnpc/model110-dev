"""Add diagnostics to scratch copies of three MONO units and the offline MIC player."""
from pathlib import Path
import sys

app, strobe, work = map(Path, sys.argv[1:])
base = app / "app/src/main/cpp/mono"
work.mkdir(parents=True, exist_ok=True)
for name in ("selection.cpp", "mono_engine.cpp", "strobe.cpp"):
    path = strobe if name == "strobe.cpp" else base / name
    src = '#include <cstdio>\n' + path.read_text()

    def before(needle, value):
        global src
        if src.count(needle) != 1:
            raise ValueError(f"Unexpected source shape in {path} for {needle}")
        src = src.replace(needle, '    ' + value + '\n' + needle)

    def candidates(needle, label):
        before(needle, r'''{
        std::fprintf(stderr,"LABEL %llu", (unsigned long long)ctx_.sequence_);
        for (int i = 1; i <= hop.nActiveVoices; ++i) {
            const auto& c = hop.stateObs[i];
            if (c.valid) std::fprintf(stderr," %.3f,%.4f,%d,%d",c.hz,c.score,
                (int)hop.fromSubBass[i],(int)hop.fromShortTreble[i]);
        }
        std::fprintf(stderr,"\n");
    }'''.replace('LABEL', label))

    def row(needle, label, fmt, values):
        before(needle, 'std::fprintf(stderr,"' + label + ' %llu ' + fmt +
               '\\n",(unsigned long long)ctx_.sequence_,' + values + ');')

    if name == "mono_engine.cpp":
        candidates("    mergeSubBass(hop);", "A")
        candidates("        suppressOvertones(hop);", "B")
        candidates("    Frame published = selectAndPublish", "C")
    if name == "selection.cpp":
        call = "    const SwipeCandidate win = hmm_.step"
        candidates(call, "D")
        row(call, "E", "%.3f %.3f %.2f %d %d %.3f %d %d",
            "hmm_.activeHz_,hop.prePllF0,hop.prePllConf,hop.prePllTracks,verifiedLegatoState,"
            "legatoTargetHz_,(int)hop.onsetActive,(int)hop.inAttackBlank")
        row("    if (!win.valid) {", "F", "%.3f %.4f %d", "win.hz,win.score,(int)win.valid")
        row("    followContinuingOutput(result, win,", "G", "%.3f %.3f %d %d %d %d",
            "filteredHz,result.harmonics[0].hz,(int)sameNoteTrack,(int)semitoneOverlapHops_,"
            "(int)pegCatchupHops_,(int)slowPegVotes_")
    if name == "strobe.cpp":
        row("    if (commonNull) pegCatchupHops_ = 0;", "H", "%d %d %d %.2f %d %.3f",
            "(int)commonNull,(int)phase.crests,(int)phase.inliers,preLockCents,(int)preValidLock,prelimTarget")
    (work / name).write_text(src)

player = (Path(__file__).resolve().parents[2] / "real/play.cpp").read_text()
i = player.index('    std::printf("%llu,')
j = player.index('\n}', i)
player = player[:i] + r'''    std::printf("%llu,%d,%.12f,%.12f",static_cast<unsigned long long>(frame.inputSamples),
                int(tracked),frame.mono.hz,frame.mono.targetHz);
    for (const auto& h : frame.harmonics)
        std::printf(",%.12f,%.8f,%.6f,%.6f",h.hz,h.cents,h.phaseRad,h.confidence);
    std::putchar('\n');
''' + player[j:]
# Keep the original player header for byte-compatible comparison. The scorer
# skips that line. Data rows carry four additional columns for each band.
(work / "band.cpp").write_text(player)
