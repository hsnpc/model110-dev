// Measure the CPU consumed by the calling thread, excluding input construction.
#include <algorithm>
#include "tuner.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <time.h>
#include <vector>

static double seconds() {
    timespec ts{};
    if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts)) std::abort();
    return ts.tv_sec + 1e-9 * ts.tv_nsec;
}

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    const std::string kind = argv[1];
    const int rounds = std::atoi(argv[2]);
    model110::Config c;
    c.sampleRate = 48000;
    constexpr int duration = 5;
    std::vector<float> x(c.sampleRate * duration);
    const double base = kind == "cycle" ? 440.0 : kind == "bass" ? 91.31 : kind == "treble" ? 3150.4 : 452.85;
    double phase = 0;
    const double tau = 2 * std::acos(-1.);
    for (unsigned i = 0; i < x.size(); ++i) {
        const double t = i / double(c.sampleRate);
        const double off = kind == "cycle" ? 16 * std::sin(std::max(0., t - .39) * tau * 2.2) :
            kind == "modulation" ? 18 * std::sin(t * tau * 2.19) :
            kind == "turn" ? 24 * std::clamp((std::fmod(t, 1.25) - 0.40) * 3., 0., 1.) : 0.;
        phase += tau * base * std::exp2(off / 1200.) / c.sampleRate;
        const double gain = kind == "silent" ? 0.0 : std::min(1.0, 80 * t) * 0.12;
        x[i] = static_cast<float>(gain * (std::sin(phase) + .45 * std::sin(2 * phase) +
            .23 * std::sin(3 * phase) + .14 * std::sin(4 * phase)));
    }
    for (int k = -1; k < rounds; ++k) {
        model110::Tuner tuner(c);
        int calls = 0;
        double check = 0;
        const auto begin = seconds();
        for (std::size_t j = 0; j < x.size(); j += 480) {
            tuner.push(x.data() + j, 480, [&](const auto& frame) {++calls; check += frame.mono.hz;});
        }
        const double elapsed = seconds() - begin;
        if (k >= 0) std::printf("%s,%d,%d,%.8f,%.7f\n", kind.c_str(), k, calls, check, 100 * elapsed / duration);
    }
}
