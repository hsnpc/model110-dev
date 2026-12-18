#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>

#include "tuner.hpp"

using namespace model110;

namespace {
constexpr double kPi = 3.14159265358979323846;
constexpr int kSr = 48000;

double hzToCents(double hz, double ref) {
    return 1200.0 * std::log2(hz / ref);
}

// Exact v0.0.5 high-crest soft-knee pre-gain from android_jni_bridge.cpp
inline float applySmoothPreGainV005(float* monoBuf,
                                    std::size_t chunk,
                                    float currentGain,
                                    float targetGain,
                                    float blockPeak,
                                    int& holdSamples) noexcept {
    if (chunk == 0) return currentGain;
    double sqSum = 0.0;
    for (std::size_t i = 0; i < chunk; ++i) {
        const double v = static_cast<double>(monoBuf[i]);
        sqSum += v * v;
    }
    const float blockRms = static_cast<float>(std::sqrt(sqSum / static_cast<double>(chunk)));
    const bool impulsiveCrest = (blockPeak < 0.72f && blockRms > 1e-6f &&
                                 blockRms < 0.048f && blockPeak > blockRms * 4.5f);
    const float effBodyPeak = impulsiveCrest ? std::max(blockRms * 2.75f, blockPeak * 0.24f) : blockPeak;
    float nextGain = currentGain;
    if (blockPeak >= 0.985f) {
        nextGain = 1.0f;
        holdSamples = 10560;
    } else {
        const float maxSafe = (effBodyPeak > 1e-6f) ? (0.84f / effBodyPeak) : targetGain;
        if (currentGain > maxSafe) {
            nextGain = std::max(1.0f, maxSafe);
            holdSamples = impulsiveCrest ? 384 : 1280;
        } else if (holdSamples > 0) {
            holdSamples = std::max(0, holdSamples - static_cast<int>(chunk));
            nextGain = std::min(currentGain, maxSafe);
        } else {
            nextGain = std::min({targetGain, maxSafe, currentGain * 1.085f});
        }
    }
    const float invN = 1.0f / static_cast<float>(chunk);
    const float dG = (nextGain - currentGain) * invN;
    float g = currentGain;
    for (std::size_t i = 0; i < chunk; ++i) {
        g += dG;
        const float s = monoBuf[i];
        float y = s * g;
        const float ay = std::abs(y);
        if (impulsiveCrest && ay > 0.78f) {
            const float ex = ay - 0.78f;
            const float sat = 0.78f + (0.10f * ex) / (0.10f + ex);
            y = (y >= 0.0f) ? sat : -sat;
        } else if (blockPeak < 0.995f && ay > 0.88f && std::abs(s) > 1e-6f) {
            g = std::max(1.0f, 0.88f / std::abs(s));
            y = s * g;
        }
        monoBuf[i] = y;
    }
    return nextGain;
}

void runPreGainInPlace(std::vector<float>& pcm, float targetGain = 15.5f) {
    float g = targetGain;
    int hold = 0;
    for (std::size_t p = 0; p < pcm.size(); p += 256) {
        const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
        float pk = 0.0f;
        for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
        g = applySmoothPreGainV005(&pcm[p], ch, g, targetGain, pk, hold);
    }
}

std::vector<Frame> runTuner(NoiseSuppression ns, const std::vector<float>& pcm) {
    Config cfg{};
    cfg.sampleRate = kSr;
    cfg.mode = Mode::mono;
    cfg.inputProfile = InputProfile::mic;
    cfg.noiseSuppression = ns;
    cfg.responseMode = ResponseMode::standard;
    cfg.referenceHz = 440.0;
    cfg.gateDbfs = -66.0;
    Tuner tuner(cfg);
    std::vector<Frame> frames;
    frames.reserve(pcm.size() / 1024 + 8);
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
    // Test 1: Rapid & Gentle Same-Key High-Treble Piano Re-Strikes (C7, G7, B7, C8)
    //         Over Heavy <250 Hz Keybed Thud + Stray 1-Hop D7 Click Ripple
    // =========================================================================
    {
        struct RepeatGroup {
            double targetHz;
            double playHz;
            double baseAmp;
            double tauS;
        };
        const RepeatGroup kGroups[4] = {
            {2093.00, 2110.5, 0.0046, 0.135},  // C7 (+14.4c stretch)
            {3135.96, 3177.5, 0.0030, 0.088},  // G7 (+22.8c stretch)
            {3951.07, 4018.0, 0.0022, 0.066},  // B7 (+29.1c stretch)
            {4186.01, 4248.0, 0.0023, 0.062},  // C8 (+25.5c stretch)
        };
        // 6 strikes per key spaced by 0.44..0.58s, alternating loud and softer follow-ups!
        const double relOffsets[6] = {0.00, 0.56, 1.04, 1.48, 1.94, 2.42};
        const double velScale[6]   = {1.00, 0.62, 0.92, 0.58, 0.85, 0.60};

        const std::size_t N = static_cast<std::size_t>(14.6 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(700501);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        for (std::size_t i = 0; i < N; ++i) {
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            pcm[i] = static_cast<float>(lp * 0.00014 + w * 0.00004);
        }

        std::vector<std::pair<double, double>> expectedStrikes;
        for (int g = 0; g < 4; ++g) {
            const double gBaseT = 0.70 + g * 3.30;
            for (int r = 0; r < 6; ++r) {
                const double t0 = gBaseT + relOffsets[r];
                expectedStrikes.push_back({t0, kGroups[g].targetHz});
                const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
                double th1 = 0.0, th2 = 0.0;
                for (std::size_t m = 0; m < static_cast<std::size_t>(0.38 * kSr) && i0 + m < N; ++m) {
                    const double td = static_cast<double>(m) / kSr;
                    const double w = norm(rng);
                    th1 = 0.970 * th1 + 0.016 * w * std::exp(-td / 0.055);
                    th2 = 0.962 * th2 + 0.038 * th1;
                    // Realistic wooden keybed impact (<22ms damped 122 Hz thump + LP broadband thud + 22 Hz stand vibration)
                    const double stand = 0.012 * std::exp(-td / 0.24) *
                        (std::sin(2.0 * kPi * 22.0 * td) + 0.32 * std::sin(2.0 * kPi * 66.0 * td));
                    const double keybed =
                        (td < 0.022 ? 0.085 * std::exp(-td / 0.0065) * std::sin(2.0 * kPi * 122.0 * td) : 0.0) +
                        th2 + stand;
                    const double atk = 1.0 - std::exp(-td / 0.0012);
                    double tone = velScale[r] * kGroups[g].baseAmp * atk *
                                  std::exp(-td / kGroups[g].tauS) *
                                  std::sin(2.0 * kPi * kGroups[g].playHz * td + 0.3 * r);
                    if (kGroups[g].playHz * 2.0 < 4500.0) {
                        tone += 0.18 * velScale[r] * kGroups[g].baseAmp * atk *
                                std::exp(-td / (kGroups[g].tauS * 0.65)) *
                                std::sin(2.0 * kPi * (kGroups[g].playHz * 2.003) * td);
                    }
                    // Inject a brief 7ms 2375 Hz (D7) hammer-click spike on strike 4 of C7!
                    const double strayD7Click = (g == 0 && r == 3 && td < 0.007)
                        ? (0.0048 * std::exp(-td / 0.0022) * std::sin(2.0 * kPi * 2374.7 * td))
                        : 0.0;
                    pcm[i0 + m] += static_cast<float>(keybed + tone + strayD7Click);
                }
            }
        }

        runPreGainInPlace(pcm, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);

        int strikesLocked = 0;
        int falseD7Jumps = 0;
        int falseLowThuds = 0;
        for (std::size_t idx = 0; idx < expectedStrikes.size(); ++idx) {
            const double t0 = expectedStrikes[idx].first;
            const double tgt = expectedStrikes[idx].second;
            int hit = 0;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 0.38 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.targetHz, tgt)) < 35.0) ++hit;
                    else if (fr.mono.targetHz < 600.0) ++falseLowThuds;
                    else if (std::abs(hzToCents(tgt, 2093.0)) < 25.0 &&
                             std::abs(hzToCents(fr.mono.targetHz, 2349.32)) < 45.0) {
                        ++falseD7Jumps;
                    }
                }
            }
            if (hit >= 1) ++strikesLocked;
        }

        char buf[200];
        std::snprintf(buf, sizeof(buf),
                      "sameKeyRestrikes=%d/24 (C7/G7/B7/C8 x6), falseD7ClickJumps=%d, falseLowThuds=%d",
                      strikesLocked, falseD7Jumps, falseLowThuds);
        check(strikesLocked == 24 && falseD7Jumps == 0 && falseLowThuds == 0,
              "1. Same-Key High-Treble Re-Strikes (C7/G7/B7/C8 x6 Over Keybed Thud + D7 Click Guard)", buf);
    }

    // =========================================================================
    // Test 2: F7 & A7 Strikes Accompanied by ~993 Hz (B5) Mechanical Keybed Knock
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(10.2 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(700502);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t i = 0; i < N; ++i) pcm[i] = static_cast<float>(0.00008 * norm(rng));

        int totalStrikes = 0;
        std::vector<std::pair<double, double>> items;
        for (int k = 0; k < 12; ++k) {
            const double t0 = 0.70 + k * 0.74;
            const bool isA7 = (k >= 6);
            const double targetHz = isA7 ? 3520.00 : 2793.83;
            const double playHz   = isA7 ? 3585.00 : 2823.20;
            const double knockHz  = 991.5 + 0.6 * (k % 6);  // ~991.5..994.5 Hz (B5) chassis/keybed knock!
            items.push_back({t0, targetHz});
            ++totalStrikes;
            const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.40 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double lowThud = (td < 0.022)
                    ? (0.055 * std::exp(-td / 0.007) * std::sin(2.0 * kPi * 134.0 * td))
                    : 0.0;
                // Short 18ms single-partial ~993 Hz keybed impact knock (1.45x amplitude of F7/A7!)
                const double b5Knock = (td < 0.024)
                    ? (0.0044 * std::exp(-td / 0.0085) * std::sin(2.0 * kPi * knockHz * td))
                    : 0.0;
                const double atk = 1.0 - std::exp(-td / 0.0012);
                const double hiTone = (isA7 ? 0.0028 : 0.0032) * atk *
                                      std::exp(-td / (isA7 ? 0.075 : 0.092)) *
                                      std::sin(2.0 * kPi * playHz * td);
                pcm[i0 + m] += static_cast<float>(lowThud + b5Knock + hiTone);
            }
        }

        runPreGainInPlace(pcm, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);

        int f7a7Hits = 0;
        int b5KnockFlashes = 0;
        for (const auto& it : items) {
            int ok = 0;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= it.first && t < it.first + 0.42 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.targetHz, it.second)) < 35.0) ++ok;
                    else if (fr.mono.hz >= 860.0 && fr.mono.hz <= 1160.0) ++b5KnockFlashes;
                }
            }
            if (ok >= 1) ++f7a7Hits;
        }

        char buf[180];
        std::snprintf(buf, sizeof(buf), "F7_A7_locked=%d/%d, false_B5_993Hz_Hop1_flashes=%d",
                      f7a7Hits, totalStrikes, b5KnockFlashes);
        check(f7a7Hits == totalStrikes && b5KnockFlashes == 0,
              "2. F7 & A7 Strikes With ~993 Hz (B5) Keybed Impact Knock -> 0 B5 Hop-1 Flashes", buf);
    }

    // =========================================================================
    // Test 3: D7 & G7 1/2 Sub-Octave Hammer-Click Ripple Guard (0 D6/G6 Locks)
    //         + Genuine Off-Axis D6 & G6 Fundamental Preservation
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(11.8 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(700503);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t i = 0; i < N; ++i) pcm[i] = static_cast<float>(0.00007 * norm(rng));

        // Part A (0.6..8.2s): 5x D7 (2363.5 Hz) + 5x G7 (3177.5 Hz) with 22..27% incoherent f/2 hammer-click ripple
        for (int k = 0; k < 10; ++k) {
            const double t0 = 0.65 + k * 0.75;
            const bool isG7 = (k >= 5);
            const double f0 = isG7 ? 3177.50 : 2363.50;
            const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
            double clickPh = 0.0;
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.42 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0012);
                const double amp = isG7 ? 0.0034 : 0.0044;
                const double note = amp * atk * std::exp(-td / (isG7 ? 0.088 : 0.115)) *
                                    std::sin(2.0 * kPi * f0 * td);
                // Short phase-jittered f/2 hammer-felt ripple at 25% of f0 with zero 3*(f0/2)!
                clickPh += 2.0 * kPi * (0.5 * f0) / kSr + 0.09 * norm(rng);
                const double halfRipple = 0.25 * amp * std::exp(-td / 0.026) * std::sin(clickPh);
                const double thud = (td < 0.018) ? (0.045 * std::exp(-td / 0.007) * std::sin(2.0 * kPi * 122.0 * td)) : 0.0;
                pcm[i0 + m] += static_cast<float>(thud + note + halfRipple);
            }
        }
        // Part B (8.6..11.2s): Genuine off-axis D6 (1174.66 Hz) & G6 (1567.98 Hz) where coherent 2f = 1.75 * 1f
        const double realMidHiT[2]  = {8.65, 9.85};
        const double realMidHiHz[2] = {1174.66, 1567.98};
        for (int j = 0; j < 2; ++j) {
            const std::size_t i0 = static_cast<std::size_t>(realMidHiT[j] * kSr);
            const double f0 = realMidHiHz[j];
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.65 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0015);
                const double s = atk * 0.0038 * std::exp(-td / 0.22) * std::sin(2.0 * kPi * f0 * td) +
                                 atk * 0.0066 * std::exp(-td / 0.17) * std::sin(2.0 * kPi * (2.002 * f0) * td) +
                                 atk * 0.0014 * std::exp(-td / 0.14) * std::sin(2.0 * kPi * (3.005 * f0) * td);
                pcm[i0 + m] += static_cast<float>(s);
            }
        }

        runPreGainInPlace(pcm, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);

        int d7g7Locked = 0;
        int d6g6FalseSubOct = 0;
        for (int k = 0; k < 10; ++k) {
            const double t0 = 0.65 + k * 0.75;
            const double tgt = (k >= 5) ? 3135.96 : 2349.32;
            int ok = 0;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 0.45 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.targetHz, tgt)) < 35.0) ++ok;
                    else if (std::abs(hzToCents(fr.mono.targetHz, tgt * 0.5)) < 55.0) ++d6g6FalseSubOct;
                }
            }
            if (ok >= 1) ++d7g7Locked;
        }

        int realD6G6Locked = 0;
        for (int j = 0; j < 2; ++j) {
            int ok = 0;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= realMidHiT[j] && t < realMidHiT[j] + 0.65 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.targetHz, realMidHiHz[j])) < 35.0) ++ok;
                }
            }
            if (ok >= 5) ++realD6G6Locked;
        }

        char buf[200];
        std::snprintf(buf, sizeof(buf),
                      "D7_G7_locked=%d/10, false_D6_G6_subOctave=%d, genuine_offAxis_D6_G6=%d/2",
                      d7g7Locked, d6g6FalseSubOct, realD6G6Locked);
        check(d7g7Locked == 10 && d6g6FalseSubOct == 0 && realD6G6Locked == 2,
              "3. D7 & G7 1/2 Sub-Octave Click-Ripple Veto (0 D6/G6 Inversions + 2/2 Real D6/G6)", buf);
    }

    // =========================================================================
    // Test 4: Sustain-Pedaled Semitone Overlap B3 (246.94 Hz) -> C4 (261.63 Hz)
    //         6 Pairs (inc. Soft C4 Over Loud Pedaled B3): 0 F2 (C4/3), 0 +43c/-31c
    //         Midpoint Stalls, 0 Beat-Null Dropouts, Clean <=3.0c Settled Pitch
    // =========================================================================
    {
        const double fB3 = 246.94165;
        const double fC4 = 261.62557;
        const std::size_t N = static_cast<std::size_t>(14.2 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(700504);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t i = 0; i < N; ++i) pcm[i] = static_cast<float>(0.00006 * norm(rng));

        const double c4Vel[6] = {1.00, 0.92, 0.85, 1.05, 0.64, 0.88};  // Pair 5: soft 0.64x C4 over ringing B3!
        for (int p = 0; p < 6; ++p) {
            const double tB3 = 0.60 + p * 2.15;
            const double tC4 = tB3 + 0.72;
            const double tPedalOff = tB3 + 1.85;
            // Sustain-pedaled B3 rings all the way through C4 until tPedalOff (including 6f = 1481.65 Hz ~= 17*(C4/3)!)
            {
                const std::size_t i0 = static_cast<std::size_t>(tB3 * kSr);
                const std::size_t i1 = std::min(N, static_cast<std::size_t>(tPedalOff * kSr));
                const double wB[8] = {1.00, 0.68, 0.42, 0.28, 0.18, 0.22, 0.10, 0.07};
                for (std::size_t i = i0; i < i1; ++i) {
                    const double td = static_cast<double>(i - i0) / kSr;
                    const double atk = 1.0 - std::exp(-td / 0.0025);
                    double s = 0.0;
                    for (int h = 1; h <= 8; ++h) {
                        const double stiff = std::sqrt(1.0 + 0.00014 * (h * h - 1));
                        s += wB[h - 1] * std::exp(-td / (1.35 / (1.0 + 0.10 * (h - 1)))) *
                             std::sin(2.0 * kPi * (fB3 * h * stiff) * td + 0.25 * h * (p + 1));
                    }
                    pcm[i] += static_cast<float>(0.018 * atk * s);
                }
            }
            // C4 struck at tB3 + 0.72s while B3 is still loudly ringing on the damper pedal!
            {
                const std::size_t i0 = static_cast<std::size_t>(tC4 * kSr);
                const std::size_t i1 = std::min(N, static_cast<std::size_t>(tPedalOff * kSr));
                const double wC[8] = {1.00, 0.70, 0.44, 0.26, 0.17, 0.12, 0.08, 0.06};
                for (std::size_t i = i0; i < i1; ++i) {
                    const double td = static_cast<double>(i - i0) / kSr;
                    const double atk = 1.0 - std::exp(-td / 0.0022);
                    double s = 0.0;
                    for (int h = 1; h <= 8; ++h) {
                        const double stiff = std::sqrt(1.0 + 0.00014 * (h * h - 1));
                        s += wC[h - 1] * std::exp(-td / (1.30 / (1.0 + 0.10 * (h - 1)))) *
                             std::sin(2.0 * kPi * (fC4 * h * stiff) * td + 0.40 * h * (p + 1));
                    }
                    pcm[i] += static_cast<float>(0.018 * c4Vel[p] * atk * s);
                }
            }
        }

        runPreGainInPlace(pcm, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);

        int b3Ok = 0, c4Ok = 0;
        int f2SubThirdFrames = 0;
        int midpointChimeraFrames = 0;
        int pedalDropouts = 0;
        double maxSettledC4Err = 0.0;

        for (int p = 0; p < 6; ++p) {
            const double tB3 = 0.60 + p * 2.15;
            const double tC4 = tB3 + 0.72;
            int nB3 = 0, nC4 = 0, missDuringC4 = 0;
            double c4ErrSum = 0.0;
            int c4ErrCnt = 0;

            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t < tB3 || t > tB3 + 1.75) continue;
                if (fr.mono.detection == Detection::tracked) {
                    if (fr.mono.hz >= 78.0 && fr.mono.hz <= 96.0) ++f2SubThirdFrames;
                    // Midpoint fusion zone [251.5 .. 258.0 Hz] (B3 +32c .. C4 -24c)
                    if (t >= tC4 + 0.16 && fr.mono.hz >= 251.5 && fr.mono.hz <= 258.0) {
                        ++midpointChimeraFrames;
                    }
                    if (t >= tB3 + 0.15 && t < tC4 && std::abs(hzToCents(fr.mono.targetHz, fB3)) < 25.0) {
                        ++nB3;
                    }
                    if (t >= tC4 + 0.16 && t <= tB3 + 1.70 && std::abs(hzToCents(fr.mono.targetHz, fC4)) < 25.0) {
                        ++nC4;
                        if (t >= tC4 + 0.22) {
                            c4ErrSum += std::abs(fr.mono.cents);
                            ++c4ErrCnt;
                        }
                    }
                } else if (t >= tC4 + 0.18 && t <= tB3 + 1.55) {
                    ++missDuringC4;
                }
            }
            if (nB3 >= 10) ++b3Ok;
            if (nC4 >= 20) ++c4Ok;
            if (missDuringC4 > 0) pedalDropouts += missDuringC4;
            if (c4ErrCnt > 0) maxSettledC4Err = std::max(maxSettledC4Err, c4ErrSum / c4ErrCnt);
        }

        char buf[220];
        std::snprintf(buf, sizeof(buf),
                      "B3=%d/6, pedaled_C4=%d/6, F2_1over3=%d, midpointStalls=%d, dropouts=%d, maxMeanC4Err=%.2fc",
                      b3Ok, c4Ok, f2SubThirdFrames, midpointChimeraFrames, pedalDropouts, maxSettledC4Err);
        check(b3Ok == 6 && c4Ok == 6 && f2SubThirdFrames == 0 &&
              midpointChimeraFrames == 0 && pedalDropouts == 0 && maxSettledC4Err <= 3.0,
              "4. Sustain-Pedaled Semitone Pairs B3->C4 (6/6 Switches, 0 F2, 0 Midpoint Stalls, 0 Dropouts)", buf);
    }

    // =========================================================================
    // Test 5: Overlapping Descending Semitone C4 -> B3 (17f Even-Only 1/2 Sub-Octave Guard:
    //         8*C4 = 2093 Hz vs 17*(B3/2) = 2099 Hz -> 0 B2 123.5 Hz Flashes)
    // =========================================================================
    {
        const double fC4 = 261.62557;
        const double fB3 = 246.94165;
        const std::size_t N = static_cast<std::size_t>(10.5 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(700505);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t i = 0; i < N; ++i) pcm[i] = static_cast<float>(0.00006 * norm(rng));

        for (int p = 0; p < 5; ++p) {
            const double tC4 = 0.60 + p * 1.90;
            const double tB3 = tC4 + 0.65;
            const double tEnd = tC4 + 1.65;
            // C4 with strong 8f (2093 Hz) overlapping B3 (whose 1f=0.06 weak fundamental + strong 2f,4f,6f,8f
            // previously let B2=123.47 Hz pass via 17*123.47 ~= 2099 Hz!)
            {
                const std::size_t i0 = static_cast<std::size_t>(tC4 * kSr);
                const std::size_t i1 = std::min(N, static_cast<std::size_t>((tB3 + 0.45) * kSr));
                const double wC[8] = {0.90, 0.65, 0.40, 0.28, 0.18, 0.14, 0.10, 0.24};
                for (std::size_t i = i0; i < i1; ++i) {
                    const double td = static_cast<double>(i - i0) / kSr;
                    double s = 0.0;
                    for (int h = 1; h <= 8; ++h) {
                        s += wC[h - 1] * std::exp(-td / 0.85) * std::sin(2.0 * kPi * (fC4 * h) * td + 0.3 * h);
                    }
                    pcm[i] += static_cast<float>(0.016 * (1.0 - std::exp(-td / 0.002)) * s);
                }
            }
            {
                const std::size_t i0 = static_cast<std::size_t>(tB3 * kSr);
                const std::size_t i1 = std::min(N, static_cast<std::size_t>(tEnd * kSr));
                const double wB[6] = {0.85, 0.72, 0.45, 0.30, 0.18, 0.12};
                for (std::size_t i = i0; i < i1; ++i) {
                    const double td = static_cast<double>(i - i0) / kSr;
                    double s = 0.0;
                    for (int h = 1; h <= 6; ++h) {
                        s += wB[h - 1] * std::exp(-td / 0.95) * std::sin(2.0 * kPi * (fB3 * h) * td + 0.5 * h);
                    }
                    pcm[i] += static_cast<float>(0.017 * (1.0 - std::exp(-td / 0.002)) * s);
                }
            }
        }

        runPreGainInPlace(pcm, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);

        int c4Hits = 0, b3Hits = 0, b2FalseFlashes = 0;
        for (int p = 0; p < 5; ++p) {
            const double tC4 = 0.60 + p * 1.90;
            const double tB3 = tC4 + 0.65;
            int nC = 0, nB = 0;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t < tC4 || t > tC4 + 1.65 || fr.mono.detection != Detection::tracked) continue;
                if (fr.mono.hz >= 115.0 && fr.mono.hz <= 132.0) ++b2FalseFlashes;
                if (t < tB3 && std::abs(hzToCents(fr.mono.targetHz, fC4)) < 25.0) ++nC;
                if (t >= tB3 + 0.14 && std::abs(hzToCents(fr.mono.targetHz, fB3)) < 25.0) ++nB;
            }
            if (nC >= 8) ++c4Hits;
            if (nB >= 12) ++b3Hits;
        }

        char buf[180];
        std::snprintf(buf, sizeof(buf), "C4=%d/5, B3=%d/5, false_B2_123Hz_subOctave_flashes=%d",
                      c4Hits, b3Hits, b2FalseFlashes);
        check(c4Hits == 5 && b3Hits == 5 && b2FalseFlashes == 0,
              "5. Overlapping C4->B3 17f Even-Only 1/2 Sub-Octave Guard (0 B2 Flashes)", buf);
    }

    // =========================================================================
    // Test 6: Cold B2->C3 & Fast 0.32s Staccato B3->C4 Non-Pedaled Pairs
    //         (<280ms Cold Lock, 4/4 Short B3 Captured, First-Frame Error <=3.5c)
    // =========================================================================
    {
        const double fB2 = 123.47083;
        const double fC3 = 130.81278;
        const double fB3 = 246.94165;
        const double fC4 = 261.62557;
        const std::size_t N = static_cast<std::size_t>(8.2 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(700506);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t i = 0; i < N; ++i) pcm[i] = static_cast<float>(0.00005 * norm(rng));

        auto addStaccatoPiano = [&](double t0, double dur, double f0) {
            const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
            const std::size_t i1 = std::min(N, static_cast<std::size_t>((t0 + dur + 0.05) * kSr));
            const double w[6] = {1.00, 0.75, 0.50, 0.30, 0.18, 0.10};
            for (std::size_t i = i0; i < i1; ++i) {
                const double td = static_cast<double>(i - i0) / kSr;
                const double damper = (td <= dur) ? 1.0 : std::exp(-(td - dur) / 0.014);
                const double atk = 1.0 - std::exp(-td / 0.002);
                double s = 0.0;
                for (int h = 1; h <= 6; ++h) {
                    s += w[h - 1] * std::exp(-td / 0.85) * std::sin(2.0 * kPi * (f0 * h) * td + 0.2 * h);
                }
                pcm[i] += static_cast<float>(0.019 * atk * damper * s);
            }
        };

        // Cold B2 at 0.35s -> C3 at 1.05s
        addStaccatoPiano(0.35, 0.66, fB2);
        addStaccatoPiano(1.05, 0.66, fC3);
        // 4 rapid 0.32s staccato B3 -> C4 pairs!
        const double b3Starts[4] = {2.05, 3.45, 4.85, 6.25};
        for (int k = 0; k < 4; ++k) {
            addStaccatoPiano(b3Starts[k],        0.30, fB3);
            addStaccatoPiano(b3Starts[k] + 0.32, 0.55, fC4);
        }

        runPreGainInPlace(pcm, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);

        double coldB2LockDelayMs = 999.0;
        double firstC3AbsErr = 99.0;
        for (const auto& fr : frames) {
            const double t = static_cast<double>(fr.inputSamples) / kSr;
            if (fr.mono.detection != Detection::tracked) continue;
            if (t >= 0.35 && t < 1.05 && std::abs(hzToCents(fr.mono.targetHz, fB2)) < 25.0) {
                coldB2LockDelayMs = std::min(coldB2LockDelayMs, (t - 0.35) * 1000.0);
            }
            if (t >= 1.05 && t < 1.70 && std::abs(hzToCents(fr.mono.targetHz, fC3)) < 25.0 && firstC3AbsErr > 90.0) {
                firstC3AbsErr = std::abs(fr.mono.cents);
            }
        }

        int fastB3Captured = 0, fastC4Captured = 0;
        double worstFirstC4AbsErr = 0.0;
        for (int k = 0; k < 4; ++k) {
            const double tB = b3Starts[k];
            const double tC = tB + 0.32;
            int nB = 0, nC = 0;
            bool seenC4 = false;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (fr.mono.detection != Detection::tracked) continue;
                if (t >= tB && t < tC + 0.08 && std::abs(hzToCents(fr.mono.targetHz, fB3)) < 25.0) ++nB;
                if (t >= tC && t < tC + 0.55 && std::abs(hzToCents(fr.mono.targetHz, fC4)) < 25.0) {
                    ++nC;
                    if (!seenC4) {
                        seenC4 = true;
                        worstFirstC4AbsErr = std::max(worstFirstC4AbsErr, std::abs(fr.mono.cents));
                    }
                }
            }
            if (nB >= 3) ++fastB3Captured;
            if (nC >= 6) ++fastC4Captured;
        }

        char buf[220];
        std::snprintf(buf, sizeof(buf),
                      "coldB2Delay=%.0fms, firstC3Err=%.2fc, fast0.32s_B3=%d/4, C4=%d/4, worstFirstC4Err=%.2fc",
                      coldB2LockDelayMs, firstC3AbsErr, fastB3Captured, fastC4Captured, worstFirstC4AbsErr);
        check(coldB2LockDelayMs <= 280.0 && firstC3AbsErr <= 3.5 &&
              fastB3Captured == 4 && fastC4Captured == 4 && worstFirstC4AbsErr <= 3.5,
              "6. Cold B2->C3 & Fast 0.32s Staccato B3->C4 (4/4 B3 Captured, <=3.5c First-Frame Snap)", buf);
    }

    // =========================================================================
    // Test 7: Ducked Top-Octave C7..B7..C8 Over 918..988 Hz (Bb5/B5) Wooden Action
    //         Knock & 134 Hz Keybed Thud (96/96 Std & 96/96 Strong, 0 Bb5/B5 Ghosts)
    // =========================================================================
    {
        struct TopNoteSpec { const char* name; double f0; double tau; };
        const TopNoteSpec kTopNotes[] = {
            {"C7", 2093.00, 0.160}, {"E7", 2637.02, 0.130}, {"G7", 3135.96, 0.110},
            {"A7", 3520.00, 0.095}, {"B7", 3951.07, 0.085}, {"C8", 4186.01, 0.080},
        };
        int stdDetected = 0, strDetected = 0;
        int stdKnockGhosts = 0, strKnockGhosts = 0;
        int otherFalse = 0;
        for (auto ns : {NoiseSuppression::standard, NoiseSuppression::strong}) {
            for (const auto& tn : kTopNotes) {
                for (double knockHz : {918.0, 932.33, 952.0, 987.77}) {
                    for (double noteAmp : {0.0018, 0.0011, 0.00070, 0.00048}) {
                        std::vector<float> pcm(static_cast<std::size_t>(1.30 * kSr), 0.0f);
                        std::uint32_t lcg = 0x9E3779B9u;
                        double lp = 0.0;
                        for (std::size_t i = 0; i < pcm.size(); ++i) {
                            lcg = lcg * 1664525u + 1013904223u;
                            const double wn = (static_cast<double>(lcg >> 8) / 8388608.0) - 1.0;
                            lp = 0.992 * lp + 0.008 * wn;
                            pcm[i] = static_cast<float>(0.00012 * lp + 0.00004 * wn);
                        }
                        const std::size_t i0 = static_cast<std::size_t>(0.50 * kSr);
                        for (std::size_t i = i0; i < pcm.size(); ++i) {
                            const double dt = static_cast<double>(i - i0) / kSr;
                            const double atk = std::min(1.0, dt / 0.0020);
                            const double beat = 0.68 + 0.32 * std::cos(2.0 * kPi * 4.5 * dt);
                            const double sNote = noteAmp * beat * std::exp(-dt / tn.tau) * std::sin(2.0 * kPi * tn.f0 * dt);
                            const double sKnock = 0.024 * std::exp(-dt / 0.045) * std::sin(2.0 * kPi * knockHz * dt + 0.3)
                                                + 0.180 * std::exp(-dt / 0.018) * std::sin(2.0 * kPi * 134.0 * dt);
                            pcm[i] += static_cast<float>(atk * (sNote + sKnock));
                        }
                        runPreGainInPlace(pcm, 15.5f);
                        const auto frames = runTuner(ns, pcm);
                        int hiHits = 0, knockHits = 0;
                        for (const auto& fr : frames) {
                            if (fr.mono.detection != Detection::tracked) continue;
                            if (std::abs(hzToCents(fr.mono.hz, tn.f0)) <= 48.0) ++hiHits;
                            else if (fr.mono.hz >= 850.0 && fr.mono.hz <= 1140.0) ++knockHits;
                            else ++otherFalse;
                        }
                        if (ns == NoiseSuppression::standard) {
                            if (hiHits >= 2) ++stdDetected;
                            if (knockHits > 0) ++stdKnockGhosts;
                        } else {
                            if (hiHits >= 2) ++strDetected;
                            if (knockHits > 0) ++strKnockGhosts;
                        }
                    }
                }
            }
        }
        char buf[220];
        std::snprintf(buf, sizeof(buf),
                      "Std=%d/96(Bb5_B5_ghosts=%d), Strong=%d/96(Bb5_B5_ghosts=%d), otherFalse=%d",
                      stdDetected, stdKnockGhosts, strDetected, strKnockGhosts, otherFalse);
        check(stdDetected == 96 && strDetected == 96 && stdKnockGhosts == 0 && strKnockGhosts == 0 && otherFalse == 0,
              "7. Ducked Top-Octave C7..B7..C8 Over 918..988 Hz Bb5/B5 Wooden Action Knock (192/192 Detected, 0 Bb5 Ghosts)", buf);
    }

    std::printf("\nv0.0.5 Piano Repeat, Impact-Knock & Semitone-Overlap Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
