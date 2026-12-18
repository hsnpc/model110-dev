#include <algorithm>
#include <array>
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

void runPreGainInPlace(std::vector<float>& pcm, float scale = 1.0f, float targetGain = 15.5f) {
    for (auto& x : pcm) x *= scale;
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

bool loadRawF32(const char* baseName, std::vector<float>& out) {
    return model110_test::loadFixtureF32(baseName, out, 4096);
}

}  // namespace

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Pillar 1 & 2 — High-Crest Lever-Buzz Pre-Gain Recovery + Buzzing
    //         Low Strings (F2 ~88.92 Hz Dense Comb & Eb3 ~152.16 Hz Periodic
    //         f_carrier +- m*f0 Buzz Sidebands) in Standard and Strong Modes
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(10.6 * kSr);
        std::vector<float> synthBuzz(N, 0.0f);
        std::mt19937 rng(500501);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t n = 0; n < N; ++n) {
            synthBuzz[n] = static_cast<float>(0.00018 * norm(rng));
        }

        const double tPlucks[9] = {1.0, 2.0, 3.0, 4.0, 5.0, 6.3, 7.3, 8.3, 9.3};
        const double fPlucks[9] = {88.92, 88.92, 88.92, 88.92, 88.92, 152.16, 152.16, 152.16, 152.16};

        for (int p = 0; p < 9; ++p) {
            const std::size_t i0 = static_cast<std::size_t>(tPlucks[p] * kSr);
            const double f0 = fPlucks[p];
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.88 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0022);
                double s = 0.0;
                // Narrow high-crest nail/lever slap impulse at attack (tests Pillar 1 soft-knee!)
                if (m < 18) {
                    s += 0.34 * std::exp(-static_cast<double>(m) / 4.0) * ((m % 2 == 0) ? 1.0 : -0.75);
                }
                if (f0 < 110.0) {
                    // Buzzing F2: attenuated 1f + dense 2f..15f harmonic comb + high buzz chatter
                    for (int k = 1; k <= 15; ++k) {
                        const double a = (k == 1) ? 0.0026 : ((k <= 4) ? (0.0052 / std::sqrt(k)) : (0.0044 / std::pow(k, 0.35)));
                        const double tau = (k <= 5) ? 0.55 : 0.34;
                        s += atk * a * std::exp(-td / tau) * std::sin(2.0 * kPi * (f0 * k) * td + 0.2 * k);
                    }
                    s += 0.0018 * std::exp(-td / 0.32) * norm(rng);
                } else {
                    // Buzzing Eb3: 1f + 2f + 3f + 1423.8 Hz metallic lever carrier AM-modulated at f0!
                    s += atk * 0.0048 * std::exp(-td / 0.52) * std::sin(2.0 * kPi * f0 * td);
                    s += atk * 0.0056 * std::exp(-td / 0.48) * std::sin(2.0 * kPi * (2.0 * f0) * td + 0.4);
                    s += atk * 0.0024 * std::exp(-td / 0.42) * std::sin(2.0 * kPi * (3.0 * f0) * td + 0.8);
                    const double buzzMod = 1.0 + 0.92 * std::cos(2.0 * kPi * f0 * td) + 0.55 * std::cos(4.0 * kPi * f0 * td);
                    s += atk * 0.0042 * std::exp(-td / 0.38) * buzzMod * std::sin(2.0 * kPi * 1423.8 * td);
                    s += 0.0016 * std::exp(-td / 0.30) * norm(rng);
                }
                synthBuzz[i0 + m] += static_cast<float>(s);
            }
        }

        auto evalBuzz = [&](const std::vector<float>& raw, NoiseSuppression ns, int& hitsOut, int& hiFalseOut) {
            std::vector<float> pcm = raw;
            runPreGainInPlace(pcm, 1.0f, 15.5f);
            const auto frames = runTuner(ns, pcm);
            hitsOut = 0;
            hiFalseOut = 0;
            for (int k = 0; k < 9; ++k) {
                int ok = 0;
                for (const auto& fr : frames) {
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (t >= tPlucks[k] && t < tPlucks[k] + 0.85 && fr.mono.detection == Detection::tracked) {
                        if (std::abs(hzToCents(fr.mono.hz, fPlucks[k])) < 45.0) ++ok;
                        else if (fr.mono.hz > 300.0) ++hiFalseOut;
                    }
                }
                if (ok >= 2) ++hitsOut;
            }
        };

        int synStd = 0, synStdHi = 0, synStr = 0, synStrHi = 0;
        evalBuzz(synthBuzz, NoiseSuppression::standard, synStd, synStdHi);
        evalBuzz(synthBuzz, NoiseSuppression::strong,   synStr, synStrHi);

        char buf[180];
        std::snprintf(buf, sizeof(buf), "std=%d/9,str=%d/9,hiFalse=%d/%d", synStd, synStr, synStdHi, synStrHi);
        check(synStd == 9 && synStr == 9 && synStdHi == 0 && synStrHi == 0,
              "[SYNTH] 1a. High-crest lever buzz F2/Eb3", buf);
        std::vector<float> realBuzz;
        if (loadRawF32("repro_buzz_real.f32", realBuzz)) {
            int realStd = 0, realStdHi = 0, realStr = 0, realStrHi = 0;
            evalBuzz(realBuzz, NoiseSuppression::standard, realStd, realStdHi);
            evalBuzz(realBuzz, NoiseSuppression::strong, realStr, realStrHi);
            std::snprintf(buf, sizeof(buf), "std=%d/9,str=%d/9,hiFalse=%d/%d", realStd, realStr, realStdHi, realStrHi);
            check(realStd == 9 && realStr == 9 && realStdHi == 0 && realStrHi == 0,
                  "[FIELD] 1b. repro_buzz_real.f32 F2/Eb3", buf);
        } else {
            model110_test::missingFixture("1b. repro_buzz_real.f32", failures, true);
        }
    }

    // =========================================================================
    // Test 2: Pillar 3 — 25-String Reverberant Sympathetic Harp C#6 (1114.5 Hz)
    //         Short Single-Partial Plucks & Rapid 0.58s Same-String Re-Plucks
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(8.4 * kSr);
        std::vector<float> synthCs6(N, 0.0f);
        std::mt19937 rng(500502);
        std::normal_distribution<double> norm(0.0, 1.0);

        // Continuous 25-string sympathetic soundboard bed (single-partial open lower harp strings including 1/3, 1/4, 1/6)
        const double sympFreqs[] = {139.3, 165.4, 185.75, 210.5, 278.6, 304.8, 371.5, 442.0, 539.5, 821.0};
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double bg = 0.00009 * norm(rng);
            for (int si = 0; si < 10; ++si) {
                const double env = 0.65 + 0.35 * std::sin(2.0 * kPi * (0.23 + 0.07 * si) * t + si);
                bg += 0.0014 * env * std::sin(2.0 * kPi * sympFreqs[si] * t + 0.5 * si);
            }
            synthCs6[n] = static_cast<float>(bg);
        }

        const double csTimes[10] = {0.90, 1.65, 2.40, 3.10, 3.68, 4.26, 5.10, 5.68, 6.26, 7.10};
        for (int k = 0; k < 10; ++k) {
            const std::size_t i0 = static_cast<std::size_t>(csTimes[k] * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.42 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0015);
                // Short damped nylon treble harp pluck (tau = 0.11s, single pure fundamental)
                const double s = atk * 0.0125 * std::exp(-td / 0.115) * std::sin(2.0 * kPi * 1114.5 * td);
                synthCs6[i0 + m] += static_cast<float>(s);
            }
        }

        auto evalCs6 = [&](const std::vector<float>& raw, NoiseSuppression ns) {
            std::vector<float> pcm = raw;
            runPreGainInPlace(pcm, 1.0f, 15.5f);
            const auto frames = runTuner(ns, pcm);
            int hits = 0;
            for (int k = 0; k < 10; ++k) {
                int ok = 0;
                for (const auto& fr : frames) {
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (t >= csTimes[k] && t < csTimes[k] + 0.48 && fr.mono.detection == Detection::tracked) {
                        if (std::abs(hzToCents(fr.mono.hz, 1114.5)) < 40.0) ++ok;
                    }
                }
                if (ok >= 1) ++hits;
            }
            return hits;
        };

        const int synStd = evalCs6(synthCs6, NoiseSuppression::standard);
        const int synStr = evalCs6(synthCs6, NoiseSuppression::strong);

        char buf[180];
        std::snprintf(buf, sizeof(buf), "std=%d/10,str=%d/10", synStd, synStr);
        check(synStd == 10 && synStr == 10, "[SYNTH] 2a. 25-string C#6 harp plucks", buf);
        std::vector<float> realCs6;
        if (loadRawF32("repro_cs6_real.f32", realCs6)) {
            const int realStd = evalCs6(realCs6, NoiseSuppression::standard);
            const int realStr = evalCs6(realCs6, NoiseSuppression::strong);
            std::snprintf(buf, sizeof(buf), "std=%d/10,str=%d/10", realStd, realStr);
            check(realStd == 10 && realStr == 10, "[FIELD] 2b. repro_cs6_real.f32 C#6 harp plucks", buf);
        } else {
            model110_test::missingFixture("2b. repro_cs6_real.f32", failures, true);
        }
    }

    // =========================================================================
    // Test 3: Pillar 4A — Harp C6 (+34c, 1067.5 Hz) With 1f + 2f + 4f (Weak 3f)
    //         -> 0 C7 (2135 Hz = 2f) Octave Jumps & 0 F4 (355.8 Hz = 1/3f) Locks,
    //            While True C7 (2093 Hz) Still Locks Cleanly
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(8.2 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(500503);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t n = 0; n < N; ++n) pcm[n] = static_cast<float>(0.00007 * norm(rng));

        const double fC6 = 1067.50; // C6 +34c (whose 1/3 is 355.83 Hz < 360 Hz and whose 2f+4f form 2135+4270 Hz!)
        for (int p = 0; p < 6; ++p) {
            const std::size_t i0 = static_cast<std::size_t>((0.40 + p * 0.95) * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.72 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0016);
                double s = 0.0;
                // Pluck near 1/3 node: strong 1f, prominent 2f (1.15x of 1f!), near-zero 3f, audible 4f!
                s += atk * 0.0110 * std::exp(-td / 0.22) * std::sin(2.0 * kPi * fC6 * td);
                s += atk * 0.0125 * std::exp(-td / 0.19) * std::sin(2.0 * kPi * (2.0 * fC6) * td + 0.3);
                s += atk * 0.0046 * std::exp(-td / 0.14) * std::sin(2.0 * kPi * (4.0 * fC6) * td + 0.7);
                pcm[i0 + m] += static_cast<float>(s);
            }
        }
        // Genuine C7 (2093.0 Hz) strike at t = 6.50s
        {
            const std::size_t i0 = static_cast<std::size_t>(6.50 * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.75 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0014);
                const double s = atk * 0.0120 * std::exp(-td / 0.20) * std::sin(2.0 * kPi * 2093.0 * td)
                               + atk * 0.0040 * std::exp(-td / 0.14) * std::sin(2.0 * kPi * 4186.0 * td);
                pcm[i0 + m] += static_cast<float>(s);
            }
        }

        runPreGainInPlace(pcm, 1.0f, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);
        int c6Plucks = 0, falseC7 = 0, falseF4 = 0, trueC7Frames = 0;
        for (int p = 0; p < 6; ++p) {
            const double t0 = 0.40 + p * 0.95;
            int ok = 0;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 0.85 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.hz, fC6)) < 45.0) ++ok;
                    else if (fr.mono.hz > 1900.0) ++falseC7;
                    else if (fr.mono.hz >= 330.0 && fr.mono.hz <= 385.0) ++falseF4;
                }
            }
            if (ok >= 4) ++c6Plucks;
        }
        for (const auto& fr : frames) {
            const double t = static_cast<double>(fr.inputSamples) / kSr;
            if (t >= 6.50 && t <= 7.50 && fr.mono.detection == Detection::tracked &&
                std::abs(hzToCents(fr.mono.hz, 2093.0)) < 35.0) {
                ++trueC7Frames;
            }
        }

        char buf[180];
        std::snprintf(buf, sizeof(buf), "C6_1f2f4f=%d/6, falseC7_2f=%d, falseF4_1over3=%d, trueC7_fr=%d",
                      c6Plucks, falseC7, falseF4, trueC7Frames);
        check(c6Plucks == 6 && falseC7 == 0 && falseF4 == 0 && trueC7Frames >= 6,
              "3. Harp C6 (1f+2f+4f) -> 0 C7 Octave Jumps & 0 F4 (1/3f) Subharmonic Locks + Crisp True C7", buf);
    }

    // =========================================================================
    // Test 4: Pillar 4B — Harp C#6 (1113 Hz) Decay Over Room Sub-Bass Rumble
    //         -> 0 Ab0 (~25.3 Hz = 1/44f) Subharmonic Hallucinations
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(6.0 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(500504);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            // Ambient 25.3 Hz HVAC/floor standing ripple + thermal floor
            pcm[n] = static_cast<float>(0.00008 * norm(rng) + 0.00032 * std::sin(2.0 * kPi * 25.30 * t));
        }
        for (int p = 0; p < 5; ++p) {
            const std::size_t i0 = static_cast<std::size_t>((0.50 + p * 1.05) * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.55 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0016);
                pcm[i0 + m] += static_cast<float>(atk * 0.0115 * std::exp(-td / 0.16) * std::sin(2.0 * kPi * 1113.2 * td));
            }
        }
        runPreGainInPlace(pcm, 1.0f, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);
        int cs6Hits = 0, sub55False = 0;
        for (int p = 0; p < 5; ++p) {
            const double t0 = 0.50 + p * 1.05;
            int ok = 0;
            for (const auto& fr : frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 0.95 && fr.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(fr.mono.hz, 1113.2)) < 40.0) ++ok;
                    if (fr.mono.hz < 55.0) ++sub55False;
                }
            }
            if (ok >= 2) ++cs6Hits;
        }
        char buf[140];
        std::snprintf(buf, sizeof(buf), "C#6_plucks=%d/5, sub55Hz_Ab0_false=%d", cs6Hits, sub55False);
        check(cs6Hits == 5 && sub55False == 0,
              "4. Harp C#6 (1113 Hz) Decay Over Sub-Bass Standing Wave -> 0 Ab0 (1/44f) Hallucinations", buf);
    }

    // =========================================================================
    // Test 5: Pillar 5 — Midrange Harp Dual-Polarization Beat-Trough (A3 & D4)
    //         -> 0 Unplucked +1 Octave (2f) Jumps During Polarization Node,
    //            Immediate Lock on Genuine Fresh Octave Pluck
    // =========================================================================
    {
        const std::size_t N = static_cast<std::size_t>(7.2 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(500505);
        std::normal_distribution<double> norm(0.0, 1.0);
        for (std::size_t n = 0; n < N; ++n) pcm[n] = static_cast<float>(0.00006 * norm(rng));

        // Pluck 1: A3 (220 Hz) at t=0.40..2.50s with deep 1f polarization null around td=0.85s while 2f (440 Hz) swells
        auto addPolarizationHarpNote = [&](double t0, double f0) {
            const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(2.00 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0020);
                // Dual-plane harp string beat: 1f hits 4% null around td=0.78s while 2f peaks at anti-phase!
                const double env1 = 0.04 + 0.96 * std::abs(std::cos(2.0 * kPi * 0.32 * td));
                const double env2 = 0.25 + 0.75 * std::abs(std::sin(2.0 * kPi * 0.32 * td));
                double s = atk * 0.0150 * env1 * std::exp(-td / 1.15) * std::sin(2.0 * kPi * f0 * td)
                         + atk * 0.0115 * env2 * std::exp(-td / 1.05) * std::sin(2.0 * kPi * (2.0 * f0) * td + 0.4)
                         + atk * 0.0032 * std::exp(-td / 0.75) * std::sin(2.0 * kPi * (3.0 * f0) * td + 0.9);
                pcm[i0 + m] += static_cast<float>(s);
            }
        };
        addPolarizationHarpNote(0.40, 220.00); // A3
        addPolarizationHarpNote(2.70, 293.66); // D4

        // Genuine fresh D5 (587.33 Hz) pluck at t = 5.10s!
        {
            const std::size_t i0 = static_cast<std::size_t>(5.10 * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(1.20 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0018);
                pcm[i0 + m] += static_cast<float>(
                    atk * 0.0150 * std::exp(-td / 0.65) * std::sin(2.0 * kPi * 587.33 * td) +
                    atk * 0.0055 * std::exp(-td / 0.45) * std::sin(2.0 * kPi * 1174.66 * td));
            }
        }

        runPreGainInPlace(pcm, 1.0f, 15.5f);
        const auto frames = runTuner(NoiseSuppression::standard, pcm);
        int a3Ok = 0, a3OctJump = 0, d4Ok = 0, d4OctJump = 0, trueD5Ok = 0;
        for (const auto& fr : frames) {
            if (fr.mono.detection != Detection::tracked) continue;
            const double t = static_cast<double>(fr.inputSamples) / kSr;
            if (t >= 0.40 && t < 2.55) {
                if (std::abs(hzToCents(fr.mono.hz, 220.00)) < 35.0) ++a3Ok;
                else if (fr.mono.hz > 380.0) ++a3OctJump;
            } else if (t >= 2.70 && t < 4.95) {
                if (std::abs(hzToCents(fr.mono.hz, 293.66)) < 35.0) ++d4Ok;
                else if (fr.mono.hz > 500.0) ++d4OctJump;
            } else if (t >= 5.10 && t < 6.50) {
                if (std::abs(hzToCents(fr.mono.hz, 587.33)) < 35.0) ++trueD5Ok;
            }
        }
        char buf[190];
        std::snprintf(buf, sizeof(buf), "A3_fr=%d(2f_jump=%d), D4_fr=%d(2f_jump=%d), freshD5_fr=%d",
                      a3Ok, a3OctJump, d4Ok, d4OctJump, trueD5Ok);
        check(a3Ok >= 25 && a3OctJump == 0 && d4Ok >= 25 && d4OctJump == 0 && trueD5Ok >= 20,
              "5. Midrange Harp Dual-Polarization Beat-Trough Guard (0 Unplucked 2f Jumps + Crisp Fresh Octave)", buf);
    }

    // =========================================================================
    // Test 6: Pillar 2 Noise Immunity — Cloth/Chair Friction + Human Sigh & Idle Gaps
    //         (0 False Frames in BOTH Standard and Strong Modes!)
    // =========================================================================
    {
        // Synthetic cloth rub + pharyngeal sigh formant sweep (500..900 Hz + HF aspiration hiss)
        const std::size_t N = static_cast<std::size_t>(5.0 * kSr);
        std::vector<float> synthNoise(N, 0.0f);
        std::mt19937 rng(500506);
        std::normal_distribution<double> norm(0.0, 1.0);
        double b1 = 0.0, b2 = 0.0;
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            // Resonant AR(2) formant around 760 Hz driven purely by white aspiration noise (human sigh)
            const double fForm = 740.0 + 90.0 * std::sin(2.0 * kPi * 0.45 * t);
            const double r = 0.965;
            const double a1 = -2.0 * r * std::cos(2.0 * kPi * fForm / kSr);
            const double a2 = r * r;
            const double y = 0.035 * w - a1 * b1 - a2 * b2;
            b2 = b1;
            b1 = y;
            const double sighEnv = (t >= 1.0 && t <= 2.6) ? std::sin(kPi * (t - 1.0) / 1.6) : 0.0;
            const double rubEnv  = (t >= 2.9 && t <= 4.5) ? (0.5 + 0.5 * std::sin(2.0 * kPi * 2.3 * t)) : 0.08;
            synthNoise[n] = static_cast<float>(0.0032 * sighEnv * (y + 0.65 * w) + 0.0040 * rubEnv * w);
        }

        int synFalseStd = 0, synFalseStr = 0;
        {
            std::vector<float> pStd = synthNoise, pStr = synthNoise;
            runPreGainInPlace(pStd, 1.0f, 15.5f);
            runPreGainInPlace(pStr, 1.0f, 15.5f);
            for (const auto& fr : runTuner(NoiseSuppression::standard, pStd))
                if (fr.mono.detection == Detection::tracked) ++synFalseStd;
            for (const auto& fr : runTuner(NoiseSuppression::strong, pStr))
                if (fr.mono.detection == Detection::tracked) ++synFalseStr;
        }

        char buf[140];
        std::snprintf(buf, sizeof(buf), "std=%d,str=%d", synFalseStd, synFalseStr);
        check(synFalseStd == 0 && synFalseStr == 0, "[SYNTH] 6a. Friction and sigh", buf);
        int f58Std = 0, f58Str = 0, f60Std = 0, f60Str = 0;
        std::vector<float> raw58, raw60;
        if (loadRawF32("v32058_48k.f32", raw58)) {
            for (float sc : {0.04f, 0.12f, 0.35f, 1.00f}) {
                std::vector<float> p = raw58;
                runPreGainInPlace(p, sc, 15.5f);
                for (const auto& fr : runTuner(NoiseSuppression::standard, p))
                    if (fr.mono.detection == Detection::tracked) ++f58Std;
                for (const auto& fr : runTuner(NoiseSuppression::strong, p))
                    if (fr.mono.detection == Detection::tracked) ++f58Str;
            }
            std::snprintf(buf, sizeof(buf), "std=%d,str=%d", f58Std, f58Str);
            check(f58Std == 0 && f58Str == 0, "[FIELD] 6b. v32058_48k.f32 friction and sigh", buf);
        } else {
            model110_test::missingFixture("6b. v32058_48k.f32", failures);
        }
        if (loadRawF32("v32060_48k.f32", raw60)) {
            for (float sc : {0.04f, 0.12f, 0.35f}) {
                std::vector<float> p = raw60;
                runPreGainInPlace(p, sc, 15.5f);
                for (const auto& fr : runTuner(NoiseSuppression::standard, p)) {
                    if (fr.mono.detection != Detection::tracked) continue;
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if ((t >= 16.5 && t <= 21.2) || (t >= 28.8 && t <= 30.9) || (t >= 40.5 && t <= 41.5)) ++f60Std;
                }
                for (const auto& fr : runTuner(NoiseSuppression::strong, p)) {
                    if (fr.mono.detection != Detection::tracked) continue;
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if ((t >= 16.5 && t <= 21.2) || (t >= 28.8 && t <= 30.9) || (t >= 40.5 && t <= 41.5)) ++f60Str;
                }
            }
            std::snprintf(buf, sizeof(buf), "std=%d,str=%d", f60Std, f60Str);
            check(f60Std == 0 && f60Str == 0, "[FIELD] 6c. v32060_48k.f32 idle gaps", buf);
        } else {
            model110_test::missingFixture("6c. v32060_48k.f32", failures);
        }
    }

    std::printf("\nv0.0.5 Harp, Buzzing-String & Standard/Strong Noise Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
