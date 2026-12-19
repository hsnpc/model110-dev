// Replay one mono float32 stream without Android front-end processing.
#include "tuner.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <string_view>

namespace {
using namespace model110;
void emit(const Frame& f, void*) {
    std::printf("%llu,%d,%.17g,%.17g,%.17g,%.17g",
        static_cast<unsigned long long>(f.inputSamples), f.mono.detection==Detection::tracked,
        f.mono.hz, f.mono.targetHz, f.rmsDbfs, f.clarity);
    for (const auto& h : f.harmonics) {
        std::printf(",%d,%.17g,%.17g,%.17g,%.17g,%.17g",
            h.detection==Detection::tracked, h.hz, h.cents, h.amplitude, h.confidence, h.phaseRad);
    }
    std::putchar('\n');
}
}

int main(int argc, char** argv) {
    if (argc != 5) return 2;
    using namespace model110;
    Config c{};
    c.sampleRate=std::atoi(argv[1]);
    c.referenceHz=std::atof(argv[2]);
    const std::string_view mode=argv[3], profile=argv[4];
    if ((mode!="standard" && mode!="strong") || (profile!="mic" && profile!="pickup")) return 2;
    const bool strong=mode=="strong";
    c.mode=Mode::mono;
    c.inputProfile=profile=="mic"?InputProfile::mic:InputProfile::pickup;
    c.responseMode=ResponseMode::standard;
    c.noiseSuppression=strong?NoiseSuppression::strong:NoiseSuppression::standard;
    c.gateDbfs=strong?-68.0:-66.0;
    Tuner tuner(c);
    std::array<float,256> data{};
    while (const auto n=std::fread(data.data(),sizeof(float),data.size(),stdin))
        tuner.push(data.data(),n,emit,nullptr);
    return std::ferror(stdin)||std::fflush(stdout)!=0;
}
