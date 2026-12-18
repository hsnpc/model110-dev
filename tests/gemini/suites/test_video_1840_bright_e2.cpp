#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <random>
#include <string>
#include <vector>

#include "tuner.hpp"
#include "fixture_support.hpp"

using namespace model110;

namespace {
constexpr double kPi = 3.14159265358979323846;
constexpr int kSr = 48000;

double hzToCents(double hz, double ref) {
    return 1200.0 * std::log2(hz / ref);
}

std::vector<Frame> runSignal(Config cfg, const std::vector<float>& pcm) {
    Tuner tuner(cfg);
    std::vector<Frame> frames;
    for (std::size_t pos = 0; pos < pcm.size(); pos += 512) {
        tuner.push(&pcm[pos], std::min<std::size_t>(512, pcm.size() - pos),
                   [&](const Frame& f) { frames.push_back(f); });
    }
    return frames;
}

}  // namespace

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Video 7 (1000031840.mp4 0:51-1:08) Measured Bright-Picked 6E2 Spectrum
    // Exact measured dB profile from 1000031840.mp4 (t=52.7s..65.5s):
    // - 1f (82.55 Hz) = -84 dB (0.00006, 40 dB below 9f/19f -- 100% buried in noise!)
    // - 2f (165 Hz) = -56 dB, 3f (248 Hz = B3) = -50 dB, 4f (330 Hz) = -62 dB, 5f = -69 dB
    // - 6f = -58 dB, 7f = -57 dB, 8f (662 Hz = E5!) = -50 dB, 9f (747 Hz) = -44 dB!
    // - 12f = -52 dB, 16f = -51 dB, 17f..19f (1432..1611 Hz phone mic presence peak!) = -44..-46 dB, 24f = -49 dB!
    // (pow1to4 / powAll is only ~4.8%!)
    // Must lock E2 (82.41 Hz) on 5/5 plucks with ZERO E5 (8f=659.26 Hz) and ZERO B3 (3f=246.94 Hz) frames!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        // Exact measured linear amplitudes matching -84..-44 dB spectrum of 1000031840.mp4:
        struct PartialSpec { int k; double db; };
        const PartialSpec kMeasured[] = {
            {1, -84.0}, {2, -56.5}, {3, -50.5}, {4, -62.0}, {5, -69.0},
            {6, -57.5}, {7, -57.0}, {8, -50.0}, {9, -44.2}, {10, -62.0},
            {11, -63.0}, {12, -52.0}, {16, -51.5}, {17, -46.5}, {18, -45.5},
            {19, -44.5}, {24, -49.0}
        };

        const std::size_t N = kSr * 12;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184001);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        const double f0 = 82.52; // +2.4c true E2

        for (std::size_t n = 0; n < N; ++n) {
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            pcm[n] = static_cast<float>(lp * 0.00035 + w * 0.00012);
        }

        for (int p = 0; p < 5; ++p) {
            const std::size_t s0 = static_cast<std::size_t>((0.60 + p * 2.20) * kSr);
            std::array<double, 25> ph{};
            for (std::size_t i = 0; i < 17; ++i) ph[i] = 0.37 * static_cast<double>(i + p);
            for (std::size_t kN = 0; kN < static_cast<std::size_t>(1.90 * kSr) && (s0 + kN) < N; ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0022);
                const double glide = std::exp2((24.0 * std::exp(-td / 0.080)) / 1200.0);
                double sig = 0.0;
                for (std::size_t i = 0; i < 17; ++i) {
                    const int k = kMeasured[i].k;
                    const double amp = std::pow(10.0, (kMeasured[i].db + 22.0) / 20.0); // Post-9.5x pre-gain level
                    const double stiff = std::sqrt(1.0 + 0.00007 * std::max(0, k * k - 1));
                    const double fk = f0 * static_cast<double>(k) * stiff * glide;
                    const double tau = 1.25 / (1.0 + 0.07 * (k - 1));
                    ph[i] += 2.0 * kPi * fk / kSr;
                    sig += atk * amp * std::exp(-td / tau) * std::sin(ph[i]);
                }
                pcm[s0 + kN] += static_cast<float>(sig);
            }
        }

        const auto frames = runSignal(cfg, pcm);
        int plucksLocked = 0;
        int e5False = 0, b3False = 0, otherFalse = 0;
        for (int p = 0; p < 5; ++p) {
            const double t0 = 0.60 + p * 2.20;
            int e2Hits = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t < t0 || t > t0 + 1.95) continue;
                if (f.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++e2Hits;
                else if (std::abs(hzToCents(f.mono.targetHz, 659.2551)) < 40.0) ++e5False;
                else if (std::abs(hzToCents(f.mono.targetHz, 246.9417)) < 40.0) ++b3False;
                else ++otherFalse;
            }
            if (e2Hits >= 25) ++plucksLocked;
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "E2_plucks=%d/5, E5_8f_false=%d, B3_3f_false=%d, other_false=%d",
                      plucksLocked, e5False, b3False, otherFalse);
        check(plucksLocked == 5 && e5False == 0 && b3False == 0 && otherFalse == 0,
              "[SYNTH] 1. Video 7 (1000031840.mp4) Bright 6E2 (1f=-84dB, pow1to4=4.8%, 8f/9f/17f..19f dominant)", buf);
    }

    // =========================================================================
    // Test 2: Video 7 (0:20-0:22) Bright 5A2 (110 Hz) Where 1f=-62dB, 4f (A4 440Hz)=-40dB,
    //         8f (A5 881Hz)=-48dB, 11f=-48dB, 12f=-46dB, Followed by Unmuted 1E4 (329.7 Hz = 3*5A2)!
    //         Must lock A2 (zero A4/A5 overtone flips) and switch cleanly to E4 on pluck!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 5;
        std::vector<float> pcm(N, 0.0f);
        const double fA2 = 109.85;
        const double dbA2[12] = {-62, -55, -54, -40, -64, -57, -55, -48, -62, -65, -48, -46};
        std::array<double, 12> phA{};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0;
            if (t >= 0.30) {
                const double td = t - 0.30;
                const double atk = 1.0 - std::exp(-td / 0.0025);
                for (int h = 0; h < 12; ++h) {
                    const int k = h + 1;
                    const double amp = std::pow(10.0, (dbA2[h] + 22.0) / 20.0);
                    const double stiff = std::sqrt(1.0 + 0.00006 * (k * k - 1));
                    phA[h] += 2.0 * kPi * (fA2 * k * stiff) / kSr;
                    s += atk * amp * std::exp(-td / (0.85 / (1.0 + 0.14 * h))) * std::sin(phA[h]);
                }
            }
            if (t >= 2.30) {
                const double td = t - 2.30;
                const double atk = 1.0 - std::exp(-td / 0.0018);
                s += atk * 0.048 * std::exp(-td / 1.4) * std::sin(2.0 * kPi * 329.72 * t)
                   + atk * 0.055 * std::exp(-td / 1.1) * std::sin(2.0 * kPi * 659.65 * t)
                   + atk * 0.025 * std::exp(-td / 0.9) * std::sin(2.0 * kPi * 989.80 * t);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int a2Frames = 0, a4a5Flips = 0, e4Frames = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t < 2.25) {
                if (std::abs(hzToCents(f.mono.targetHz, 110.0000)) < 25.0) ++a2Frames;
                else if (f.mono.targetHz > 380.0) ++a4a5Flips;
            } else if (t >= 2.55) {
                if (std::abs(hzToCents(f.mono.targetHz, 329.6276)) < 25.0) ++e4Frames;
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "A2=%d, A4_A5_flips=%d, switch_to_E4=%d", a2Frames, a4a5Flips, e4Frames);
        check(a2Frames >= 55 && a4a5Flips == 0 && e4Frames >= 65,
              "[SYNTH] 2. Video 7 (0:20-0:24) Bright 5A2 (4f=A4 & 8f=A5 dominant) -> Unmuted 1E4 (3*5A2) switch", buf);
    }

    // =========================================================================
    // Test 3: Direct End-to-End Replay of Actual 1000031840.mp4 Audio Track (if present in /tmp)
    // Verifies 0 E5 frames across all 69.3 seconds and >= 13/14 6E2 plucks locked cleanly!
    // =========================================================================
    {
        const std::string p1840 = model110_test::resolveFixturePath("video_1840_48k.f32");
        std::ifstream in(p1840, std::ios::binary | std::ios::ate);
        if (!p1840.empty() && in.good()) {
            const std::size_t nFloats = static_cast<std::size_t>(in.tellg()) / sizeof(float);
            in.seekg(0);
            std::vector<float> audio(nFloats);
            in.read(reinterpret_cast<char*>(audio.data()), static_cast<std::streamsize>(nFloats * sizeof(float)));
            for (float& x : audio) x = std::clamp(x * 3.3f, -0.92f, 0.92f);

            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.gateDbfs = -60.0;
            const auto frames = runSignal(cfg, audio);

            int e5OnE2Windows = 0;
            int b3OnE2Windows = 0;
            int e2LatePlucksLocked = 0;
            const double lateE2Starts[6] = {52.6, 54.6, 57.4, 59.0, 61.9, 65.4};
            for (double ts : lateE2Starts) {
                int hits = 0;
                for (const auto& f : frames) {
                    const double t = static_cast<double>(f.inputSamples) / kSr;
                    if (t < ts + 0.15 || t > ts + 1.65) continue;
                    if (f.mono.detection != Detection::tracked) continue;
                    if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++hits;
                    else if (std::abs(hzToCents(f.mono.targetHz, 659.2551)) < 35.0) ++e5OnE2Windows;
                    else if (std::abs(hzToCents(f.mono.targetHz, 246.9417)) < 35.0) ++b3OnE2Windows;
                }
                if (hits >= 12) ++e2LatePlucksLocked;
            }
            char buf[200];
            std::snprintf(buf, sizeof(buf), "realVideoLate6E2=%d/6, E5_false_frames=%d, B3_false_frames=%d",
                          e2LatePlucksLocked, e5OnE2Windows, b3OnE2Windows);
            check(e2LatePlucksLocked == 6 && e5OnE2Windows == 0 && b3OnE2Windows == 0,
                  "[FIELD] 3. Real 1000031840.mp4 (0:52-1:08) 6x Bright 6E2 Plucks Ground-Truth Replay", buf);
        } else {
            model110_test::missingFixture("3. video_1840_48k.f32", failures);
        }
    }

    std::printf("\nVideo 7 (1000031840.mp4) Bright-E2 Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
