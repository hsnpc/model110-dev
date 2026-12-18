// MODEL 110 v0.0.7 MONO boundaries, POLY isolation and guide oscillator.
// Keep these release-specific checks separate from the historical Gemini totals.
#include "tuner.hpp"
#include "tone_synth.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <vector>

namespace {
using namespace model110;

template<class Function>
bool accepted(Function operation) {
    try {
        operation();
        return true;
    } catch (const std::invalid_argument&) {
        return false;
    }
}

bool configMatches(const Config& c, bool expected) {
    Config base;
    base.sampleRate = c.sampleRate;
    Tuner tuner(base);
    RealtimeTuner bridge(base);
    const bool created = accepted([&] { Tuner fresh(c); });
    const bool updated = accepted([&] { tuner.updateConfig(c); });
    const bool queued = accepted([&] { bridge.updateConfig(c); });
    const auto& got = tuner.config();
    const auto& want = expected ? c : base;
    return created == expected && updated == expected && queued == expected &&
           got.referenceHz == want.referenceHz && got.lockedTargetHz == want.lockedTargetHz &&
           got.stringCount == want.stringCount && got.targetsHz == want.targetsHz &&
           got.mode == want.mode;
}

// Project the final two seconds onto an exact sinusoid at the requested Hz.
// This checks the rendered guide frequency independently of tuner acquisition.
double magnitude(const std::vector<float>& signal, int rate, double hz) {
    double re = 0.0, im = 0.0;
    const double step = 6.283185307179586 * hz / rate;
    for (int n = 0; n < 2 * rate; ++n) {
        const double sample = signal[rate / 2 + n];
        re += sample * std::cos(step * n);
        im += sample * std::sin(step * n);
    }
    return std::hypot(re, im) / rate;
}

bool guideMatches(int rate, double hz, double previousLimit) {
    ToneSynthCore guide;
    guide.setSampleRate(static_cast<float>(rate));
    guide.setMasterVolume(0.75f, false);
    guide.setGuideTone(true, static_cast<float>(hz));
    guide.resetState();
    std::vector<float> pcm(5 * rate / 2);
    for (int i = 0; i < static_cast<int>(pcm.size()); i += 256)
        guide.renderFloat(pcm.data() + i, std::min(256, static_cast<int>(pcm.size()) - i), 1);
    if (!std::all_of(pcm.begin(), pcm.end(), [](float x) {
            return std::isfinite(x) && std::abs(x) <= 0.92f;
        })) return false;
    const double wanted = magnitude(pcm, rate, hz);
    return wanted > 0.05 && wanted > 4.0 * magnitude(pcm, rate, previousLimit);
}
}  // namespace

int main() {
    int failures = 0;
    std::puts("rate,reference,route,hz,expected,status");
    for (int sr : {44100, 48000}) {
        for (double reference : {390.0, 490.0}) {
            const bool low = reference == 390.0;
            const double root = reference * std::exp2((low ? -57.0 : 39.0) / 12.0);
            const double margin = root * std::exp2((low ? -55.0 : 55.0) / 1200.0);
            auto record = [&](const char* route, double hz, bool expected, bool pass) {
                std::printf("%d,%.0f,%s,%.8f,%s,%s\n", sr, reference, route, hz,
                            expected ? "allow" : "reject", pass ? "PASS" : "FAIL");
                if (!pass) ++failures;
            };
            Config c;
            c.sampleRate = sr;
            c.referenceHz = reference;
            c.lockedTargetHz = root;
            record("mono_lock", root, true, configMatches(c, true));
            c.lockedTargetHz = 0.0;
            c.stringCount = 1;
            c.targetsHz[0] = root;
            record("mono_preset", root, true, configMatches(c, true));
            c.targetsHz[0] = low ? 12.9 : 4900.1;
            record("mono_invalid", c.targetsHz[0], false, configMatches(c, false));
            c.mode = Mode::poly;
            c.stringCount = 2;
            c.targetsHz[1] = 220.0;
            c.targetsHz[0] = low ? 16.0 : 4800.0;
            record("poly_limit", c.targetsHz[0], true, configMatches(c, true));
            c.targetsHz[0] = margin;
            record("poly_outside", margin, false, configMatches(c, false));
            record("mono_guide", margin, true, guideMatches(sr, margin, low ? 16.0 : 4800.0));
        }
    }
    if (failures) std::fprintf(stderr, "%d range integration failures\n", failures);
    return failures ? 1 : 0;
}
