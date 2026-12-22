// Host-only callback contract for the MONO continuation probes.
#include "tuner.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <string_view>
#include <vector>

using namespace model110;
namespace {
void emit(const Frame& f) {
    std::printf("%llu,%llu,%llu,%zu,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%d",
        static_cast<unsigned long long>(f.inputSamples), static_cast<unsigned long long>(f.sequence),
        static_cast<unsigned long long>(f.centerSample), f.windowSamples, static_cast<int>(f.mono.detection),
        f.mono.hz, f.mono.cents, f.mono.targetHz, f.rms, f.clarity, f.matchedString);
    for (const auto& h : f.harmonics)
        std::printf(",%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g", static_cast<int>(h.detection),
                    h.hz, h.targetHz, h.cents, h.phaseRad, h.amplitude, h.confidence);
    std::putchar('\n');
}
}

int main(int argc, char** argv) {
    if (argc!=6) return 2;
    Config c;
    c.sampleRate=std::atoi(argv[1]);
    c.referenceHz=std::atof(argv[2]);
    const std::string_view mode=argv[3], route=argv[4];
    const double f=std::atof(argv[5]);
    if (mode!="standard") c.noiseSuppression=NoiseSuppression::strong;
    if (mode=="basic") c.gateDbfs=-68.0;
    if (route=="pickup") c.inputProfile=InputProfile::pickup;
    if (route=="locked") c.lockedTargetHz=f;
    if (route=="preset") {
        c.stringCount=3;
        c.targetsHz[0]=f*0.75;
        c.targetsHz[1]=f;
        c.targetsHz[2]=f*1.5;
    }
    std::vector<float> pcm;
    float block[512];
    while (auto count=std::fread(block,sizeof(float),512,stdin))
        pcm.insert(pcm.end(),block,block+count);
    if (pcm.empty() || std::ferror(stdin)) return 3;
    Tuner tuner(c);
    if (route=="reset") {
        tuner.push(pcm.data(),std::min(pcm.size(),std::size_t(1.45*c.sampleRate)),[](const Frame&){});
        tuner.reset();
    }
    constexpr std::size_t pattern[]={1,115,257,63,1021,197,32,480};
    std::size_t k=0;
    for (std::size_t i=0; i<pcm.size();) {
        auto n=std::min(pcm.size()-i,route=="split"?pattern[(k++)%8]:std::size_t(256));
        tuner.push(pcm.data()+i,n,emit);
        i+=n;
    }
    return std::fflush(stdout)!=0;
}
