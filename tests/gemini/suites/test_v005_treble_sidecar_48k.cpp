#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <random>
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

bool loadRawF32(const char* baseName, std::vector<float>& out) {
    return model110_test::loadFixtureF32(baseName, out, 4096);
}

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

void runPreGainInPlace(std::vector<float>& pcm, float scale = 1.0f, float targetGain = 15.5f) {
    if (scale != 1.0f) {
        for (float& s : pcm) s *= scale;
    }
    float g = targetGain;
    int hold = 0;
    for (std::size_t p = 0; p < pcm.size(); p += 256) {
        const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
        float pk = 0.0f;
        for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
        g = applySmoothPreGainV005(&pcm[p], ch, g, targetGain, pk, hold);
    }
}

std::vector<Frame> runTuner(NoiseSuppression ns, const std::vector<float>& pcm, int sr = kSr) {
    Config cfg{};
    cfg.sampleRate = sr;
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

double benchCpuPercent(const std::vector<float>& pcm) {
    Config cfg{};
    cfg.sampleRate = kSr;
    cfg.mode = Mode::mono;
    cfg.inputProfile = InputProfile::mic;
    cfg.noiseSuppression = NoiseSuppression::standard;
    cfg.gateDbfs = -66.0;
    const double audioSec = static_cast<double>(pcm.size()) / static_cast<double>(kSr);
    std::array<double, 3> runs{};
    volatile double sink = 0.0;
    for (std::size_t r = 0; r < runs.size(); ++r) {
        Tuner tuner(cfg);
        const auto t0 = std::chrono::steady_clock::now();
        for (std::size_t p = 0; p < pcm.size(); p += 512) {
            tuner.push(&pcm[p], std::min<std::size_t>(512, pcm.size() - p),
                       [](const Frame& f, void* ud) {
                           *static_cast<volatile double*>(ud) += f.mono.hz;
                       },
                       const_cast<double*>(&sink));
        }
        const auto t1 = std::chrono::steady_clock::now();
        runs[r] = 100.0 * std::chrono::duration<double>(t1 - t0).count() / audioSec;
    }
    std::sort(runs.begin(), runs.end());
    return runs[1];
}

}  // namespace

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: 4.8..18.5 kHz Stiff-String 2f..4f Sidecar Verification, Fast Lock
    //         & Live >4.8 kHz Harmonic Strobe Rings (D7, F7, A7, C8, Std & Strong)
    // =========================================================================
    {
        struct StiffTrebleKey {
            double targetHz;
            double playHz;
            double B;
            double tauS;
        };
        const StiffTrebleKey kKeys[4] = {
            {2349.32, 2373.5, 0.0055, 0.115},  // D7: 2f~4.81k, 3f~7.29k, 4f~9.89k
            {2793.83, 2826.0, 0.0072, 0.095},  // F7: 2f~5.73k, 3f~8.72k, 4f~11.91k
            {3520.00, 3574.0, 0.0095, 0.078},  // A7: 2f~7.28k, 3f~11.16k, 4f~15.32k
            {4186.01, 4246.0, 0.0115, 0.068},  // C8: 2f~8.68k, 3f~13.37k, 4f~18.42k
        };

        const std::size_t N = static_cast<std::size_t>(7.4 * kSr);
        std::vector<float> basePcm(N, 0.0f);
        std::mt19937 rng(4800181);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t i = 0; i < N; ++i) basePcm[i] = static_cast<float>(0.00008 * norm(rng));

        std::vector<std::pair<double, double>> strikes;
        for (int rep = 0; rep < 2; ++rep) {
            for (int k = 0; k < 4; ++k) {
                const double t0 = 0.55 + (rep * 4 + k) * 0.80;
                strikes.push_back({t0, kKeys[k].targetHz});
                const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
                for (std::size_t m = 0; m < static_cast<std::size_t>(0.42 * kSr) && i0 + m < N; ++m) {
                    const double td = static_cast<double>(m) / kSr;
                    // Wooden keybed impact (<20 ms 128 Hz thud)
                    const double thud = (td < 0.020)
                        ? (0.052 * std::exp(-td / 0.0065) * std::sin(2.0 * kPi * 128.0 * td))
                        : 0.0;
                    const double atk = 1.0 - std::exp(-td / 0.0011);
                    const double f1 = kKeys[k].playHz;
                    const double B = kKeys[k].B;
                    double tone = 0.0038 * atk * std::exp(-td / kKeys[k].tauS) * std::sin(2.0 * kPi * f1 * td);
                    for (int h = 2; h <= 4; ++h) {
                        const double fh = f1 * static_cast<double>(h) *
                                          std::sqrt(1.0 + B * static_cast<double>(h * h - 1));
                        if (fh >= 18800.0) break;
                        const double relA = (h == 2) ? 0.24 : ((h == 3) ? 0.12 : 0.07);
                        tone += (0.0038 * relA) * atk * std::exp(-td / (kKeys[k].tauS * 0.68)) *
                                std::sin(2.0 * kPi * fh * td + 0.4 * h);
                    }
                    basePcm[i0 + m] += static_cast<float>(thud + tone);
                }
            }
        }

        std::vector<float> pcm = basePcm;
        runPreGainInPlace(pcm, 1.0f, 15.5f);

        int stdLocked = 0, strLocked = 0, falseLow = 0;
        int hiRings2f = 0, hiRings3f = 0, hiRings4f = 0;
        int positiveStretchRings = 0;
        double maxStdLockDelayMs = 0.0;

        for (auto ns : {NoiseSuppression::standard, NoiseSuppression::strong}) {
            const auto frames = runTuner(ns, pcm);
            for (const auto& st : strikes) {
                bool hit = false;
                for (const auto& fr : frames) {
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (t < st.first || t >= st.first + 0.45 || fr.mono.detection != Detection::tracked) continue;
                    if (fr.mono.targetHz < 500.0) ++falseLow;
                    if (std::abs(hzToCents(fr.mono.targetHz, st.second)) < 35.0) {
                        if (!hit && ns == NoiseSuppression::standard) {
                            maxStdLockDelayMs = std::max(maxStdLockDelayMs, (t - st.first) * 1000.0);
                        }
                        hit = true;
                        if (ns == NoiseSuppression::standard) {
                            if (fr.harmonics[1].detection == Detection::tracked && fr.harmonics[1].targetHz > 4600.0) {
                                ++hiRings2f;
                                if (fr.harmonics[1].cents > fr.mono.cents + 6.0) ++positiveStretchRings;
                            }
                            if (fr.harmonics[2].detection == Detection::tracked && fr.harmonics[2].targetHz > 6800.0) {
                                ++hiRings3f;
                                if (fr.harmonics[2].cents > fr.mono.cents + 12.0) ++positiveStretchRings;
                            }
                            if (fr.harmonics[3].detection == Detection::tracked && fr.harmonics[3].targetHz > 9000.0) {
                                ++hiRings4f;
                            }
                        }
                    }
                }
                if (hit) {
                    if (ns == NoiseSuppression::strong) ++strLocked;
                    else ++stdLocked;
                }
            }
        }

        char buf[240];
        std::snprintf(buf, sizeof(buf),
                      "std=%d/8(maxDelay=%.1fms), strong=%d/8, falseLow=%d, rings>4.8k(2f=%d,3f=%d,4f=%d,stiffStretch=%d)",
                      stdLocked, maxStdLockDelayMs, strLocked, falseLow,
                      hiRings2f, hiRings3f, hiRings4f, positiveStretchRings);
        check(stdLocked == 8 && strLocked == 8 && falseLow == 0 && maxStdLockDelayMs <= 78.0 &&
              hiRings2f >= 8 && hiRings3f >= 6 && hiRings4f >= 4 && positiveStretchRings >= 10,
              "1. 4.8..18.5 kHz Stiff-String 2f..4f Sidecar Lock & Live Strobe Rings (D7..C8 Std & Strong)", buf);
    }

    // =========================================================================
    // Test 2: 1/2 Sub-Octave Hammer-Click Veto via >4.8 kHz Sidecar Overtones
    //         While Preserving Genuine Off-Axis F6/A6 Notes With >4.8 kHz 3f/4f
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(8.4 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(4800182);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t i = 0; i < N; ++i) pcm[i] = static_cast<float>(0.00007 * norm(rng));

        // 6 strikes of D7 (2374 Hz), F7 (2825 Hz), A7 (3570 Hz) with 18 ms f_hi/2 click ripple (35% of 1f)
        const double hiTargets[3] = {2349.32, 2793.83, 3520.00};
        const double hiPlays[3]   = {2374.00, 2825.00, 3570.00};
        for (int i = 0; i < 6; ++i) {
            const int k = i % 3;
            const double t0 = 0.50 + i * 0.78;
            const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
            const double fHi = hiPlays[k];
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.36 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0011);
                // Short damped f_hi / 2 click ripple lacking 3*(f_hi/2)
                const double halfClick = (td < 0.022)
                    ? (0.00135 * std::exp(-td / 0.0070) * std::sin(2.0 * kPi * (0.5 * fHi) * td + 0.5 * norm(rng)))
                    : 0.0;
                const double tone = 0.0038 * atk * std::exp(-td / 0.092) * std::sin(2.0 * kPi * fHi * td)
                                  + 0.00095 * atk * std::exp(-td / 0.065) * std::sin(2.0 * kPi * (2.012 * fHi) * td)
                                  + 0.00045 * atk * std::exp(-td / 0.052) * std::sin(2.0 * kPi * (3.028 * fHi) * td);
                pcm[i0 + m] += static_cast<float>(halfClick + tone);
            }
        }

        // 4 genuine F6 (1396.9 Hz -> 4f=5640 Hz) and A6 (1760.0 Hz -> 3f=5330 Hz, 4f=7145 Hz) strikes
        // with off-axis mic (2f = 1.95x of 1f!)
        const double midTargets[2] = {1396.91, 1760.00};
        const double midPlays[2]   = {1404.00, 1770.00};
        for (int j = 0; j < 4; ++j) {
            const int k = j % 2;
            const double t0 = 5.30 + j * 0.72;
            const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
            const double fLo = midPlays[k];
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.44 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0014);
                const double tone = 0.0028 * atk * std::exp(-td / 0.16) * std::sin(2.0 * kPi * fLo * td)
                                  + 0.0054 * atk * std::exp(-td / 0.14) * std::sin(2.0 * kPi * (2.004 * fLo) * td)
                                  + 0.0014 * atk * std::exp(-td / 0.11) * std::sin(2.0 * kPi * (3.010 * fLo) * td)
                                  + 0.0008 * atk * std::exp(-td / 0.09) * std::sin(2.0 * kPi * (4.018 * fLo) * td);
                pcm[i0 + m] += static_cast<float>(tone);
            }
        }

        runPreGainInPlace(pcm, 1.0f, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);

        int hiLocked = 0, falseSubOct = 0, midLocked = 0, falseUpOct = 0, midSidecarRings = 0;
        for (int i = 0; i < 6; ++i) {
            const double t0 = 0.50 + i * 0.78;
            const double tgt = hiTargets[i % 3];
            bool ok = false;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 0.50 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.targetHz, tgt)) < 35.0) ok = true;
                    else if (std::abs(hzToCents(fr.mono.targetHz, tgt * 0.5)) < 45.0) ++falseSubOct;
                }
            }
            if (ok) ++hiLocked;
        }
        for (int j = 0; j < 4; ++j) {
            const double t0 = 5.30 + j * 0.72;
            const double tgt = midTargets[j % 2];
            bool ok = false;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 0.55 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.targetHz, tgt)) < 35.0) {
                        ok = true;
                        for (std::size_t hk = 2; hk < harmonicCount; ++hk) {
                            if (fr.harmonics[hk].detection == Detection::tracked && fr.harmonics[hk].targetHz > 4800.0) {
                                ++midSidecarRings;
                            }
                        }
                    } else if (std::abs(hzToCents(fr.mono.targetHz, tgt * 2.0)) < 45.0) {
                        ++falseUpOct;
                    }
                }
            }
            if (ok) ++midLocked;
        }

        char buf[220];
        std::snprintf(buf, sizeof(buf),
                      "D7_F7_A7=%d/6(falseSubOct=%d), genuine_F6_A6=%d/4(falseUpOct=%d, rings>4.8k=%d)",
                      hiLocked, falseSubOct, midLocked, falseUpOct, midSidecarRings);
        check(hiLocked == 6 && falseSubOct == 0 && midLocked == 4 && falseUpOct == 0 && midSidecarRings >= 4,
              "2. Sidecar 1/2 Sub-Octave Click Veto & Genuine Off-Axis F6/A6 Protection", buf);
    }

    // =========================================================================
    // Test 3: Real Smartphone High-Piano Field Audio (v32047 32..97.4s & fp30x 65..105s)
    //         Across Both Standard & Strong Modes + Live >4.8 kHz Strobe Ring Tracking
    // =========================================================================
    {
        std::vector<float> raw47, rawFp;
        const bool ok47 = loadRawF32("v32047_48k.f32", raw47);
        const bool okFp = loadRawF32("fp30x_48k.f32", rawFp);

        int v47StdTr = 0, v47StrTr = 0, v47StdHiRings = 0, v47StrHiRings = 0, v47StrKeys = 0, v47Sub55 = 0;
        int fpStdTr = 0, fpStrTr = 0, fpHiRings = 0;

        if (ok47) {
            const std::size_t i0 = std::min(raw47.size(), static_cast<std::size_t>(32.0 * kSr));
            std::vector<float> seg(raw47.begin() + static_cast<std::ptrdiff_t>(i0), raw47.end());
            runPreGainInPlace(seg, 1.0f, 15.5f);
            const double kOct78[8] = {2093.00, 2349.32, 2637.02, 2793.83, 3135.96, 3520.00, 3951.07, 4186.01};
            int strKeyCnt[8] = {0};

            for (auto ns : {NoiseSuppression::standard, NoiseSuppression::strong}) {
                const auto frames = runTuner(ns, seg);
                for (const auto& f : frames) {
                    if (f.mono.detection != Detection::tracked) continue;
                    if (f.mono.targetHz < 55.0) ++v47Sub55;
                    if (f.mono.targetHz > 1150.0) {
                        if (ns == NoiseSuppression::strong) ++v47StrTr;
                        else ++v47StdTr;
                    }
                    if (ns == NoiseSuppression::strong) {
                        for (int ki = 0; ki < 8; ++ki) {
                            if (std::abs(hzToCents(f.mono.targetHz, kOct78[ki])) < 25.0) ++strKeyCnt[ki];
                        }
                    }
                    for (std::size_t hk = 1; hk < harmonicCount; ++hk) {
                        if (f.harmonics[hk].detection == Detection::tracked && f.harmonics[hk].targetHz > 4800.0) {
                            if (ns == NoiseSuppression::strong) ++v47StrHiRings;
                            else ++v47StdHiRings;
                        }
                    }
                }
            }
            for (int ki = 0; ki < 8; ++ki) {
                if (strKeyCnt[ki] >= 25) ++v47StrKeys;
            }
            char buf[200];
            std::snprintf(buf, sizeof(buf), "std=%d,strong=%d,keys=%d/8,rings>4.8k=%d/%d,sub55=%d",
                          v47StdTr, v47StrTr, v47StrKeys, v47StdHiRings, v47StrHiRings, v47Sub55);
            check(v47StdTr >= 1080 && v47StrTr >= 1115 && v47StrKeys == 8 &&
                  v47StdHiRings >= 180 && v47StrHiRings >= 180 && v47Sub55 == 0,
                  "[FIELD] 3a. v32047_48k.f32 piano and strobe rings", buf);
        } else {
            model110_test::missingFixture("3a. v32047_48k.f32", failures);
        }

        if (okFp) {
            const std::size_t i0 = std::min(rawFp.size(), static_cast<std::size_t>(65.0 * kSr));
            const std::size_t i1 = std::min(rawFp.size(), static_cast<std::size_t>(105.0 * kSr));
            std::vector<float> seg(rawFp.begin() + static_cast<std::ptrdiff_t>(i0), rawFp.begin() + static_cast<std::ptrdiff_t>(i1));
            runPreGainInPlace(seg, 1.0f, 15.5f);
            for (auto ns : {NoiseSuppression::standard, NoiseSuppression::strong}) {
                const auto frames = runTuner(ns, seg);
                for (const auto& f : frames) {
                    if (f.mono.detection != Detection::tracked) continue;
                    if (f.mono.targetHz > 1150.0) {
                        if (ns == NoiseSuppression::strong) ++fpStrTr;
                        else ++fpStdTr;
                    }
                    for (std::size_t hk = 1; hk < harmonicCount; ++hk) {
                        if (f.harmonics[hk].detection == Detection::tracked && f.harmonics[hk].targetHz > 4800.0) {
                            ++fpHiRings;
                        }
                    }
                }
            }
            char buf[160];
            std::snprintf(buf, sizeof(buf), "std=%d,strong=%d,rings>4.8k=%d", fpStdTr, fpStrTr, fpHiRings);
            check(fpStdTr >= 82 && fpStrTr >= 90 && fpHiRings >= 20,
                  "[FIELD] 3b. fp30x_48k.f32 piano and strobe rings", buf);
        } else {
            model110_test::missingFixture("3b. fp30x_48k.f32", failures);
        }
    }

    // =========================================================================
    // Test 4: Ambient Cloth-Friction / Sigh / Sibilance & 16.99 kHz PMIC Spur Immunity
    //         + Live C8 Strike Lock Over Continuous 16.99 kHz Ultrasonic Coil Spur
    // =========================================================================
    {
        int falseRustle = 0, falseSibilanceSpur = 0, c8OverSpurFrames = 0;
        std::vector<float> raw58;
        if (loadRawF32("v32058_48k.f32", raw58)) {
            for (float sc : {0.08f, 0.35f, 1.00f}) {
                std::vector<float> pcm = raw58;
                runPreGainInPlace(pcm, sc, 15.5f);
                for (auto ns : {NoiseSuppression::standard, NoiseSuppression::strong}) {
                    for (const auto& f : runTuner(ns, pcm)) {
                        if (f.mono.detection == Detection::tracked) ++falseRustle;
                    }
                }
            }
            char field[80];
            std::snprintf(field, sizeof(field), "false=%d", falseRustle);
            check(falseRustle == 0, "[FIELD] 4a. v32058_48k.f32 rustle and sigh", field);
        } else {
            model110_test::missingFixture("4a. v32058_48k.f32", failures);
        }

        // Synthesize 4.5s of broadband 6..14 kHz sibilance bursts + continuous 16,992.2 Hz (= 4 * 4248 Hz C8!)
        // display/PMIC coil spur, followed at t=3.30s by a real C8 (4215 Hz, 2f=8510 Hz, 3f=12920 Hz) strike!
        const std::size_t NS = static_cast<std::size_t>(4.5 * kSr);
        std::vector<float> spcm(NS, 0.0f);
        std::mt19937 rng(4800184);
        std::normal_distribution<double> norm(0.0, 1.0);
        double bp1 = 0.0, bp2 = 0.0;
        for (std::size_t i = 0; i < NS; ++i) {
            const double t = static_cast<double>(i) / kSr;
            const double w = norm(rng);
            // High-frequency sibilant friction band (~7..13 kHz) pulsing at t=0.6..1.1s and t=1.8..2.4s
            const double xhp = w - bp1;
            bp1 = 0.35 * bp1 + 0.65 * w;
            bp2 = 0.25 * bp2 + 0.75 * xhp;
            const bool inSib = (t >= 0.60 && t <= 1.15) || (t >= 1.80 && t <= 2.45);
            const double sib = inSib ? (0.014 * bp2) : (0.00012 * w);
            // Continuous 16,992.2 Hz PMIC/OLED switching spur present from t=0
            const double coilSpur = 0.0042 * std::sin(2.0 * kPi * 16992.2 * t);
            double c8 = 0.0;
            if (t >= 3.30 && t < 3.72) {
                const double td = t - 3.30;
                const double atk = 1.0 - std::exp(-td / 0.0011);
                c8 = 0.0085 * atk * std::exp(-td / 0.075) * std::sin(2.0 * kPi * 4215.0 * td)
                   + 0.0022 * atk * std::exp(-td / 0.055) * std::sin(2.0 * kPi * 8510.0 * td)
                   + 0.0010 * atk * std::exp(-td / 0.045) * std::sin(2.0 * kPi * 12920.0 * td);
            }
            spcm[i] = static_cast<float>(sib + coilSpur + c8);
        }
        runPreGainInPlace(spcm, 1.0f, 15.5f);
        for (const auto& f : runTuner(NoiseSuppression::standard, spcm)) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t < 3.25) ++falseSibilanceSpur;
            else if (t >= 3.30 && t <= 3.85 && std::abs(hzToCents(f.mono.targetHz, 4186.01)) < 35.0) {
                ++c8OverSpurFrames;
            }
        }

        char buf[200];
        std::snprintf(buf, sizeof(buf),
                      "sibilance_17kSpur_false=%d, true_C8_over_17kSpur_frames=%d",
                      falseSibilanceSpur, c8OverSpurFrames);
        check(falseSibilanceSpur == 0 && c8OverSpurFrames >= 2,
              "[SYNTH] 4b. 7..13 kHz Sibilance & 16.99 kHz Hardware Coil-Spur Immunity", buf);
    }

    // =========================================================================
    // Test 5: 16 kHz Low-SampleRate Auto-Bypass & 48 kHz Lock-Free RealtimeTuner Bridge
    // =========================================================================
    {
        // 5a. 16 kHz sample rate (sidecar must cleanly auto-bypass without OOB or distortion)
        const int sr16 = 16000;
        const std::size_t N16 = static_cast<std::size_t>(1.6 * sr16);
        std::vector<float> pcm16(N16);
        for (std::size_t i = 0; i < N16; ++i) {
            const double t = static_cast<double>(i) / sr16;
            pcm16[i] = static_cast<float>(0.08 * std::sin(2.0 * kPi * 440.0 * t) +
                                          0.03 * std::sin(2.0 * kPi * 880.0 * t));
        }
        int a4Hits16k = 0;
        double lastErr16k = 99.0;
        for (const auto& f : runTuner(NoiseSuppression::standard, pcm16, sr16)) {
            if (f.mono.detection == Detection::tracked && std::abs(hzToCents(f.mono.targetHz, 440.0)) < 10.0) {
                ++a4Hits16k;
                lastErr16k = std::abs(f.mono.cents);
            }
        }

        // 5b. 48 kHz RealtimeTuner 3-thread lock-free bridge streaming F7 (2793.8 Hz + 2f=5660 Hz + 3f=8610 Hz)
        Config rtCfg{};
        rtCfg.sampleRate = kSr;
        rtCfg.mode = Mode::mono;
        rtCfg.inputProfile = InputProfile::mic;
        rtCfg.noiseSuppression = NoiseSuppression::standard;
        rtCfg.gateDbfs = -66.0;
        RealtimeTuner rt(rtCfg);
        const std::size_t N48 = static_cast<std::size_t>(1.2 * kSr);
        std::vector<float> pcm48(N48, 0.0f);
        for (std::size_t i = static_cast<std::size_t>(0.25 * kSr); i < N48; ++i) {
            const double td = static_cast<double>(i - static_cast<std::size_t>(0.25 * kSr)) / kSr;
            if (td < 0.45) {
                const double atk = 1.0 - std::exp(-td / 0.0012);
                pcm48[i] = static_cast<float>(
                    0.060 * atk * std::exp(-td / 0.14) * std::sin(2.0 * kPi * 2810.0 * td) +
                    0.016 * atk * std::exp(-td / 0.10) * std::sin(2.0 * kPi * 5665.0 * td) +
                    0.008 * atk * std::exp(-td / 0.08) * std::sin(2.0 * kPi * 8615.0 * td));
            }
        }
        int rtF7Hits = 0, rtHiRings = 0;
        for (std::size_t p = 0; p < N48; p += 1024) {
            const std::size_t ch = std::min<std::size_t>(1024, N48 - p);
            rt.writeAudioFloat(&pcm48[p], ch, 1, 1);
            rt.processAvailable(4096);
            Frame snap{};
            if (rt.readLatestFrame(snap) && snap.mono.detection == Detection::tracked &&
                std::abs(hzToCents(snap.mono.targetHz, 2793.83)) < 35.0) {
                ++rtF7Hits;
                if (snap.harmonics[1].detection == Detection::tracked && snap.harmonics[1].hz > 5000.0) {
                    ++rtHiRings;
                }
            }
        }

        char buf[200];
        std::snprintf(buf, sizeof(buf),
                      "16kHz_A4_frames=%d(err=%.2fc), 48kHz_RealtimeTuner_F7=%d(rings>5k=%d,dropped=%llu)",
                      a4Hits16k, lastErr16k, rtF7Hits, rtHiRings,
                      static_cast<unsigned long long>(rt.droppedSamples()));
        check(a4Hits16k >= 20 && lastErr16k < 0.50 && rtF7Hits >= 3 && rtHiRings >= 2 && rt.droppedSamples() == 0,
              "5. 16 kHz Auto-Bypass Safety & 48 kHz Lock-Free RealtimeTuner Sidecar Streaming", buf);
    }

    // =========================================================================
    // Test 6: 48 kHz Single-Core Real-Time CPU Load & Conditional Wake Overhead
    // =========================================================================
    {
        const std::size_t NB = static_cast<std::size_t>(10.0 * kSr);
        std::mt19937 rng(4800186);
        std::normal_distribution<double> norm(0.0, 1.0);

        std::vector<float> wIdle(NB), wBassMid(NB), wMixed(NB), wTreble(NB);
        const double mixNotes[6] = {82.41, 261.63, 783.99, 2093.00, 2793.83, 4186.01};
        const double trNotes[5]  = {2093.00, 2637.02, 3135.96, 3951.07, 4186.01};

        for (std::size_t i = 0; i < NB; ++i) {
            const double ts = static_cast<double>(i) / kSr;
            const double wn = norm(rng);
            wIdle[i] = static_cast<float>(0.00010 * wn);

            const int segB = static_cast<int>(ts / 2.0) % 3;
            const double fB = (segB == 0) ? 82.41 : ((segB == 1) ? 146.83 : 440.00);
            const double tdB = std::fmod(ts, 2.0);
            double sB = 0.00010 * wn;
            for (int h = 1; h <= 5; ++h) {
                sB += (0.045 / h) * std::exp(-tdB / 1.3) * std::sin(2.0 * kPi * fB * h * ts);
            }
            wBassMid[i] = static_cast<float>(sB);

            const int segM = static_cast<int>(ts / 1.0) % 6;
            const double fM = mixNotes[segM];
            const double tdM = std::fmod(ts, 1.0);
            double sM = 0.00010 * wn;
            for (int h = 1; h <= 4; ++h) {
                if (fM * h > 18500.0) break;
                const double fh = fM * h * std::sqrt(1.0 + ((fM > 1500.0) ? 0.008 : 0.0003) * h * h);
                sM += (0.045 / (h * h)) * std::exp(-tdM / ((fM > 1500.0) ? 0.16 : 0.9)) * std::sin(2.0 * kPi * fh * ts);
            }
            wMixed[i] = static_cast<float>(sM);

            const int segT = static_cast<int>(ts / 0.35) % 5;
            const double fT = trNotes[segT];
            const double tdT = std::fmod(ts, 0.35);
            double sT = 0.00010 * wn;
            for (int h = 1; h <= 4; ++h) {
                if (fT * h > 18500.0) break;
                const double fh = fT * h * std::sqrt(1.0 + 0.009 * h * h);
                sT += (0.050 / (h * h)) * std::exp(-tdT / 0.22) * std::sin(2.0 * kPi * fh * ts);
            }
            wTreble[i] = static_cast<float>(sT);
        }

        const double cpuIdle   = benchCpuPercent(wIdle);
        const double cpuBass   = benchCpuPercent(wBassMid);
        const double cpuMixed  = benchCpuPercent(wMixed);
        const double cpuTreble = benchCpuPercent(wTreble);

        char buf[220];
        std::snprintf(buf, sizeof(buf),
                      "idle=%.2f%%, bassMid(0%% wake)=%.2f%%, mixed=%.2f%%, continuousTreble(100%% wake)=%.2f%%",
                      cpuIdle, cpuBass, cpuMixed, cpuTreble);
        check(cpuIdle < 2.50 && cpuBass < 12.50 && cpuMixed < 13.50 && cpuTreble < 15.50,
              "6. 48 kHz Single-Core CPU Occupancy & Conditional Wake Budget", buf);
    }

    std::printf("v0.0.5 48 kHz Conditional Treble-Overtone Sidecar Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
