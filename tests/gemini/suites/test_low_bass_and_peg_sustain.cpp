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

double phoneMemsMicResponse(double f, double cutoffHz = 105.0) {
    const double r = f / cutoffHz;
    const double r2 = r * r;
    return (r2 * r2) / ((1.0 + r2) * (1.0 + r2));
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

std::vector<float> synthSustainedE2WithPegRamp(double initCents,
                                               double deltaCents,
                                               double pegStartSec,
                                               double pegDurSec,
                                               double decayTauSec,
                                               double initAmp,
                                               bool isPiezoLine,
                                               double totalSec) {
    const std::size_t N = static_cast<std::size_t>(totalSec * kSr);
    std::vector<float> pcm(N, 0.0f);
    std::mt19937 rng(20261210);
    std::normal_distribution<double> norm(0.0, 1.0);
    const double baseF0 = 82.40689;
    const std::array<double, 7> weights = {0.38, 1.00, 0.84, 0.58, 0.40, 0.26, 0.16};
    std::array<double, 7> ph{};
    double lp = 0.0;

    for (std::size_t n = 0; n < N; ++n) {
        const double t = static_cast<double>(n) / kSr;
        const double w = norm(rng);
        lp = 0.993 * lp + 0.007 * w;
        const double noise = isPiezoLine
            ? (w * 0.00003)
            : (lp * 0.00018 + w * 0.00007);

        if (t < 0.20) {
            pcm[n] = static_cast<float>(noise);
            continue;
        }
        const double td = t - 0.20;
        double curCents = initCents;
        if (t >= pegStartSec) {
            const double u = std::clamp((t - pegStartSec) / std::max(0.001, pegDurSec), 0.0, 1.0);
            curCents += deltaCents * u;
        }
        const double sagCents = 4.5 * std::exp(-td / 0.090);
        const double fInst = baseF0 * std::exp2((curCents + sagCents) / 1200.0);
        const double atk = 1.0 - std::exp(-td / 0.0025);

        double sig = 0.0;
        for (std::size_t h = 0; h < weights.size(); ++h) {
            const double k = static_cast<double>(h + 1);
            const double stiff = std::exp2((0.12 * (k * k - 1.0)) / 1200.0);
            const double fk = fInst * k * stiff;
            const double resp = isPiezoLine ? 1.0 : phoneMemsMicResponse(fk, 98.0);
            const double tauH = decayTauSec / (1.0 + 0.12 * static_cast<double>(h));
            ph[h] += 2.0 * kPi * fk / kSr;
            if (ph[h] >= 2.0 * kPi) ph[h] -= 2.0 * kPi;
            sig += initAmp * atk * weights[h] * resp * std::exp(-td / tauH) * std::sin(ph[h]);
        }
        pcm[n] = static_cast<float>(sig + noise);
    }
    return pcm;
}

}  // namespace

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Strong-Sustain +12.0c / 150 ms Peg Turn on 6E2 (82.41 Hz, MIC)
    //         Previously took ~350 ms from pegStart to reach +10.0c.
    //         Must reach +10.0c within <= 245 ms from pegStart (<= 95 ms post-ramp)!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const double pegStart = 1.40;
        const auto pcm = synthSustainedE2WithPegRamp(0.0, +12.0, pegStart, 0.150, 2.60, 0.12, false, 2.60);
        const auto frames = runSignal(cfg, pcm);
        double reach10Ms = -1.0;
        double finalC = -99.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection == Detection::tracked &&
                std::abs(hzToCents(f.mono.targetHz, 82.40689)) < 25.0) {
                if (t >= pegStart && reach10Ms < 0.0 && f.mono.cents >= 10.0) {
                    reach10Ms = (t - pegStart) * 1000.0;
                }
                if (t >= 2.10 && t <= 2.45) finalC = f.mono.cents;
            }
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "reach_+10c_from_start=%.0fms (was ~350ms), settled=%.2fc", reach10Ms, finalC);
        check(reach10Ms > 0.0 && reach10Ms <= 245.0 && std::abs(finalC - 12.0) <= 0.70,
              "1. Strong-Sustain 6E2 +12c/150ms Peg-Turn Responsiveness (MIC)", buf);
    }

    // =========================================================================
    // Test 2: Dimmed Late-Sustain (-30 dB below attack peak!) +12.0c / 150 ms Peg Turn
    //         on BOTH Built-In MIC and External LINE (Piezo) + Strobe Band Verification!
    //         Previously: output stayed frozen at -0.09c even 1.0 second after peg turn!
    // =========================================================================
    {
        for (int modeIdx = 0; modeIdx < 2; ++modeIdx) {
            const bool isLine = (modeIdx == 1);
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = isLine ? InputProfile::pickup : InputProfile::mic;
            cfg.gateDbfs = -64.0;

            // Fast decayTau = 0.72s from loud 0.24 attack -> at t = 2.55s (td = 2.35s),
            // carrier has decayed by exp(-2.35/0.72) = 3.8% (-28.4 dB below initial peakAmp!)
            const double pegStart = 2.55;
            const auto pcm = synthSustainedE2WithPegRamp(0.0, +12.0, pegStart, 0.150, 0.72, 0.24, isLine, 3.80);
            const auto frames = runSignal(cfg, pcm);
            double reach10Ms = -1.0;
            double at1SecC = -99.0;
            double band2C = -99.0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, 82.40689)) < 25.0) {
                    if (t >= pegStart && reach10Ms < 0.0 && f.mono.cents >= 10.0) {
                        reach10Ms = (t - pegStart) * 1000.0;
                    }
                    if (t >= pegStart + 0.45 && t <= pegStart + 0.95) {
                        at1SecC = f.mono.cents;
                        if (f.harmonics[1].detection == Detection::tracked) {
                            band2C = f.harmonics[1].cents;
                        }
                    }
                }
            }
            char buf[200];
            std::snprintf(buf, sizeof(buf), "%s: reach_+10c=%.0fms, post_turn=%.2fc (was frozen -0.09c!), 2f_strobe=%.2fc",
                          isLine ? "LINE" : "MIC", reach10Ms, at1SecC, band2C);
            check(reach10Ms > 0.0 && reach10Ms <= 285.0 && std::abs(at1SecC - 12.0) <= 0.90 && band2C >= 9.5,
                  isLine ? "2b. Dimmed Late-Sustain (-28dB) +12c/150ms Peg Turn & Strobe Ring (LINE/Piezo)"
                         : "2a. Dimmed Late-Sustain (-28dB) +12c/150ms Peg Turn & Strobe Ring (MIC)",
                  buf);
        }
    }

    // =========================================================================
    // Test 3: Dimmed Late-Sustain Fine Micro-Peg Turn (+2.4c over 200 ms, below old 4.6c gate!)
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::pickup;
        cfg.gateDbfs = -64.0;

        const double pegStart = 2.35;
        const auto pcm = synthSustainedE2WithPegRamp(-2.4, +2.4, pegStart, 0.200, 0.78, 0.22, true, 3.60);
        const auto frames = runSignal(cfg, pcm);
        double preSum = 0.0, postSum = 0.0;
        int preCnt = 0, postCnt = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection == Detection::tracked &&
                std::abs(hzToCents(f.mono.targetHz, 82.40689)) < 25.0) {
                if (t >= 1.70 && t <= 2.30) { preSum += f.mono.cents; ++preCnt; }
                if (t >= 2.80 && t <= 3.40) { postSum += f.mono.cents; ++postCnt; }
            }
        }
        const double preC = (preCnt > 0) ? (preSum / preCnt) : -99.0;
        const double postC = (postCnt > 0) ? (postSum / postCnt) : -99.0;
        const double shiftC = postC - preC;
        char buf[160];
        std::snprintf(buf, sizeof(buf), "pre=%.2fc -> post=%.2fc (shift=+%.2fc vs +2.40c target)", preC, postC, shiftC);
        check(preCnt >= 10 && postCnt >= 10 && shiftC >= 1.85 && shiftC <= 2.95,
              "3. Dimmed Late-Sustain +2.4c Micro-Peg Fine Adjustment (No 4.6c Deadband Lock)", buf);
    }

    // =========================================================================
    // Test 4: Weak (1/4-Amplitude) E1 (41.2034 Hz) Chromatic MIC Sensitivity
    //         Previously dropped from 25/25 frames at 1x amplitude to 0/25 at 0.25x!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const double f0 = 41.20344;
        const std::size_t N = static_cast<std::size_t>(2.8 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(412034);
        std::normal_distribution<double> norm(0.0, 1.0);
        std::array<double, 5> ph{};
        // Only 1f..4f present with steep MEMS roll-off (upperHarmCnt == 3, < old >=4 requirement!) at 1/4 amplitude
        const std::array<double, 4> amps = {0.010, 0.022, 0.019, 0.014};
        double lp = 0.0;
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double s = lp * 0.00018 + w * 0.00008;
            if (t >= 0.45) {
                const double td = t - 0.45;
                const double atk = 1.0 - std::exp(-td / 0.004);
                for (std::size_t h = 0; h < amps.size(); ++h) {
                    const double k = static_cast<double>(h + 1);
                    const double resp = phoneMemsMicResponse(f0 * k, 92.0);
                    ph[h] += 2.0 * kPi * (f0 * k) / kSr;
                    // 0.25x amplitude factor!
                    s += 0.25 * atk * amps[h] * resp * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }
        const auto frames = runSignal(cfg, pcm);
        int windowTotal = 0;
        int e1Tracked = 0;
        std::vector<double> steadyErrs;
        double maxSteadyErr = 0.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 0.95 && t <= 2.40) {
                ++windowTotal;
                if (f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, f0)) < 25.0) {
                    ++e1Tracked;
                    if (t >= 1.20) { // After 683 ms 3 kHz sub-bass window is 100% filled with E1
                        steadyErrs.push_back(std::abs(f.mono.cents));
                        maxSteadyErr = std::max(maxSteadyErr, std::abs(f.mono.cents));
                    }
                }
            }
        }
        std::sort(steadyErrs.begin(), steadyErrs.end());
        const double medSteadyErr = steadyErrs.empty() ? 99.0 : steadyErrs[steadyErrs.size() / 2];
        char buf[180];
        std::snprintf(buf, sizeof(buf), "tracked=%d/%d frames (was 0/25!), medErr=%.2fc, maxSteadyErr=%.2fc",
                      e1Tracked, windowTotal, medSteadyErr, maxSteadyErr);
        check(windowTotal >= 50 && e1Tracked >= windowTotal - 2 && medSteadyErr <= 0.45 && maxSteadyErr <= 0.90,
              "4. Weak 1/4-Amplitude E1 (41.20 Hz) Chromatic MIC Multi-Frame Persistence Sensitivity", buf);
    }

    // =========================================================================
    // Test 5: Weak-1f B0 (30.8677 Hz) + 60.0 Hz AC Mains Hum Accuracy (MIC)
    //         2f of B0 = 61.735 Hz sits right next to 60.0 Hz mains hum!
    //         Previously pulled median error to ~2.74c; mutual-consensus 1f..8f PLL
    //         must keep median absolute error <= 0.75c!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const double f0 = 30.86771;
        const std::size_t N = static_cast<std::size_t>(3.2 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(308677);
        std::normal_distribution<double> norm(0.0, 1.0);
        std::array<double, 8> ph{};
        double humPh = 0.0, lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            humPh += 2.0 * kPi * 60.0 / kSr;
            // Persistent 60.0 Hz mains hum + room floor
            double s = 0.0024 * std::sin(humPh) + lp * 0.00016 + w * 0.00007;
            if (t >= 0.50) {
                const double td = t - 0.50;
                const double atk = 1.0 - std::exp(-td / 0.005);
                for (int h = 0; h < 8; ++h) {
                    const double k = static_cast<double>(h + 1);
                    const double baseA = (h == 0) ? 0.0012 : (0.011 / std::pow(k, 0.42));
                    const double resp = phoneMemsMicResponse(f0 * k, 88.0);
                    ph[static_cast<std::size_t>(h)] += 2.0 * kPi * (f0 * k) / kSr;
                    s += atk * baseA * resp * std::sin(ph[static_cast<std::size_t>(h)]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        std::vector<double> absErrs;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 1.25 && t <= 2.95 && f.mono.detection == Detection::tracked &&
                std::abs(hzToCents(f.mono.targetHz, f0)) < 25.0) {
                absErrs.push_back(std::abs(f.mono.cents));
            }
        }
        std::sort(absErrs.begin(), absErrs.end());
        const double medErr = absErrs.empty() ? 99.0 : absErrs[absErrs.size() / 2];
        char buf[160];
        std::snprintf(buf, sizeof(buf), "frames=%zu, median_abs_err=%.2fc (was 2.74c with 60Hz hum!)",
                      absErrs.size(), medErr);
        check(absErrs.size() >= 35 && medErr <= 0.75,
              "5. Weak-1f B0 (30.87 Hz) + 60 Hz Mains Hum Sub-Cent Consensus Accuracy", buf);
    }

    // =========================================================================
    // Test 6: Loosened Guitar 6th-String Stepwise Detune Sweep
    //         (E2 82.41 -> D2 73.42 -> C2 65.41 -> A1 55.00 -> F#1 46.25 Hz)
    //         with weakened saddle amplitude, +32c slack-string pitch sag, and MEMS rolloff!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -64.0;

        const std::array<double, 5> notes = {82.40689, 73.41619, 65.40639, 55.00000, 46.24930};
        const std::array<const char*, 5> names = {"E2", "D2", "C2", "A1", "F#1"};
        int notesPassed = 0;
        std::string summary;

        for (std::size_t idx = 0; idx < notes.size(); ++idx) {
            const double trueF0 = notes[idx] * std::exp2(-4.20 / 1200.0); // True settled pitch = -4.20c
            const double tensionScale = (notes[idx] / 82.40689); // Lower tension -> weaker saddle transfer!
            const std::size_t N = static_cast<std::size_t>(2.8 * kSr);
            std::vector<float> pcm(N, 0.0f);
            std::mt19937 rng(6000 + static_cast<unsigned>(idx));
            std::normal_distribution<double> norm(0.0, 1.0);
            std::array<double, 9> ph{};
            double lp = 0.0;

            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                const double w = norm(rng);
                lp = 0.993 * lp + 0.007 * w;
                double s = lp * 0.00014 + w * 0.00006;
                if (t >= 0.45) {
                    const double td = t - 0.45;
                    const double atk = 1.0 - std::exp(-td / 0.003);
                    // Slack string exhibits +32c pitch sag decaying over 120 ms
                    const double sagC = 32.0 * std::exp(-td / 0.120);
                    const double fInst = trueF0 * std::exp2(sagC / 1200.0);
                    for (int h = 0; h < 9; ++h) {
                        const double k = static_cast<double>(h + 1);
                        if (h == 4) continue; // Picked near 1/5 node (5f missing!)
                        const double stiff = std::exp2((0.08 * tensionScale * (k * k - 1.0)) / 1200.0);
                        const double fk = fInst * k * stiff;
                        const double resp = phoneMemsMicResponse(fk, 102.0);
                        const double amp = 0.026 * tensionScale / std::pow(k, 0.48);
                        const double tau = 1.20 / (1.0 + 0.13 * h);
                        ph[static_cast<std::size_t>(h)] += 2.0 * kPi * fk / kSr;
                        s += atk * amp * resp * std::exp(-td / tau) * std::sin(ph[static_cast<std::size_t>(h)]);
                    }
                }
                pcm[n] = static_cast<float>(s);
            }

            const auto frames = runSignal(cfg, pcm);
            int lockedCnt = 0;
            double cSum = 0.0;
            int settleCnt = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= 0.55 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, notes[idx])) < 25.0) {
                    ++lockedCnt;
                    if (t >= 1.15 && t <= 2.35) {
                        cSum += f.mono.cents;
                        ++settleCnt;
                    }
                }
            }
            const double meanC = (settleCnt > 0) ? (cSum / settleCnt) : 99.0;
            const double errC = std::abs(meanC - (-4.20));
            if (lockedCnt >= 32 && settleCnt >= 18 && errC <= 1.05) ++notesPassed;
            char item[48];
            std::snprintf(item, sizeof(item), "%s(%dfr,%+.2fc) ", names[idx], lockedCnt, meanC);
            summary += item;
        }
        char buf[260];
        std::snprintf(buf, sizeof(buf), "passed=%d/5 (target -4.20c) | %s", notesPassed, summary.c_str());
        check(notesPassed == 5,
              "6. Slack Guitar 6th-String Stepwise Detune Sweep (E2 82Hz -> F#1 46Hz, +32c Sag, 5f=0)", buf);
    }

    // =========================================================================
    // Test 7: Chromatic Semitone-Boundary Peg Bend (E2 +42c -> F2 -32c)
    //         Verifies harmKalman_ shiftReference() eliminates the 80-100c
    //         ring-vs-mono jump when resolvedTarget crosses a semitone!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::pickup;
        cfg.gateDbfs = -62.0;

        const auto pcm = synthSustainedE2WithPegRamp(42.0, +26.0, 1.10, 0.35, 3.00, 0.14, true, 2.20);
        const auto frames = runSignal(cfg, pcm);
        bool sawE2 = false, sawF2 = false;
        double maxRing1Gap = 0.0, maxRing2Gap = 0.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 0.85 && f.mono.detection == Detection::tracked) {
                if (std::abs(hzToCents(f.mono.targetHz, 82.40689)) < 15.0) sawE2 = true;
                if (std::abs(hzToCents(f.mono.targetHz, 87.30706)) < 15.0) sawF2 = true;
                if (f.harmonics[0].detection == Detection::tracked) {
                    maxRing1Gap = std::max(maxRing1Gap, std::abs(f.harmonics[0].cents - f.mono.cents));
                }
                if (f.harmonics[1].detection == Detection::tracked) {
                    maxRing2Gap = std::max(maxRing2Gap, std::abs(f.harmonics[1].cents - f.mono.cents));
                }
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "E2=%d -> F2=%d, max_1f_gap=%.2fc, max_2f_gap=%.2fc (was >80c before shiftReference!)",
                      sawE2 ? 1 : 0, sawF2 ? 1 : 0, maxRing1Gap, maxRing2Gap);
        check(sawE2 && sawF2 && maxRing1Gap <= 6.0 && maxRing2Gap <= 8.0,
              "7. Semitone-Boundary Strobe Ring Reference Sync (E2 -> F2, 0 Jump)", buf);
    }

    // =========================================================================
    // Test 8: Pure Stationary 60.0 Hz AC Mains Hum + Harmonics Rejection (MIC)
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const std::size_t N = static_cast<std::size_t>(2.0 * kSr);
        std::vector<float> pcm(N, 0.0f);
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double hum = 0.0080 * std::sin(2.0 * kPi * 60.0 * t) +
                               0.0045 * std::sin(2.0 * kPi * 120.0 * t + 0.4) +
                               0.0028 * std::sin(2.0 * kPi * 180.0 * t + 1.1) +
                               0.0016 * std::sin(2.0 * kPi * 240.0 * t + 2.0);
            pcm[n] = static_cast<float>(hum);
        }
        const auto frames = runSignal(cfg, pcm);
        int falseLocks = 0;
        for (const auto& f : frames) {
            if (f.mono.detection == Detection::tracked) ++falseLocks;
        }
        char buf[120];
        std::snprintf(buf, sizeof(buf), "false_mains_hum_locks=%d/%zu", falseLocks, frames.size());
        check(falseLocks == 0,
              "8. Stationary 60 Hz AC Mains Waveform & Overtone Comb Rejection (MIC)", buf);
    }

    // =========================================================================
    // Test 9: Deep-Bass B0 (30.87 Hz) & E1 (41.20 Hz) Late-Sustain +12c Peg Turn
    // =========================================================================
    {
        int bassPassed = 0;
        char detail[200] = {};
        std::string info;
        for (double f0 : {30.86771, 41.20344}) {
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.gateDbfs = -62.0;

            const std::size_t N = static_cast<std::size_t>(2.35 * kSr);
            std::vector<float> pcm(N, 0.0f);
            std::mt19937 rng(static_cast<unsigned>(f0 * 100));
            std::normal_distribution<double> norm(0.0, 1.0);
            std::array<double, 8> ph{};
            const std::array<double, 8> w = {0.10, 0.45, 0.70, 0.85, 0.65, 0.45, 0.30, 0.18};
            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                double s = norm(rng) * 0.00008;
                if (t >= 0.15) {
                    const double td = t - 0.15;
                    double c = 0.0;
                    if (t >= 1.30) c = 12.0 * std::clamp((t - 1.30) / 0.15, 0.0, 1.0);
                    const double fi = f0 * std::exp2(c / 1200.0);
                    for (std::size_t h = 0; h < 8; ++h) {
                        const double k = static_cast<double>(h + 1);
                        const double stiff = std::exp2((0.05 * (k * k - 1.0)) / 1200.0);
                        const double fk = fi * k * stiff;
                        const double resp = phoneMemsMicResponse(fk, 98.0);
                        ph[h] += 2.0 * kPi * fk / kSr;
                        s += 0.14 * w[h] * resp * std::exp(-td / 0.65) * std::sin(ph[h]);
                    }
                }
                pcm[n] = static_cast<float>(s);
            }
            const auto frames = runSignal(cfg, pcm);
            double preSum = 0.0, postSum = 0.0;
            int preN = 0, postN = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (f.mono.detection == Detection::tracked && std::abs(hzToCents(f.mono.targetHz, f0)) < 25.0) {
                    if (t >= 1.00 && t <= 1.25) { preSum += f.mono.cents; ++preN; }
                    if (t >= 1.85 && t <= 2.15) { postSum += f.mono.cents; ++postN; }
                }
            }
            const double shift = (preN > 0 && postN > 0) ? (postSum / postN - preSum / preN) : -99.0;
            if (preN >= 6 && postN >= 8 && std::abs(shift - 12.0) <= 0.75) ++bassPassed;
            char item[64];
            std::snprintf(item, sizeof(item), "%.1fHz(%+.2fc) ", f0, shift);
            info += item;
        }
        std::snprintf(detail, sizeof(detail), "passed=%d/2 | %s", bassPassed, info.c_str());
        check(bassPassed == 2,
              "9. Deep-Bass B0 (30.9 Hz) & E1 (41.2 Hz) Late-Sustain +12c Peg Turn (MIC)", detail);
    }

    std::printf("Low-Bass Sensitivity/Accuracy & Sustain Peg-Turn Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
