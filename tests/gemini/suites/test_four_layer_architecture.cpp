#include <algorithm>
#include <cmath>
#include <cstdio>
#include <random>
#include <string>
#include <vector>

#include "tuner.hpp"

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
        std::printf("[%s] %s — %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Video 4 (1000031837.mp4) Midnight Soft Pluck on Stiff Wound 6E2 (Chromatic + Strong NS)
    // - Untouched peg (0.0c true fundamental 82.4069 Hz)
    // - Weak 1f (phone mic <100 Hz roll-off), strong stiff 2f/3f/4f (4f is +18c sharp!)
    // - Weinreich dual-polarization asymmetric decay (vertical 0.0c fast decay -> horizontal -6.5c slow decay)
    // - Must NEVER drop to C1 33.22 Hz (2/5 subharmonic), NEVER re-seed mid-note, and NEVER drift +-10c!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.noiseSuppression = NoiseSuppression::strong;
        cfg.gateDbfs = -66.0;

        const std::size_t N = kSr * 5;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(20261210);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        const double f0 = 82.4069;
        const double wH[6] = {0.22, 1.00, 0.72, 1.05, 0.42, 0.20};
        double phA[6] = {}, phB[6] = {0.5, 1.3, 2.2, 0.4, 1.8, 2.7};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double s = lp * 0.00055 + w * 0.00018;
            if (t >= 0.30) {
                const double td = t - 0.30;
                for (int h = 0; h < 6; ++h) {
                    const double k = h + 1.0;
                    const double stiff = std::exp2((1.20 * (k * k - 1.0)) / 1200.0);
                    const double fA = f0 * k * stiff;
                    const double fB = fA * std::exp2(-6.5 / 1200.0);
                    const double r = fA / 110.0;
                    const double mic = (r * r) / (1.0 + r * r);
                    const double envA = std::exp(-td / (0.80 / (1.0 + 0.22 * h)));
                    const double envB = std::exp(-td / (1.85 / (1.0 + 0.28 * h)));
                    phA[h] += 2.0 * kPi * fA / kSr;
                    phB[h] += 2.0 * kPi * fB / kSr;
                    s += 0.0075 * wH[h] * mic * (0.62 * envA * std::sin(phA[h]) + 0.38 * envB * std::sin(phB[h]));
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int e2Frames = 0, c1SubharmFrames = 0, otherWrongFrames = 0;
        int noteSegments = 0;
        bool wasTracked = false;
        double minC = 1e9, maxC = -1e9;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            const bool tr = (f.mono.detection == Detection::tracked);
            if (tr && !wasTracked) ++noteSegments;
            wasTracked = tr;
            if (!tr) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                ++e2Frames;
                if (t >= 0.65) {
                    minC = std::min(minC, f.mono.cents);
                    maxC = std::max(maxC, f.mono.cents);
                }
            } else if (f.mono.targetHz < 45.0) {
                ++c1SubharmFrames;
            } else {
                ++otherWrongFrames;
            }
        }
        const double spanC = (e2Frames > 0 && maxC >= minC) ? (maxC - minC) : 99.0;
        char buf[220];
        std::snprintf(buf, sizeof(buf), "E2=%d, segments=%d (no mid-reset/reseed!), C1_2of5=%d, wrong=%d, cents=[%.2f..%.2f] span=%.2fc",
                      e2Frames, noteSegments, c1SubharmFrames, otherWrongFrames, minC, maxC, spanC);
        check(e2Frames >= 35 && noteSegments == 1 && c1SubharmFrames == 0 && otherWrongFrames == 0 &&
              std::abs(maxC) <= 3.5 && std::abs(minC) <= 4.5 && spanC <= 3.0,
              "[SYNTH] 1. Video 4 Midnight Soft Stiff-6E2 (1 single HMM segment, 0 C1 2/5 drops, Fletcher de-stretched)", buf);
    }

    // =========================================================================
    // Test 2: Video 4 (0:47) Plucking 1E4 (329.63 Hz) while Open 6E2 (82.41 Hz) Sympathetically Resonates
    // Must lock immediately onto 1E4 (329.63 Hz) on frame 1 with ZERO initial 6E2 (1/4) flash!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -66.0;
        cfg.stringCount = 6;
        cfg.targetsHz = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};
        cfg.monoSnapRangeCents = 120.0;

        const std::size_t N = kSr * 3;
        std::vector<float> pcm(N, 0.0f);
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0;
            if (t >= 0.25) {
                const double td = t - 0.25;
                const double atk = 1.0 - std::exp(-td / 0.002);
                s += 0.045 * atk * std::exp(-td / 1.8) * std::sin(2.0 * kPi * 329.63 * t);
                s += 0.028 * atk * std::exp(-td / 1.4) * std::sin(2.0 * kPi * 659.26 * t);
                s += 0.015 * atk * std::exp(-td / 1.1) * std::sin(2.0 * kPi * 988.88 * t);
                // Sympathetic open 6E2 vibration (-28 dB below 1E4!)
                s += 0.0020 * atk * std::exp(-td / 2.8) * std::sin(2.0 * kPi * 82.80 * t);
                s += 0.0028 * atk * std::exp(-td / 2.6) * std::sin(2.0 * kPi * 165.60 * t);
                s += 0.0022 * atk * std::exp(-td / 2.4) * std::sin(2.0 * kPi * 248.40 * t);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int e4Frames = 0, false6E2Frames = 0;
        for (const auto& f : frames) {
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 329.6276)) < 20.0) ++e4Frames;
            if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 20.0) ++false6E2Frames;
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "1E4_frames=%d, false_6E2_flash_frames=%d", e4Frames, false6E2Frames);
        check(e4Frames >= 55 && false6E2Frames == 0,
              "[SYNTH] 2. Video 4 (0:47) 1E4 pluck over sympathetic 6E2 (Zero 6E2 1/4 flash)", buf);
    }

    // =========================================================================
    // Test 3: Chromatic Continuous Peg Bend Across Semitone Boundary (G#2 -> A2: -75c -> 0c)
    // Verifies CausalPitchHmm smoothly glides across adjacent chromatic semitones without dropout!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const std::size_t N = static_cast<std::size_t>(3.5 * kSr);
        std::vector<float> pcm(N, 0.0f);
        double ph1 = 0.0, ph2 = 0.0, ph3 = 0.0;
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double offsetFromA2 = -75.0;
            if (t >= 0.80) {
                const double u = std::clamp((t - 0.80) / 1.00, 0.0, 1.0);
                offsetFromA2 = -75.0 + 75.0 * (u * u * (3.0 - 2.0 * u));
            }
            const double f = 110.0000 * std::exp2(offsetFromA2 / 1200.0);
            const double env = std::exp(-t / 4.5);
            ph1 += 2.0 * kPi * f / kSr;
            ph2 += 2.0 * kPi * (2.0 * f) / kSr;
            ph3 += 2.0 * kPi * (3.0 * f) / kSr;
            pcm[n] = static_cast<float>(0.05 * env * (0.7 * std::sin(ph1) + 0.9 * std::sin(ph2) + 0.5 * std::sin(ph3)));
        }

        const auto frames = runSignal(cfg, pcm);
        int ab2Frames = 0, a2Frames = 0, dropoutsMidBend = 0;
        bool started = false;
        double finalErr = 99.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t < 0.45 || t > 3.20) continue;
            if (f.mono.detection == Detection::tracked) {
                started = true;
                if (std::abs(hzToCents(f.mono.targetHz, 103.8262)) < 20.0) ++ab2Frames;
                if (std::abs(hzToCents(f.mono.targetHz, 110.0000)) < 20.0) {
                    ++a2Frames;
                    if (t >= 2.40) finalErr = f.mono.cents;
                }
            } else if (started) {
                ++dropoutsMidBend;
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "Ab2=%d -> A2=%d, midBendDropouts=%d, finalA2Cents=%+.2fc",
                      ab2Frames, a2Frames, dropoutsMidBend, finalErr);
        check(ab2Frames >= 10 && a2Frames >= 40 && dropoutsMidBend == 0 && std::abs(finalErr) <= 0.60,
              "3. Chromatic cross-semitone peg bend (Ab2 -> A2 seamless Viterbi handoff)", buf);
    }

    // =========================================================================
    // Test 4: Video 4 (0:05-0:46) Midnight Soft Untouched Plucks Across All 6 Guitar Strings
    //         (6E2, 5A2, 4D3, 3G3, 2B3, 1E4 in 6-String Preset Mode, Standard NS)
    // Verifies zero mid-decay zombie re-seeds (+50c 5A2, -10.9c 4D3, -9.3c 3G3, 2B3->4D3 +35.6c)!
    // =========================================================================
    {
        const double gtr[6] = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};
        const double alphas[6] = {1.15, 0.85, 0.55, 0.35, 0.42, 0.55};
        bool allOk = true;
        std::string summary;

        for (int sIdx = 0; sIdx < 6; ++sIdx) {
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.noiseSuppression = NoiseSuppression::standard;
            cfg.gateDbfs = -66.0;
            cfg.stringCount = 6;
            cfg.targetsHz = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};
            cfg.monoSnapRangeCents = 120.0;

            const std::size_t N = kSr * 4;
            std::vector<float> pcm(N, 0.0f);
            std::mt19937 rng(7000 + sIdx);
            std::normal_distribution<double> norm(0.0, 1.0);
            double lp = 0.0;
            const double f0 = gtr[sIdx];
            const double wH[6] = {0.35 + 0.11 * sIdx, 1.00, 0.72, 0.55, 0.30, 0.16};
            double phA[6] = {}, phB[6] = {0.4, 1.5, 2.3, 0.7, 1.9, 2.8};

            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                const double w = norm(rng);
                lp = 0.992 * lp + 0.008 * w;
                double s = lp * 0.00045 + w * 0.00016;
                if (t >= 0.25) {
                    const double td = t - 0.25;
                    for (int h = 0; h < 6; ++h) {
                        const double k = h + 1.0;
                        if (f0 * k > 5000.0) break;
                        const double stiff = std::exp2((alphas[sIdx] * (k * k - 1.0)) / 1200.0);
                        const double fA = f0 * k * stiff;
                        const double fB = fA * std::exp2(-4.2 / 1200.0);
                        const double r = fA / 105.0;
                        const double mic = (r * r) / (1.0 + r * r);
                        const double envA = std::exp(-td / (0.85 / (1.0 + 0.24 * h)));
                        const double envB = std::exp(-td / (1.75 / (1.0 + 0.26 * h)));
                        phA[h] += 2.0 * kPi * fA / kSr;
                        phB[h] += 2.0 * kPi * fB / kSr;
                        s += 0.0070 * wH[h] * mic * (0.65 * envA * std::sin(phA[h]) + 0.35 * envB * std::sin(phB[h]));
                    }
                }
                pcm[n] = static_cast<float>(s);
            }

            const auto frames = runSignal(cfg, pcm);
            int goodFrames = 0, wrongStrFrames = 0, segs = 0;
            bool wasTr = false;
            double minC = 1e9, maxC = -1e9;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                const bool tr = (f.mono.detection == Detection::tracked);
                if (tr && !wasTr) ++segs;
                wasTr = tr;
                if (!tr) continue;
                if (f.matchedString == sIdx) {
                    ++goodFrames;
                    if (t >= 0.50) {
                        minC = std::min(minC, f.mono.cents);
                        maxC = std::max(maxC, f.mono.cents);
                    }
                } else {
                    ++wrongStrFrames;
                }
            }
            const double span = (goodFrames > 0 && maxC >= minC) ? (maxC - minC) : 99.0;
            char item[64];
            std::snprintf(item, sizeof(item), "S%d(%d,seg=%d,w=%d,%.2fc) ", 6 - sIdx, goodFrames, segs, wrongStrFrames, span);
            summary += item;
            if (goodFrames < 40 || segs != 1 || wrongStrFrames != 0 || span > 2.2) {
                allOk = false;
            }
        }
        check(allOk, "[SYNTH] 4. Video 4 All-6-String Midnight Soft Untouched Plucks (1 segment each, 0 wrong strings, <2.2c span)",
              summary.c_str());
    }

    std::printf("\nFour-Layer Architecture failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
