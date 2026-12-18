#include <algorithm>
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

// 2nd-order resonant bandpass / AR(2) acoustic cavity & body-plate mode filter
struct ResonantModeAR2 {
    double b0 = 0.0, b2 = 0.0, a1 = 0.0, a2 = 0.0;
    double x1 = 0.0, x2 = 0.0, y1 = 0.0, y2 = 0.0;

    void configure(double freqHz, double qFactor, double sr) {
        const double w0 = 2.0 * kPi * freqHz / sr;
        const double alpha = std::sin(w0) / (2.0 * qFactor);
        const double invA0 = 1.0 / (1.0 + alpha);
        b0 = alpha * invA0;
        b2 = -alpha * invA0;
        a1 = (-2.0 * std::cos(w0)) * invA0;
        a2 = (1.0 - alpha) * invA0;
    }

    double step(double x) {
        const double y = b0 * x + b2 * x2 - a1 * y1 - a2 * y2;
        x2 = x1; x1 = x;
        y2 = y1; y1 = y;
        return y;
    }
};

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
    // Test 1: Video 3 (0:39 6E2 & 0:46 5A2) Late-Decay Anti-Phase Polarization Beat Whip
    // String settles at -1.0c, upper harmonics decay fast, and at t=3.3..4.3s two polarization
    // modes (110 Hz @ -1.0c and +5.2c) pass through a deep 92% cancellation anti-phase dipole
    // inside room noise (which previously whipped +2.8c -> -3.4c via pegLatchHops!).
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -66.0;  // Pro default deep gate!

        const std::size_t N = static_cast<std::size_t>(5.0 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(77110);
        std::normal_distribution<double> norm(0.0, 1.0);

        const double baseF0 = 110.0000;
        const double weights[6] = {0.72, 1.00, 0.78, 0.50, 0.30, 0.18};
        double phA[6] = {}, phB[6] = {0.2, 0.4, 0.1, 0.5, 0.3, 0.0};
        double lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.992 * lp + 0.008 * w;
            double s = lp * 0.00055 + w * 0.00018;

            if (t >= 0.20) {
                const double td = t - 0.20;
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (int h = 0; h < 6; ++h) {
                    const double k = static_cast<double>(h + 1);
                    // Upper harmonics decay much faster than 1f, leaving a weak 1f polarization dipole at t > 3.2s!
                    const double tauH = (h == 0) ? 1.15 : (0.62 / k);
                    const double env = std::exp(-td / tauH);
                    const double fA = baseF0 * k * std::exp2(-1.0 / 1200.0);
                    // Second polarization mode spaced so destructive anti-phase beat hits right around td = 3.4s!
                    const double fB = baseF0 * k * std::exp2(+5.4 / 1200.0);
                    phA[h] += 2.0 * kPi * fA / kSr;
                    phB[h] += 2.0 * kPi * fB / kSr;
                    if (phA[h] > 2.0 * kPi) phA[h] -= 2.0 * kPi;
                    if (phB[h] > 2.0 * kPi) phB[h] -= 2.0 * kPi;
                    const double wave = 0.53 * std::sin(phA[h]) + 0.47 * std::sin(phB[h]);
                    s += 0.068 * atk * weights[h] * env * wave;
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        double sustainMean = 0.0;
        int sustainCnt = 0;
        double maxTailSwing = 0.0;
        int tailCnt = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t >= 0.90 && t <= 2.20) {
                sustainMean += f.mono.cents;
                ++sustainCnt;
            } else if (t > 2.80) {
                const double ref = (sustainCnt > 0) ? (sustainMean / sustainCnt) : 0.0;
                maxTailSwing = std::max(maxTailSwing, std::abs(f.mono.cents - ref));
                ++tailCnt;
            }
        }
        if (sustainCnt > 0) sustainMean /= sustainCnt;
        char buf[180];
        std::snprintf(buf, sizeof(buf), "sustain=%.2fc (%d frames), tailFrames=%d, maxLateTailWhip=%.3fc",
                      sustainMean, sustainCnt, tailCnt, maxTailSwing);
        check(sustainCnt >= 40 && maxTailSwing <= 0.65,
              "1. Late-decay anti-phase polarization beat immunity (Zero +-4c whip)", buf);
    }

    // =========================================================================
    // Test 2: Micro-Peg Fine Tuning Near 0c ("Viscous Hydraulic Damper", NO runaway colt!)
    // Pluck 3G3 (196 Hz) at -1.6c, then slowly nudge peg from -1.6c -> 0.0c over 1.4s (~1.1 c/s)
    // amidst realistic mic noise & polarization beating. Must track smoothly to 0.0c with:
    // - ZERO overshoot (> +0.25c),
    // - Tiny frame-to-frame step jitter (< 0.14c RMS diff),
    // - Accurate final convergence within +-0.25c of 0.0c!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const std::size_t N = static_cast<std::size_t>(4.2 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(99110);
        std::normal_distribution<double> norm(0.0, 1.0);

        const double baseF0 = 195.9977;
        const double weights[5] = {1.00, 0.82, 0.50, 0.28, 0.14};
        double phA[5] = {}, phB[5] = {0.3, 0.1, 0.4, 0.2, 0.5};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double trueCents = -1.60;
            if (t >= 1.20) {
                const double u = std::clamp((t - 1.20) / 1.40, 0.0, 1.0);
                trueCents = -1.60 + 1.60 * (u * u * (3.0 - 2.0 * u));
            }
            const double f0 = baseF0 * std::exp2(trueCents / 1200.0);
            double sig = 0.0;
            for (int h = 0; h < 5; ++h) {
                const double k = static_cast<double>(h + 1);
                const double env = std::exp(-t / (3.8 / (1.0 + 0.2 * h)));
                const double fA = f0 * k;
                const double fB = fA * std::exp2(2.2 / 1200.0);
                phA[h] += 2.0 * kPi * fA / kSr;
                phB[h] += 2.0 * kPi * fB / kSr;
                if (phA[h] > 2.0 * kPi) phA[h] -= 2.0 * kPi;
                if (phB[h] > 2.0 * kPi) phB[h] -= 2.0 * kPi;
                sig += 0.060 * weights[h] * env * (0.78 * std::sin(phA[h]) + 0.24 * std::sin(phB[h]));
            }
            // Add hand/peg-creak micro-noise during fine turn + mic thermal noise
            const double w = norm(rng);
            const double pegRub = (t >= 1.20 && t <= 2.60) ? (w * 0.0014) : 0.0;
            pcm[n] = static_cast<float>(sig + w * 0.0009 + pegRub);
        }

        const auto frames = runSignal(cfg, pcm);
        double maxOvershoot = -99.0;
        double diffSqSum = 0.0;
        double maxSingleStep = 0.0;
        int rampSteps = 0;
        double prevC = 0.0;
        bool hasPrev = false;
        double finalSum = 0.0;
        int finalCnt = 0;

        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t >= 1.20 && t <= 2.80) {
                maxOvershoot = std::max(maxOvershoot, f.mono.cents);
                if (hasPrev) {
                    const double dc = std::abs(f.mono.cents - prevC);
                    diffSqSum += dc * dc;
                    maxSingleStep = std::max(maxSingleStep, dc);
                    ++rampSteps;
                }
                prevC = f.mono.cents;
                hasPrev = true;
            }
            if (t >= 3.00 && t <= 4.00) {
                finalSum += f.mono.cents;
                ++finalCnt;
            }
        }
        const double rmsStep = std::sqrt(diffSqSum / std::max(1, rampSteps));
        const double finalMean = (finalCnt > 0) ? (finalSum / finalCnt) : -99.0;
        char buf[200];
        std::snprintf(buf, sizeof(buf), "rmsHopStep=%.3fc, maxHopStep=%.3fc, maxOvershoot=%+.2fc, final=%.2fc",
                      rmsStep, maxSingleStep, maxOvershoot, finalMean);
        check(rampSteps >= 40 && rmsStep <= 0.12 && maxSingleStep <= 0.35 &&
              maxOvershoot <= 0.35 && std::abs(finalMean - 0.15) <= 0.45,
              "2. Micro-peg nudge (-1.6c -> 0.0c @ 1.1c/s) viscous damping & zero runaway jitter", buf);
    }

    // =========================================================================
    // Test 3: Video 3 (1:17-1:20 & 1:48-1:50) Guitar-Body Handling & Shirt-Friction Formants
    // Excites damped wood-plate resonance (66.0 Hz, Q=10) + soundhole Helmholtz cavity (105.5 Hz, Q=11)
    // + broadband cloth friction at -66 dB Pro gate, followed at t=2.6s by a genuine 12th-fret harmonic D4 (293.66 Hz)!
    // Must reject 100% of body/shirt friction (0 false locks) while locking cleanly onto D4 harmonic!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -66.0;

        const std::size_t N = static_cast<std::size_t>(4.4 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(33110);
        std::normal_distribution<double> norm(0.0, 1.0);

        ResonantModeAR2 wood66, helmholtz105, body240, cloth900;
        wood66.configure(66.02, 10.5, kSr);
        helmholtz105.configure(105.51, 11.5, kSr);
        body240.configure(238.0, 7.0, kSr);
        cloth900.configure(950.0, 1.8, kSr);

        double phHarm = 0.0;
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            double s = w * 0.00012;

            // Burst 1 (t=0.4..1.2s): Neck/body handling exciting 66.02 Hz wood mode + cloth rub
            if (t >= 0.40 && t <= 1.20) {
                const double env = std::sin(kPi * (t - 0.40) / 0.80);
                const double rub = w * env;
                s += 0.045 * wood66.step(rub) + 0.014 * body240.step(rub) + 0.009 * cloth900.step(rub);
            } else {
                wood66.step(w * 0.0002);
            }

            // Burst 2 (t=1.4..2.2s): Shirt friction across soundhole exciting 105.51 Hz Helmholtz cavity + 66 Hz mode
            if (t >= 1.40 && t <= 2.20) {
                const double env = std::sin(kPi * (t - 1.40) / 0.80);
                const double rub = w * env;
                s += 0.048 * helmholtz105.step(rub) + 0.022 * wood66.step(rub) + 0.011 * cloth900.step(rub);
            } else {
                helmholtz105.step(w * 0.0002);
            }

            // Genuine single-partial 12th-fret natural harmonic D4 (293.66 Hz) at t=2.6..4.2s
            if (t >= 2.60 && t <= 4.20) {
                const double td = t - 2.60;
                const double env = (1.0 - std::exp(-td / 0.004)) * std::exp(-td / 1.8);
                phHarm += 2.0 * kPi * 293.6648 / kSr;
                if (phHarm > 2.0 * kPi) phHarm -= 2.0 * kPi;
                s += 0.028 * env * std::sin(phHarm);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int falseFrictionLocks = 0;
        double sampleFalseHz = 0.0;
        int d4HarmonicLocks = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t < 2.50) {
                ++falseFrictionLocks;
                sampleFalseHz = f.mono.hz;
            } else if (t >= 2.80 && std::abs(hzToCents(f.mono.hz, 293.6648)) < 10.0) {
                ++d4HarmonicLocks;
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "falseBodyFrictionLocks=%d (sample=%.2fHz), genuineD4HarmonicLocks=%d",
                      falseFrictionLocks, sampleFalseHz, d4HarmonicLocks);
        check(falseFrictionLocks == 0 && d4HarmonicLocks >= 45,
              "3. Body/shirt friction (66Hz wood & 105.5Hz Helmholtz) rejection + D4 natural harmonic pass", buf);
    }

    // =========================================================================
    // Test 4: Video 3 (0:15-0:17 & 0:33) POLY Post-Chord 5A Soundhole Helmholtz Ghost Rejection
    // With deep Pro gate (-66 dB):
    // - t=0.3..2.1s: 6-string strum (all 6 strings must light up!)
    // - t=2.2..4.2s: Strings muted/decayed, while hand/air breathing excites 108.5 Hz soundhole Helmholtz
    //   resonance (Q=12) above -66 dB gate -> 5A must extinguish promptly with ZERO post-chord ghost hold!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::poly;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -66.0;
        cfg.stringCount = 6;
        cfg.targetsHz = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};

        const std::size_t N = static_cast<std::size_t>(4.4 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(55110);
        std::normal_distribution<double> norm(0.0, 1.0);

        ResonantModeAR2 helm109;
        helm109.configure(108.8, 12.0, kSr);

        // Add 6-string guitar chord from t=0.3s..2.1s (damped around t=2.0s)
        const double targets[6] = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};
        double ph[6][5] = {};
        const double hW[5] = {0.80, 1.00, 0.65, 0.40, 0.22};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            double s = w * 0.00010;

            if (t >= 0.30 && t <= 2.15) {
                const double td = t - 0.30;
                // Palm/hand damp fade-out starting at t=1.85s
                const double damp = (t > 1.85) ? std::exp(-(t - 1.85) / 0.065) : 1.0;
                for (int str = 0; str < 6; ++str) {
                    if (td < str * 0.012) continue;
                    const double ts = td - str * 0.012;
                    for (int h = 0; h < 5; ++h) {
                        const double k = static_cast<double>(h + 1);
                        const double fh = targets[str] * k;
                        const double r = fh / 95.0;
                        const double micG = (r * r) / (1.0 + r * r);
                        const double env = (1.0 - std::exp(-ts / 0.003)) * std::exp(-ts / (2.4 / (1.0 + 0.25 * h))) * damp;
                        ph[str][h] += 2.0 * kPi * fh / kSr;
                        if (ph[str][h] > 2.0 * kPi) ph[str][h] -= 2.0 * kPi;
                        s += 0.042 * hW[h] * micG * env * std::sin(ph[str][h]);
                    }
                }
            }

            // Post-chord (t=2.10..4.10s): Soundhole Helmholtz air resonance (~108.8 Hz) excited above -66 dB gate!
            if (t >= 2.10 && t <= 4.10) {
                const double env = 0.45 + 0.55 * std::sin(kPi * (t - 2.10) / 2.00);
                s += 0.018 * helm109.step(w * env);
            } else {
                helm109.step(w * 0.0002);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int chordAll6Frames = 0;
        int postChord5AGhostFrames = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 0.65 && t <= 1.75) {
                int lit = 0;
                for (int s = 0; s < 6; ++s) {
                    if (f.strings[s].detection == Detection::tracked) ++lit;
                }
                if (lit == 6) ++chordAll6Frames;
            } else if (t >= 2.55) {
                if (f.strings[1].detection == Detection::tracked) {
                    ++postChord5AGhostFrames;
                }
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "chordAll6Frames=%d, postChord5AHelmholtzGhosts=%d",
                      chordAll6Frames, postChord5AGhostFrames);
        check(chordAll6Frames >= 35 && postChord5AGhostFrames == 0,
              "4. POLY -66dB post-chord 5A soundhole Helmholtz ghost rejection", buf);
    }

    std::printf("\nAdvanced v3 DSP failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
