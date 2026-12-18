// Emit the native pitch and first strobe ring for one mono float32 stream.
#include "tuner.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <string_view>

using namespace model110;

namespace {
void emit(const Frame& f, void*) {
    const auto& h = f.harmonics[0];
    std::printf("%llu,%d,%.17g,%.17g,%d,%.17g,%.17g,%.17g\n",
                static_cast<unsigned long long>(f.inputSamples),
                f.mono.detection == Detection::tracked, f.mono.hz, f.mono.targetHz,
                h.detection == Detection::tracked, h.confidence, h.phaseRad, h.cents);
}
}

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    Config c{};
    c.sampleRate = std::atoi(argv[1]);
    c.referenceHz = std::atof(argv[2]);
    const std::string_view mode = argv[3];
    if (mode != "standard" && mode != "strong") return 2;
    const bool strong = mode == "strong";
    c.mode = Mode::mono;
    c.inputProfile = InputProfile::mic;
    c.responseMode = ResponseMode::standard;
    c.noiseSuppression = strong ? NoiseSuppression::strong : NoiseSuppression::standard;
    c.gateDbfs = strong ? -68.0 : -66.0;
    Tuner tuner(c);
    std::array<float, 256> buf{};
    while (const auto n = std::fread(buf.data(), sizeof(float), buf.size(), stdin))
        tuner.push(buf.data(), n, emit, nullptr);
    return std::ferror(stdin) || std::fflush(stdout) != 0;
}
