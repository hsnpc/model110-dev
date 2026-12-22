// Appended to the unchanged input loop of tests/real/play.cpp for host use.
// Each process starts with a new engine. Internal fields are emitted separately.
#ifdef MONO_DEV_TRACE
#include "dev_probe.hpp"
#endif

void capture(const model110::Frame& f, void*) {
    const auto pitch=[](const model110::Pitch& p) {
        std::printf(",%d,%.17g,%.17g,%.17g", int(p.detection),p.hz,p.targetHz,p.cents);
    };
    std::printf("%llu,%llu,%llu,%zu,%.17g,%.17g,%.17g,%.17g,%d,%d,%d,%d,%d,%zu",
                static_cast<unsigned long long>(f.sequence),
                static_cast<unsigned long long>(f.inputSamples),
                static_cast<unsigned long long>(f.centerSample),
                f.windowSamples,f.rms,f.rmsDbfs,f.peakDbfs,f.clarity,
                int(f.clipped),int(f.muted),int(f.mode),int(f.activeMode),
                f.matchedString,f.stringCount);
    pitch(f.mono);
    for (const auto& h:f.harmonics)
        std::printf(",%d,%u,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g",
                    int(h.detection),h.order,h.hz,h.targetHz,h.cents,
                    h.amplitude,h.confidence,h.phaseRad);
    for (const auto& s:f.strings) pitch(s);
    std::putchar('\n');
#ifdef MONO_DEV_TRACE
    std::fprintf(stderr,"%llu",static_cast<unsigned long long>(f.inputSamples));
    monoProbe.flush();
    std::fputc('\n',stderr);
    monoProbe={};
#endif
}

int main(int argc, char** argv) try {
    if (argc!=8) throw std::runtime_error("Use pcm rate mode reference path route target");
    model110::Config config;
    config.sampleRate=std::stoi(argv[2]);
    const std::string mode=argv[3], path=argv[5], route=argv[6];
    config.referenceHz=std::stod(argv[4]);
    if (mode=="prostrong" || mode=="basicstrong") {
        config.noiseSuppression=model110::NoiseSuppression::strong;
        if (mode=="basicstrong") config.gateDbfs=-68.0;
    } else if (mode!="standard") throw std::runtime_error("Bad mode");
    if (path=="pickup") config.inputProfile=model110::InputProfile::pickup;
    else if (path=="lock") config.lockedTargetHz=std::stod(argv[7]);
    else if (path=="preset") {
        const double target=std::stod(argv[7]);
        config.stringCount=3;
        config.targetsHz[0]=target * std::exp2(-5.0/12.0);
        config.targetsHz[1]=target;
        config.targetsHz[2]=target * std::exp2(5.0/12.0);
        config.monoSnapRangeCents=180.0;
    } else if (path!="auto") throw std::runtime_error("Bad path");
    if (route!="direct" && route!="mic") throw std::runtime_error("Bad route");
    play(argv[1],config,route=="mic");
    return std::fflush(stdout) || std::fflush(stderr) ? 2 : 0;
} catch (const std::exception& ex) {
    std::fprintf(stderr,"%s\n",ex.what());
    return 1;
}
