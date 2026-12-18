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

// Exact smooth pre-gain from android_jni_bridge.cpp
float applySmoothPreGainBlock(float* monoBuf,
                              std::size_t chunk,
                              float currentGain,
                              float targetGain,
                              float blockPeak,
                              int& holdSamples) noexcept {
    if (chunk == 0) return currentGain;
    float nextGain = currentGain;
    if (blockPeak >= 0.995f) {
        nextGain = 1.0f;
        holdSamples = 10560;
    } else {
        const float maxSafe = (blockPeak > 1e-6f) ? (0.84f / blockPeak) : targetGain;
        if (currentGain > maxSafe) {
            nextGain = std::max(1.0f, maxSafe);
            holdSamples = 10560;
        } else if (holdSamples > 0) {
            holdSamples = std::max(0, holdSamples - static_cast<int>(chunk));
            nextGain = std::min(currentGain, maxSafe);
        } else {
            nextGain = std::min({targetGain, maxSafe, currentGain * 1.015f});
        }
    }
    const float invN = 1.0f / static_cast<float>(chunk);
    const float dG = (nextGain - currentGain) * invN;
    float g = currentGain;
    for (std::size_t i = 0; i < chunk; ++i) {
        g += dG;
        const float s = monoBuf[i];
        const float absS = std::abs(s);
        if (blockPeak < 0.995f && absS * g > 0.88f && absS > 1e-6f) {
            g = std::max(1.0f, 0.88f / absS);
        }
        monoBuf[i] = s * g;
    }
    return nextGain;
}

