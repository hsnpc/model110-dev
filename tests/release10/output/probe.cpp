// Check public outputs with irregular blocks and an in-flight reference change.
#include "tuner.hpp"
#include "mono/mono_engine.hpp"
#include <array>
#include <cassert>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <vector>

using namespace model110;
int main(int argc, char** argv) {
    if (argc != 3) return 2;
    const int rate = std::stoi(argv[1]);
    std::ifstream source(argv[2], std::ios::binary | std::ios::ate);
    if (!source || source.tellg() <= 0) return 2;
    std::vector<float> pcm(std::size_t(source.tellg()) / sizeof(float));
    source.seekg(0);
    if (!source.read(reinterpret_cast<char*>(pcm.data()), pcm.size() * sizeof(float))) return 2;
    std::cout << std::setprecision(17);
    std::cerr << sizeof(detail::MonoEngine) << ' ' << sizeof(detail::LockInStrobeBank) << '\n';
    for (const std::string scenario : {"live", "locked", "preset", "pickup"}) {
        for (bool strong : {false, true}) {
            Config c;
            c.sampleRate = rate;
            c.noiseSuppression = strong ? NoiseSuppression::strong : NoiseSuppression::standard;
            c.gateDbfs = strong ? -68.0 : -66.0;
            if (scenario == "locked") c.lockedTargetHz = 349.228231433;
            if (scenario == "preset") {
                c.stringCount = 2;
                c.targetsHz[0] = 349.228231433;
                c.targetsHz[1] = 1046.5022612;
            }
            if (scenario == "pickup") c.inputProfile = InputProfile::pickup;
            Tuner engine(c);
            const auto run = [&](bool reset) {
                std::size_t pos = 0, step = 0;
                constexpr std::array<std::size_t, 5> blocks{17, 128, 251, 512, 96};
                bool muted = false;
                while (pos < pcm.size()) {
                    const auto count = std::min(blocks[step++ % blocks.size()], pcm.size() - pos);
                    if (scenario == "live") {
                        const auto ref = pos < rate * .76 ? 440.0 : pos < rate * .88 ? 390.0 : 490.0;
                        if (ref != c.referenceHz) {
                            c.referenceHz = ref;
                            engine.updateConfig(c);
                        }
                    }
                    if (reset && !muted && pos > .92 * rate) {
                        muted = true;
                        engine.setMuted(true);
                    }
                    engine.push(pcm.data() + pos, count, [&](const Frame& f) {
                        const auto& p = f.mono;
                        if (muted) assert(p.detection != Detection::tracked);
                        assert(std::isfinite(f.clarity));
                        if (p.detection == Detection::tracked) {
                            assert(p.hz > 0.0 && p.targetHz > 0.0 && std::isfinite(p.cents));
                            assert(std::abs(p.cents - 1200.0 * std::log2(p.hz / p.targetHz)) < 1e-6);
                            if (scenario == "live") {
                                const double note = 12 * std::log2(p.targetHz / c.referenceHz);
                                assert(std::abs(note - std::round(note)) < 1e-6);
                            }
                        }
                        std::cout << scenario << ',' << strong << ',' << reset << ',' << f.inputSamples
                                  << ',' << muted << ',' << c.referenceHz << ',' << p.hz << ',' << p.targetHz
                                  << ',' << int(p.detection) << ',' << f.clarity;
                        for (const auto& h : f.harmonics) {
                            if (h.detection == Detection::tracked) {
                                assert(std::isfinite(h.phaseRad) && std::isfinite(h.confidence));
                                assert(h.confidence >= 0 && h.confidence <= 1);
                                assert(h.hz > 0 && std::isfinite(h.cents));
                                assert(std::abs(h.targetHz - h.order * p.targetHz) < 1e-6);
                            }
                            std::cout << ',' << int(h.detection) << ',' << h.hz << ',' << h.targetHz
                                      << ',' << h.phaseRad << ',' << h.confidence;
                        }
                        std::cout << '\n';
                    });
                    pos += count;
                }
            };
            run(false);
            engine.reset();
            run(true);
        }
    }
}
