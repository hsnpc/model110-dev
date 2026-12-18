#include <algorithm>
#include <array>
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

// Exact replica of android_jni_bridge.cpp's applySmoothPreGainBlock (targetGain = 15.5f for built-in MIC)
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
    // Test 1: Video 12 (1000031845.mp4 00:57-01:36) Untouched-Peg 6E2 Repeatability
    //         8 consecutive plucks on an untouched 6E2 string (true steady f0 = -7.50c,
    //         alphaB = 0.145) alternating soft thumb plucks (+2c stretch) vs violent
    //         hard bridge picks (+18c stretch, 7f..14f 12x taller than 2f on attack!).
    //         Previously: Kalman peakAmp latched onto the 7f..14f attack burst and froze
    //         readings at +3.27c / +5.13c vs -10.2c (15.4c scatter!).
    //         Must converge EVERY pluck within <= 1.25c of -7.50c with <= 1.35c spread!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.noiseSuppression = NoiseSuppression::strong;
        cfg.gateDbfs = -66.0;

        const double trueCents = -7.50;
        const double trueF1 = 82.4069 * std::exp2(trueCents / 1200.0);
        const double alphaB = 0.145;
        const std::size_t N = kSr * 20;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184501);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            pcm[n] = static_cast<float>(lp * 0.00010 + w * 0.00004);
        }

        for (int p = 0; p < 8; ++p) {
            const double t0 = 0.45 + p * 2.40;
            const std::size_t s0 = static_cast<std::size_t>(t0 * kSr);
            const bool hardBridgePick = ((p % 2) == 1);
            const bool fifthNodePick = (p == 3 || p == 7);
            const double stretch0 = hardBridgePick ? 18.0 : 2.2;
            std::array<double, 14> ph{};

            for (std::size_t kN = 0; kN < static_cast<std::size_t>(2.05 * kSr) && (s0 + kN) < N; ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.002);
                const double stretchC = stretch0 * std::exp(-td / 0.15);
                double sig = 0.0;
                for (int h = 1; h < 14; ++h) { // 1f missing on phone MEMS mic!
                    const int k = h + 1;
                    if (fifthNodePick && (k % 5) == 0) continue;
                    double amp = 0.0;
                    double tau = 1.25;
                    if (!hardBridgePick) {
                        amp = (k <= 5) ? (0.014 / std::pow(k - 1.0, 0.45)) : (0.0018 / k);
                        tau = 1.35 / (1.0 + 0.14 * (k - 2));
                    } else {
                        // Violent bridge pick: 7f..14f carry massive attack burst while 2f/3f are 10x smaller!
                        amp = (k <= 4) ? 0.0085 : ((k >= 7) ? 0.046 : 0.016);
                        tau = (k <= 3) ? 1.38 : (0.14 / (1.0 + 0.12 * (k - 4)));
                    }
                    const double fk = trueF1 * k * std::exp2((alphaB * (k * k - 1.0) + stretchC) / 1200.0);
                    ph[static_cast<std::size_t>(h)] += 2.0 * kPi * fk / kSr;
                    sig += atk * amp * std::exp(-td / tau) * std::sin(ph[static_cast<std::size_t>(h)]);
                }
                pcm[s0 + kN] += static_cast<float>(sig);
            }
        }

        const auto frames = runSignal(cfg, pcm);
        int plucksOk = 0;
        double minPluckMean = 99.0, maxPluckMean = -99.0;
        std::string detail;
        for (int p = 0; p < 8; ++p) {
            const double t0 = 0.45 + p * 2.40;
            double cSum = 0.0;
            int cnt = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= t0 + 0.60 && t <= t0 + 1.85 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                    cSum += f.mono.cents;
                    ++cnt;
                }
            }
            const double meanC = (cnt > 0) ? (cSum / cnt) : 99.0;
            if (cnt >= 12 && std::abs(meanC - trueCents) <= 1.10) ++plucksOk;
            minPluckMean = std::min(minPluckMean, meanC);
            maxPluckMean = std::max(maxPluckMean, meanC);
            char item[32];
            std::snprintf(item, sizeof(item), "P%d(%+.2fc)", p + 1, meanC);
            detail += item;
            if (p < 7) detail += " ";
        }
        const double spreadC = maxPluckMean - minPluckMean;
        char buf[320];
        std::snprintf(buf, sizeof(buf), "ok=%d/8, spread=%.2fc [%.2f..%.2fc vs %.2fc] | %s",
                      plucksOk, spreadC, minPluckMean, maxPluckMean, trueCents, detail.c_str());
        check(plucksOk == 8 && spreadC <= 1.35,
              "[SYNTH] 1. Video 12 Untouched-Peg 6E2 Inter-Pluck Cent Repeatability (Soft Thumb vs Hard Bridge Slap)", buf);
    }

    // =========================================================================
    // Test 2: Video 12 (00:11-00:19 & 01:43) Standard Mode Idle Breath / Air / Mains
    //         Sub-75 Hz Ghost Immunity at 15.5x Built-In MIC Pre-Gain
    //         Tests E0 (20.25 Hz + 40.5 + 60.75 Hz), Ab1 (52.46 Hz), A1 (55.0 Hz),
    //         C2 (66.91 Hz), and D2 (71.94 Hz) non-musical room/breath bumps!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.noiseSuppression = NoiseSuppression::standard;
        cfg.gateDbfs = -66.0;

        const std::size_t N = kSr * 14;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184502);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            // Raw Oboe VoiceRecognition mic floor before 15.5x JNI pre-gain + 60.75 Hz mains hum
            double rawS = lp * 0.000014 + w * 0.000005 + 0.000018 * std::sin(2.0 * kPi * 60.75 * t);

            // Real 6E2 pluck at t = 0.6..3.8s
            if (t >= 0.60 && t <= 3.80) {
                const double td = t - 0.60;
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (int k = 2; k <= 8; ++k) {
                    const double amp = 0.00045 / std::pow(k - 1.0, 0.50);
                    const double tau = 1.35 / (1.0 + 0.14 * (k - 2));
                    rawS += atk * amp * std::exp(-td / tau) * std::sin(2.0 * kPi * (82.25 * k) * td);
                }
            }
            // 00:11 E0 (20.25 Hz = 60.75/3) breath/handling pressure wave (1f + 2f + mains 3f, NO upper ladder!)
            if (t >= 4.50 && t <= 6.20) {
                const double env = std::sin(kPi * (t - 4.50) / 1.70);
                rawS += env * (0.00012 * std::sin(2.0 * kPi * 20.25 * t) +
                               0.00007 * std::sin(2.0 * kPi * 40.50 * t));
            }
            // 00:14 Ab1 (52.46 Hz) & A1 (55.0 Hz) single/dual-bump breath air resonance
            if (t >= 6.60 && t <= 8.40) {
                const double env = std::sin(kPi * (t - 6.60) / 1.80);
                rawS += env * (0.00010 * std::sin(2.0 * kPi * 52.46 * t) +
                               0.00004 * std::sin(2.0 * kPi * 104.92 * t));
            }
            // 00:13 C2 (66.91 Hz) & 01:43 D2 (71.94 Hz) single-mode room/desk resonance without upper harmonic comb
            if (t >= 8.80 && t <= 10.60) {
                const double env = std::sin(kPi * (t - 8.80) / 1.80);
                rawS += env * (0.00009 * std::sin(2.0 * kPi * 66.91 * t) +
                               0.00009 * std::sin(2.0 * kPi * 71.94 * t));
            }
            // Second real 6E2 pluck at t = 11.0..13.8s
            if (t >= 11.00 && t <= 13.80) {
                const double td = t - 11.00;
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (int k = 2; k <= 8; ++k) {
                    const double amp = 0.00045 / std::pow(k - 1.0, 0.50);
                    const double tau = 1.35 / (1.0 + 0.14 * (k - 2));
                    rawS += atk * amp * std::exp(-td / tau) * std::sin(2.0 * kPi * (82.25 * k) * td);
                }
            }
            pcm[n] = static_cast<float>(rawS);
        }

        float g = 15.5f;
        int hold = 0;
        for (std::size_t pos = 0; pos < N; pos += 256) {
            const std::size_t chunk = std::min<std::size_t>(256, N - pos);
            float pk = 0.0f;
            for (std::size_t i = 0; i < chunk; ++i) pk = std::max(pk, std::abs(pcm[pos + i]));
            g = applySmoothPreGainBlock(&pcm[pos], chunk, g, 15.5f, pk, hold);
        }

        const auto frames = runSignal(cfg, pcm);
        int e2Pluck1 = 0, e2Pluck2 = 0, sub75Ghosts = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (f.mono.targetHz < 75.0) {
                ++sub75Ghosts;
            } else if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                if (t < 4.4) ++e2Pluck1;
                else if (t >= 10.9) ++e2Pluck2;
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "E2_p1=%d_fr, E2_p2=%d_fr, sub75Hz_ghosts(E0/Ab1/C2/D2)=%d",
                      e2Pluck1, e2Pluck2, sub75Ghosts);
        check(e2Pluck1 >= 90 && e2Pluck2 >= 80 && sub75Ghosts == 0,
              "[SYNTH] 2. Video 12 Standard Mode (15.5x Pre-Gain): Zero E0/Ab1/A1/C2/D2 Breath/Air Ghosts + Long E2 Sustain", buf);
    }

    // =========================================================================
    // Test 3: Standard vs Strong Mode Character Separation
    //         - In a quiet room, Standard delivers longer sustain than Strong on 6E2.
    //         - In a noisy fan/chatter room, Strong rejects low-level background chatter
    //           while locking cleanly onto real plucks.
    // =========================================================================
    {
        const std::size_t N = kSr * 7;
        std::vector<float> quietPcm(N, 0.0f);
        std::mt19937 rng(184503);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        std::array<double, 7> ph{};
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double rawS = lp * 0.000022 + w * 0.000010;
            if (t >= 0.50) {
                const double td = t - 0.50;
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (int h = 1; h < 7; ++h) {
                    const int k = h + 1;
                    const double tau = 1.15 / (1.0 + 0.14 * (h - 1));
                    const double amp = 0.00038 / std::pow(static_cast<double>(k), 0.55);
                    ph[static_cast<std::size_t>(h)] += 2.0 * kPi * (82.4069 * k) / kSr;
                    rawS += atk * amp * std::exp(-td / tau) * std::sin(ph[static_cast<std::size_t>(h)]);
                }
            }
            quietPcm[n] = static_cast<float>(rawS * 15.5);
        }

        Config stdCfg;
        stdCfg.sampleRate = kSr;
        stdCfg.mode = Mode::mono;
        stdCfg.inputProfile = InputProfile::mic;
        stdCfg.noiseSuppression = NoiseSuppression::standard;
        stdCfg.gateDbfs = -66.0;

        Config strCfg = stdCfg;
        strCfg.noiseSuppression = NoiseSuppression::strong;

        const auto stdFrames = runSignal(stdCfg, quietPcm);
        const auto strFrames = runSignal(strCfg, quietPcm);
        int stdHits = 0, strHits = 0;
        for (const auto& f : stdFrames) {
            if (f.mono.detection == Detection::tracked && std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++stdHits;
        }
        for (const auto& f : strFrames) {
            if (f.mono.detection == Detection::tracked && std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++strHits;
        }
        // Part B: Noisy fan + formant chatter room -> Strong must have 0 false chatter locks while locking real 6E2!
        std::vector<float> noisyPcm(N, 0.0f);
        double bp1 = 0.0, bp2 = 0.0;
        ph.fill(0.0);
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            bp1 = 0.985 * bp1 + 0.015 * w;
            bp2 = 0.940 * bp2 + 0.060 * w;
            double rawS = bp1 * 0.00018 + (bp2 - bp1) * 0.00016 + w * 0.00008;
            // Continuous stationary 120 Hz fan/AC hum + broadband airflow present from t = 0.0s
            rawS += 0.00007 * std::sin(2.0 * kPi * 120.0 * t);
            if (t >= 3.00) {
                const double td = t - 3.00;
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (int h = 1; h < 7; ++h) {
                    const int k = h + 1;
                    const double tau = 1.25 / (1.0 + 0.13 * (h - 1));
                    const double amp = 0.00065 / std::pow(static_cast<double>(k), 0.50);
                    ph[static_cast<std::size_t>(h)] += 2.0 * kPi * (82.4069 * k) / kSr;
                    rawS += atk * amp * std::exp(-td / tau) * std::sin(ph[static_cast<std::size_t>(h)]);
                }
            }
            noisyPcm[n] = static_cast<float>(rawS * 15.5);
        }
        const auto strNoisyFrames = runSignal(strCfg, noisyPcm);
        int strNoisyFalse = 0, strNoisyE2 = 0;
        for (const auto& f : strNoisyFrames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t < 2.90) ++strNoisyFalse;
            else if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++strNoisyE2;
        }

        char buf[220];
        std::snprintf(buf, sizeof(buf), "Quiet[Std=%d_fr(%.2fs) > Str=%d_fr(%.2fs)], NoisyStr[false=%d, E2=%d_fr]",
                      stdHits, stdHits / 42.0, strHits, strHits / 42.0, strNoisyFalse, strNoisyE2);
        check(stdHits >= 125 && strHits >= 90 && stdHits >= strHits + 10 && strNoisyFalse == 0 && strNoisyE2 >= 90,
              "3. Standard vs Strong Role Separation (Quiet-Room Sustain vs Noisy-Room Rejection)", buf);
    }

    // =========================================================================
    // Test 4: Video 12 (01:17 C5 523.25 Hz, 01:24 B3 246.94 Hz = 3f, 01:44 E4 329.63 Hz = 4f)
    //         End-of-Decay & Finger-Mute Overtone / Fret-Touch Squeak Immunity!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.noiseSuppression = NoiseSuppression::strong;
        cfg.gateDbfs = -66.0;

        const std::size_t N = kSr * 10;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184504);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double s = lp * 0.00010 + w * 0.00004;

            // Pluck #1 (t = 0.5..2.3s): 6E2 muted by finger at t = 2.05s leaving a 45 ms C5 (523.25 Hz) fret-touch squeak!
            if (t >= 0.50 && t < 2.05) {
                const double td = t - 0.50;
                for (int k = 2; k <= 7; ++k) {
                    s += (0.012 / std::sqrt(k - 1.0)) * std::exp(-td / 1.1) * std::sin(2.0 * kPi * (82.41 * k) * td);
                }
            }
            if (t >= 2.05 && t <= 2.18) {
                const double td = t - 2.05;
                s += 0.00095 * std::exp(-td / 0.035) * (std::sin(2.0 * kPi * 523.25 * td) +
                                                        0.45 * std::sin(2.0 * kPi * 1046.5 * td));
            }

            // Pluck #2 (t = 3.4..6.2s): 6E2 where 2f/4f fade fast while 3f (B3 247.2 Hz) & 4f (E4 329.8 Hz) linger at tail!
            if (t >= 3.40 && t <= 6.20) {
                const double td = t - 3.40;
                for (int k = 2; k <= 7; ++k) {
                    const double tau = (k == 3 || k == 4) ? 1.55 : 0.45;
                    s += (0.012 / std::sqrt(k - 1.0)) * std::exp(-td / tau) * std::sin(2.0 * kPi * (82.41 * k) * td);
                }
            }

            // Pluck #3 (t = 7.0..9.2s): Genuine normal 2B3 (246.94 Hz) pluck MUST still lock immediately!
            if (t >= 7.00 && t <= 9.20) {
                const double td = t - 7.00;
                const double atk = 1.0 - std::exp(-td / 0.002);
                for (int k = 1; k <= 5; ++k) {
                    s += atk * (0.016 / std::pow(k, 0.6)) * std::exp(-td / 1.2) * std::sin(2.0 * kPi * (246.94 * k) * td);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int e2Hits = 0, falseUpperBefore7s = 0, realB3After7s = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t < 6.80) {
                if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++e2Hits;
                else if (f.mono.targetHz > 150.0) ++falseUpperBefore7s;
            } else if (t >= 7.05 && std::abs(hzToCents(f.mono.targetHz, 246.9417)) < 25.0) {
                ++realB3After7s;
            }
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "E2=%d, false_C5_B3_E4_on_release=%d, real_B3_pluck=%d",
                      e2Hits, falseUpperBefore7s, realB3After7s);
        check(e2Hits >= 120 && falseUpperBefore7s == 0 && realB3After7s >= 65,
              "[SYNTH] 4. Video 12 Release/Mute Overtone Flash Guard (Zero C5/B3/E4 Tail Flash, Real B3 Pluck Instant)", buf);
    }

    std::printf("\nVideo 12 (1000031845.mp4) E2 Repeatability, Mode Separation & Flash Guard Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