std::vector<Frame> runSignal(Config cfg, const std::vector<float>& pcm) {
    Tuner tuner(cfg);
    std::vector<Frame> frames;
    for (std::size_t pos = 0; pos < pcm.size(); pos += 256) {
        tuner.push(&pcm[pos], std::min<std::size_t>(256, pcm.size() - pos),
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
    // Test 1: Video 9 (1000031842.mp4 0:00-0:12) Loud Initial A5 Screen-Tap Followed
    //         by Silence Below -66 dB Gate and Quiet/Normal 6E2 Plucks!
    //         Previously: releaseEnvRms_ & minPostReleaseRms_ froze across sub-gate silence,
    //         causing zombieTailBlocked to swallow 0:03, 0:06, 0:10, 0:18, 0:55 plucks!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -66.0;

        const std::size_t N = kSr * 12;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184201);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.992 * lp + 0.008 * w;
            double s = lp * 0.00010 + w * 0.00004; // Quiet room below -66 dB gate

            // 0.05..0.35s: Loud 0.16 FS A5 (876.8 Hz) tap/voice transient!
            if (t >= 0.05 && t <= 0.35) {
                const double td = t - 0.05;
                s += 0.16 * std::exp(-td / 0.09) * (std::sin(2.0 * kPi * 876.8 * t) +
                                                    0.4 * std::sin(2.0 * kPi * 1753.6 * t));
            }

            // 4 normal/quiet 6E2 plucks (40x quieter than the initial A5 tap!) at t=1.6, 4.0, 6.4, 8.8s
            for (int p = 0; p < 4; ++p) {
                const double t0 = 1.60 + p * 2.40;
                if (t >= t0 && t <= t0 + 2.0) {
                    const double td = t - t0;
                    const double atk = 1.0 - std::exp(-td / 0.004); // Gentle thumb/finger attack
                    const double f0 = 82.17; // -5.0c E2
                    for (int k = 2; k <= 9; ++k) {
                        const double amp = (0.0022 / std::sqrt(k - 1.0));
                        const double tau = 1.25 / (1.0 + 0.15 * (k - 2));
                        s += atk * amp * std::exp(-td / tau) * std::sin(2.0 * kPi * (f0 * k) * td);
                    }
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int plucksLocked = 0;
        for (int p = 0; p < 4; ++p) {
            const double t0 = 1.60 + p * 2.40;
            int hits = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= t0 && t <= t0 + 1.9 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                    ++hits;
                }
            }
            if (hits >= 35) ++plucksLocked;
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "quiet6E2PlucksAfterLoudA5=%d/4", plucksLocked);
        check(plucksLocked == 4,
              "[SYNTH] 1. Video 9 Post-Loud-A5 Sub-Gate Silence Recovery (4/4 quiet 6E2 plucks locked)", buf);
    }

    // =========================================================================
    // Test 2: Video 9 Stationary 60.6 Hz Appliance Comb (121.2, 181.8, 243.1, 303.0 Hz)
    //         Sitting 3.3 Hz Below 6E2's 3f (246.4 Hz) & 2B3's 1f (246.94 Hz)!
    //         Must output ZERO B1/B0 frames AND ZERO -15c..-32c downward drag on 6E2 or 2B3!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -66.0;

        const std::size_t N = kSr * 9;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184202);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;

        const double fE2 = 82.4069 * std::exp2(-5.0 / 1200.0); // -5.0c true E2
        const double fB3 = 246.9417;                           // 0.0c true B3

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.992 * lp + 0.008 * w;
            // Continuous background room noise + 30.30/60.60 Hz appliance harmonic comb (121.2, 181.8, 243.1, 303.0 Hz)
            double s = lp * 0.00012 + w * 0.00005
                     + 0.00022 * std::sin(2.0 * kPi * 30.30 * t)
                     + 0.00016 * std::sin(2.0 * kPi * 60.60 * t)
                     + 0.00018 * std::sin(2.0 * kPi * 121.20 * t)
                     + 0.00036 * std::sin(2.0 * kPi * 181.75 * t)
                     + 0.00042 * std::sin(2.0 * kPi * 243.15 * t)  // 3.3 Hz below 6E2 3f (246.5 Hz)!
                     + 0.00015 * std::sin(2.0 * kPi * 303.00 * t);

            // Pluck 6E2 (-5.0c) at t = 1.50s
            if (t >= 1.50 && t <= 4.80) {
                const double td = t - 1.50;
                const double atk = 1.0 - std::exp(-td / 0.0025);
                for (int k = 2; k <= 10; ++k) {
                    const double amp = (k == 3) ? 0.0032 : (0.0028 / std::sqrt(k - 1.0));
                    const double tau = (k <= 4) ? 1.25 : 0.35;
                    const double stiff = std::exp2((0.10 * (k * k - 1)) / 1200.0);
                    s += atk * amp * std::exp(-td / tau) * std::sin(2.0 * kPi * (fE2 * k * stiff) * td);
                }
            }
            // Pluck 2B3 (0.0c) at t = 5.40s
            if (t >= 5.40 && t <= 8.20) {
                const double td = t - 5.40;
                const double atk = 1.0 - std::exp(-td / 0.0020);
                for (int k = 1; k <= 5; ++k) {
                    const double amp = 0.0034 / std::pow(k, 0.65);
                    const double tau = 1.20 / (1.0 + 0.18 * (k - 1));
                    s += atk * amp * std::exp(-td / tau) * std::sin(2.0 * kPi * (fB3 * k) * td);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int b1OrB0Frames = 0, e2Frames = 0, b3Frames = 0;
        double minE2Cents = 99.0, maxE2Cents = -99.0;
        double minB3Cents = 99.0, maxB3Cents = -99.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (f.mono.targetHz < 70.0) {
                ++b1OrB0Frames;
            } else if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                ++e2Frames;
                if (t >= 1.85) {
                    minE2Cents = std::min(minE2Cents, f.mono.cents);
                    maxE2Cents = std::max(maxE2Cents, f.mono.cents);
                }
            } else if (std::abs(hzToCents(f.mono.targetHz, 246.9417)) < 25.0) {
                ++b3Frames;
                if (t >= 5.75) {
                    minB3Cents = std::min(minB3Cents, f.mono.cents);
                    maxB3Cents = std::max(maxB3Cents, f.mono.cents);
                }
            }
        }
        char buf[240];
        std::snprintf(buf, sizeof(buf),
                      "B1_B0_false=%d, E2=%d [%.2f..%.2fc vs -5.0c], B3=%d [%.2f..%.2fc vs 0.0c]",
                      b1OrB0Frames, e2Frames, minE2Cents, maxE2Cents, b3Frames, minB3Cents, maxB3Cents);
        check(b1OrB0Frames == 0 && e2Frames >= 65 && b3Frames >= 65 &&
              minE2Cents >= -6.6 && maxE2Cents <= -3.6 &&
              minB3Cents >= -1.2 && maxB3Cents <= +1.2,
              "[SYNTH] 2. Video 9 Stationary 60.6Hz Appliance Comb (243.15Hz spur next to E2-3f & B3-1f)", buf);
    }

    // =========================================================================
    // Test 3: Direct End-to-End Ground-Truth Replay of 71.3s 1000031842.mp4 Audio
    //         Across Both Low Oboe Raw Mic Level (0.011x) and Higher Level (0.035x),
    //         Including Pre-Injected 0:00 Loud A5 Tap!
    // =========================================================================
    {
        const std::string p1842 = model110_test::resolveFixturePath("video_1842_48k.f32");
        std::ifstream in(p1842, std::ios::binary | std::ios::ate);
        if (!p1842.empty() && in.good()) {
            const std::size_t nFloats = static_cast<std::size_t>(in.tellg()) / sizeof(float);
            in.seekg(0);
            std::vector<float> rawAudio(nFloats);
            in.read(reinterpret_cast<char*>(rawAudio.data()), static_cast<std::streamsize>(nFloats * sizeof(float)));

            struct PluckWin { double t0; double t1; double expectedTargetHz; };
            const PluckWin kPlucks[] = {
                { 2.4,  4.8,  82.4069}, // 0:03 E2 (missed in video!)
                { 9.5, 11.8,  82.4069}, // 0:10 E2 (missed in video!)
                {13.5, 16.0,  82.4069}, // 0:14 E2
                {18.3, 20.2,  82.4069}, // 0:18 E2 (missed in video!)
                {21.4, 23.5,  82.4069}, // 0:22 E2
                {26.0, 28.3,  82.4069}, // 0:26 E2
                {32.2, 34.8, 110.0000}, // 0:32 A2
                {36.8, 39.8, 146.8324}, // 0:37 D3 (missed in video!)
                {40.3, 44.0, 146.8324}, // 0:40 D3
                {44.2, 47.0, 195.9977}, // 0:44 G3
                {47.5, 49.1, 246.9417}, // 0:48 B3 (missed in video!)
                {49.3, 51.5, 246.9417}, // 0:49 B3
                {51.8, 54.3, 329.6276}, // 0:52 E4
                {54.4, 56.9,  82.4069}, // 0:55 E2 (missed in video!)
                {57.4, 59.8,  82.4069}, // 0:58 E2
                {60.7, 62.6,  82.4069}, // 1:01 E2
                {64.2, 66.5,  82.4069}, // 1:04 E2
            };

            bool allScalesOk = true;
            std::string summary;
            for (float scale : {0.011f, 0.035f}) {
                std::vector<float> buf = rawAudio;
                // Inject 0:00 loud A5 screen-tap right at t=0.05..0.30s before scaling/pre-gain
                for (std::size_t i = static_cast<std::size_t>(0.05 * kSr);
                     i < std::min(nFloats, static_cast<std::size_t>(0.30 * kSr)); ++i) {
                    const double t = static_cast<double>(i) / kSr;
                    buf[i] += static_cast<float>(0.25 * std::exp(-(t - 0.05) / 0.07) * std::sin(2.0 * kPi * 876.8 * t));
                }
                float g = 9.5f;
                int hold = 0;
                for (std::size_t pos = 0; pos < nFloats; pos += 256) {
                    const std::size_t chunk = std::min<std::size_t>(256, nFloats - pos);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < chunk; ++i) {
                        buf[pos + i] *= scale;
                        pk = std::max(pk, std::abs(buf[pos + i]));
                    }
                    g = applySmoothPreGainBlock(&buf[pos], chunk, g, 9.5f, pk, hold);
                }

                Config cfg;
                cfg.sampleRate = kSr;
                cfg.mode = Mode::mono;
                cfg.inputProfile = InputProfile::mic;
                cfg.gateDbfs = -66.0;
                const auto frames = runSignal(cfg, buf);

                int b1OrB0False = 0;
                int plucksHit = 0;
                double worstE2TailCents = 0.0;
                for (const auto& f : frames) {
                    const double t = static_cast<double>(f.inputSamples) / kSr;
                    if (t < 0.80 || f.mono.detection != Detection::tracked) continue;
                    if (f.mono.targetHz < 70.0) ++b1OrB0False;
                    if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                        worstE2TailCents = std::min(worstE2TailCents, f.mono.cents);
                    }
                }
                for (const auto& pw : kPlucks) {
                    int h = 0;
                    for (const auto& f : frames) {
                        const double t = static_cast<double>(f.inputSamples) / kSr;
                        if (t >= pw.t0 && t <= pw.t1 && f.mono.detection == Detection::tracked &&
                            std::abs(hzToCents(f.mono.targetHz, pw.expectedTargetHz)) < 25.0) {
                            ++h;
                        }
                    }
                    if (h >= 20) ++plucksHit;
                }
                char item[128];
                std::snprintf(item, sizeof(item), "scale=%.3f(plucks=%d/17,B1_B0=%d,minE2=%+.1fc) ",
                              scale, plucksHit, b1OrB0False, worstE2TailCents);
                summary += item;
                if (plucksHit < 17 || b1OrB0False != 0 || worstE2TailCents < -13.5) {
                    allScalesOk = false;
                }
            }
            check(allScalesOk,
                  "[FIELD] 3. Real 71.3s 1000031842.mp4 Ground-Truth Replay (17/17 plucks, 0 B1/B0, 0 243Hz drag)",
                  summary.c_str());
        } else {
            model110_test::missingFixture("3. video_1842_48k.f32", failures);
        }
    }

    std::printf("\nVideo 9 (1000031842.mp4) Stationary-Spur & Release-Guard Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
