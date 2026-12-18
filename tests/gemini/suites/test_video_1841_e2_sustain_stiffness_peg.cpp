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
    // Test 1: Video 8 (1000031841.mp4 0:03-0:19) Ultra-Bright Bridgeward 6E2 Plucks
    // - 1f (82.36 Hz) = -84 dB (buried in noise)
    // - 2f..9f at -58..-51 dB with fast upper-partial decay
    // - 21f (1742.05 Hz = A6 -17.7c!) explodes at -33 dB (+22 dB louder than 2f..9f!)
    // Must lock E2 on 6/6 plucks with ZERO A6 (1760 Hz) flashes and ZERO missed plucks!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        struct PSpec { int k; double db; double tau; };
        const PSpec kBright21f[] = {
            {1, -84.0, 1.50}, {2, -57.0, 1.45}, {3, -52.5, 1.55}, {4, -61.0, 0.70},
            {6, -56.0, 0.36}, {7, -55.0, 0.32}, {8, -51.5, 0.28}, {9, -51.0, 0.25},
            {12, -54.0, 0.20}, {18, -46.0, 0.16}, {21, -33.0, 0.19} // 21f = 1742 Hz (A6)!
        };

        const std::size_t N = kSr * 15;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184101);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        for (std::size_t n = 0; n < N; ++n) {
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            pcm[n] = static_cast<float>(lp * 0.00030 + w * 0.00010);
        }

        const double f0 = 82.364; // -0.9c true E2
        for (int p = 0; p < 6; ++p) {
            const std::size_t s0 = static_cast<std::size_t>((0.50 + p * 2.35) * kSr);
            std::array<double, 16> ph{};
            for (std::size_t i = 0; i < 11; ++i) ph[i] = 0.41 * static_cast<double>(i + p);
            for (std::size_t kN = 0; kN < static_cast<std::size_t>(2.05 * kSr) && (s0 + kN) < N; ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0020);
                const double glide = std::exp2((10.0 * std::exp(-td / 0.11)) / 1200.0);
                double sig = 0.0;
                for (std::size_t i = 0; i < 11; ++i) {
                    const int k = kBright21f[i].k;
                    const double amp = std::pow(10.0, (kBright21f[i].db + 21.0) / 20.0);
                    const double stiff = std::sqrt(1.0 + 0.000095 * std::max(0, k * k - 1));
                    const double fk = f0 * static_cast<double>(k) * stiff * glide;
                    ph[i] += 2.0 * kPi * fk / kSr;
                    sig += atk * amp * std::exp(-td / kBright21f[i].tau) * std::sin(ph[i]);
                }
                pcm[s0 + kN] += static_cast<float>(sig);
            }
        }

        const auto frames = runSignal(cfg, pcm);
        int plucksLocked = 0;
        int a6Flashes = 0, overtoneFlashes = 0;
        int minPluckFrames = 999;
        for (int p = 0; p < 6; ++p) {
            const double t0 = 0.50 + p * 2.35;
            int e2Cnt = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t < t0 || t > t0 + 2.15) continue;
                if (f.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++e2Cnt;
                else if (std::abs(hzToCents(f.mono.targetHz, 1760.00)) < 45.0) ++a6Flashes;
                else ++overtoneFlashes;
            }
            minPluckFrames = std::min(minPluckFrames, e2Cnt);
            if (e2Cnt >= 55) ++plucksLocked;
        }
        char buf[220];
        std::snprintf(buf, sizeof(buf), "E2_plucks=%d/6 (minFrames=%d ~ %.2fs), A6_21f_flashes=%d, other_overtones=%d",
                      plucksLocked, minPluckFrames, minPluckFrames / 42.0, a6Flashes, overtoneFlashes);
        check(plucksLocked == 6 && a6Flashes == 0 && overtoneFlashes == 0,
              "[SYNTH] 1. Video 8 (0:03-0:19) Bridgeward 6E2 with +24dB 21f (A6 1742Hz) spike (6/6 locked, 0 A6)", buf);
    }

    // =========================================================================
    // Test 2: Video 8 (1:30 "No sustain to wind peg") Single-Partial 3f Tail Sustain Coasting
    // - 1f (-84 dB) invisible; 4f..16f vanish completely by t_d = 0.45s (tau = 0.16s);
    // - 2f fades by t_d = 0.65s (tau = 0.28s); ONLY 3f (247.1 Hz) rings on with tau = 1.15s!
    // - Must hold unbroken 1-segment E2 sustain for >= 2.50 seconds, then release cleanly to missing!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 6;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184102);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        const double f0 = 82.375;
        std::array<double, 12> ph{};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double s = lp * 0.00024 + w * 0.00009;
            if (t >= 0.30 && t <= 4.30) {
                const double td = t - 0.30;
                const double atk = 1.0 - std::exp(-td / 0.0025);
                for (int h = 1; h < 12; ++h) { // Skip h=0 (1f completely missing!)
                    const int k = h + 1;
                    double baseAmp = 0.009;
                    double tau = 0.15;
                    if (k == 2) { baseAmp = 0.0075; tau = 0.30; }       // 2f dies by ~0.7s!
                    else if (k == 3) { baseAmp = 0.0160; tau = 1.10; }  // ONLY 3f rings out for 3.0s!
                    else { baseAmp = 0.014 / std::sqrt(k); tau = 0.16 / (1.0 + 0.08 * (k - 4)); }
                    const double stiff = std::exp2((0.11 * (k * k - 1)) / 1200.0);
                    ph[h] += 2.0 * kPi * (f0 * k * stiff) / kSr;
                    s += atk * baseAmp * std::exp(-td / tau) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int e2Frames = 0, wrongFrames = 0, segs = 0;
        bool wasTr = false;
        double firstLockT = -1.0, lastLockT = -1.0;
        int postSilenceTracked = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            const bool tr = (f.mono.detection == Detection::tracked);
            if (tr && !wasTr) ++segs;
            wasTr = tr;
            if (!tr) continue;
            if (t >= 5.0) ++postSilenceTracked;
            if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                ++e2Frames;
                if (firstLockT < 0.0) firstLockT = t;
                lastLockT = t;
            } else {
                ++wrongFrames;
            }
        }
        const double sustainSec = (firstLockT > 0.0 && lastLockT > firstLockT) ? (lastLockT - firstLockT) : 0.0;
        char buf[220];
        std::snprintf(buf, sizeof(buf), "sustain=%.2fs (%d frames, segs=%d), wrong=%d, postSilenceHang=%d",
                      sustainSec, e2Frames, segs, wrongFrames, postSilenceTracked);
        check(sustainSec >= 2.40 && segs == 1 && wrongFrames == 0 && postSilenceTracked == 0,
              "[SYNTH] 2. Video 8 (1:30) 2.5s+ Sustain Coasting on lone surviving 3f partial + clean silence release", buf);
    }

    // =========================================================================
    // Test 3: Video 8 (1:05-1:50) Live Multi-Semitone Peg Winding on Ringing 6E2
    //         Single pluck at E2 (82.41 Hz) -> wait 0.55s -> wind down to C#2 (70.0 Hz)
    //         and back up to E2 (82.41 Hz, 0.0c) while upper harmonics have already faded!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = static_cast<std::size_t>(4.4 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::array<double, 10> ph{};
        const double fE2 = 82.4069;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            if (t < 0.25) continue;
            const double td = t - 0.25;
            // Smooth peg detour: 0c (0..0.55s) -> -280c C#2 (at td=1.75s) -> 0.0c E2 (at td=3.05..3.9s)
            double detuneC = 0.0;
            if (td >= 0.55 && td < 1.75) {
                const double u = (td - 0.55) / 1.20;
                detuneC = -280.0 * (u * u * (3.0 - 2.0 * u));
            } else if (td >= 1.75 && td < 3.05) {
                const double u = (td - 1.75) / 1.30;
                detuneC = -280.0 * (1.0 - (u * u * (3.0 - 2.0 * u)));
            }
            const double fInst = fE2 * std::exp2(detuneC / 1200.0);
            const double atk = 1.0 - std::exp(-td / 0.0025);
            double s = 0.0;
            for (int h = 1; h < 10; ++h) { // 1f missing (-84 dB phone mic!)
                const int k = h + 1;
                const double tau = (k <= 3) ? 2.60 : 0.22; // After 0.6s only 2f & 3f survive during peg wind!
                const double amp = (k == 2) ? 0.015 : ((k == 3) ? 0.020 : (0.014 / std::sqrt(k)));
                const double stiff = std::exp2((0.10 * (k * k - 1)) / 1200.0);
                ph[h] += 2.0 * kPi * (fInst * k * stiff) / kSr;
                s += atk * amp * std::exp(-td / tau) * std::sin(ph[h]);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        bool sawEb2 = false, sawD2 = false, sawCs2 = false;
        int midDropouts = 0;
        bool started = false;
        double finalE2Cents = 99.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t < 0.45 || t > 4.05) continue;
            if (f.mono.detection == Detection::tracked) {
                started = true;
                if (std::abs(hzToCents(f.mono.targetHz, 77.7817)) < 25.0) sawEb2 = true;
                if (std::abs(hzToCents(f.mono.targetHz, 73.4162)) < 25.0) sawD2 = true;
                if (std::abs(hzToCents(f.mono.targetHz, 69.2957)) < 25.0) sawCs2 = true;
                if (t >= 3.60 && std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                    finalE2Cents = f.mono.cents;
                }
            } else if (started) {
                ++midDropouts;
            }
        }
        char buf[220];
        std::snprintf(buf, sizeof(buf), "visited(Eb2=%d,D2=%d,C#2=%d), midWindDropouts=%d, settledReturnE2=%+.2fc",
                      sawEb2 ? 1 : 0, sawD2 ? 1 : 0, sawCs2 ? 1 : 0, midDropouts, finalE2Cents);
        check(sawEb2 && sawD2 && sawCs2 && midDropouts == 0 && std::abs(finalE2Cents) <= 1.10,
              "[SYNTH] 3. Video 8 Live Peg Wind on Single Pluck (E2 -> Eb2 -> D2 -> C#2 -> E2 on 2f+3f tail)", buf);
    }

    // =========================================================================
    // Test 4: Video 8 (0:21 -0.9c vs 0:45-0:53 +10..+12c) Pluck-Strength Cent Invariance
    // - True resting string pitch = -0.90c (82.364 Hz), wound stiffness alpha_B = 0.125
    //   (so 8f is +7.9c, 10f is +12.4c, 12f is +17.9c, 14f is +24.4c!)
    // - Gentle pluck (2f..5f dominant, +1.8c stretch) vs Hard pluck (7f..14f dominant + +15.0c stretch!)
    // - Both must converge to -0.90c within +-1.1c with <= 1.1c discrepancy between Gentle and Hard!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        auto synthPluck = [&](bool hardPluck) {
            const std::size_t N = static_cast<std::size_t>(3.2 * kSr);
            std::vector<float> pcm(N, 0.0f);
            std::array<double, 15> ph{};
            const double trueF1 = 82.4069 * std::exp2(-0.90 / 1200.0);
            const double alphaB = 0.125;
            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                if (t < 0.25) continue;
                const double td = t - 0.25;
                const double stretchC = (hardPluck ? 15.0 : 1.8) * std::exp(-td / 0.20);
                const double atk = 1.0 - std::exp(-td / 0.002);
                double s = 0.0;
                for (int h = 1; h < 14; ++h) { // 1f missing on phone mic!
                    const int k = h + 1;
                    double amp = 0.0;
                    double tau = 1.2;
                    if (!hardPluck) {
                        amp = (k <= 5) ? (0.018 / std::pow(k - 1.0, 0.45)) : (0.002 / k);
                        tau = 1.4 / (1.0 + 0.15 * (k - 2));
                    } else {
                        // Hard pluck: 7f..14f carry 10x power on attack while 2f/3f are smaller!
                        amp = (k <= 4) ? 0.011 : ((k >= 7) ? 0.032 : 0.014);
                        tau = (k <= 3) ? 1.45 : (0.36 / (1.0 + 0.10 * (k - 4)));
                    }
                    const double fk = trueF1 * k * std::exp2((alphaB * (k * k - 1.0) + stretchC) / 1200.0);
                    ph[h] += 2.0 * kPi * fk / kSr;
                    s += atk * amp * std::exp(-td / tau) * std::sin(ph[h]);
                }
                pcm[n] = static_cast<float>(s);
            }
            return runSignal(cfg, pcm);
        };

        const auto gentleFrames = synthPluck(false);
        const auto hardFrames   = synthPluck(true);

        auto measureSettled = [](const std::vector<Frame>& fr, double t0, double t1) {
            double sum = 0.0;
            int cnt = 0;
            for (const auto& f : fr) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= t0 && t <= t1 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                    sum += f.mono.cents;
                    ++cnt;
                }
            }
            return (cnt > 0) ? (sum / cnt) : 99.0;
        };

        const double gentleEarly = measureSettled(gentleFrames, 0.55, 0.85);
        const double hardEarly   = measureSettled(hardFrames,   0.65, 0.95);
        const double gentleTail  = measureSettled(gentleFrames, 1.15, 2.30);
        const double hardTail    = measureSettled(hardFrames,   1.15, 2.30);
        const double diffTail    = std::abs(hardTail - gentleTail);

        char buf[240];
        std::snprintf(buf, sizeof(buf),
                      "true=-0.90c | gentle(early=%+.2fc, settled=%+.2fc) vs hard(early=%+.2fc, settled=%+.2fc) | diff=%.2fc",
                      gentleEarly, gentleTail, hardEarly, hardTail, diffTail);
        check(std::abs(gentleTail - (-0.90)) <= 1.10 && std::abs(hardTail - (-0.90)) <= 1.10 &&
              diffTail <= 1.10 && hardEarly <= 3.50,
              "[SYNTH] 4. Video 8 Gentle vs Hard Pluck Stiffness & Tension-Stretch Invariance", buf);
    }

    // =========================================================================
    // Test 5: Unmuted Upper-Harmonic String Switch During Single-Partial 3f Coasting
    //         6E2 coasting on lone 3f (246.94 Hz) -> user plucks 2B3 (246.94 Hz = 3*6E2)!
    //         Must detect partial surge / onset and switch cleanly from E2 to B3!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = static_cast<std::size_t>(4.0 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::array<double, 8> phE{};
        const double fE2 = 82.4069;
        const double fB3 = 246.9417;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0;
            if (t >= 0.25) {
                const double td = t - 0.25;
                for (int h = 1; h < 8; ++h) {
                    const int k = h + 1;
                    const double tau = (k == 3) ? 1.40 : 0.22;
                    const double amp = (k == 3) ? 0.015 : (0.012 / std::sqrt(k));
                    phE[h] += 2.0 * kPi * (fE2 * k) / kSr;
                    s += amp * std::exp(-td / tau) * std::sin(phE[h]);
                }
            }
            // At t = 2.00s (while 6E2 is coasting purely on 3f = 247.2 Hz!), pluck 2B3!
            if (t >= 2.00) {
                const double td = t - 2.00;
                const double atk = 1.0 - std::exp(-td / 0.002);
                s += atk * 0.026 * std::exp(-td / 1.3) * std::sin(2.0 * kPi * fB3 * t)
                   + atk * 0.018 * std::exp(-td / 1.0) * std::sin(2.0 * kPi * (2.0 * fB3) * t)
                   + atk * 0.010 * std::exp(-td / 0.8) * std::sin(2.0 * kPi * (3.0 * fB3) * t);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int e2CoastFrames = 0, b3Frames = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t >= 1.10 && t <= 1.95 && std::abs(hzToCents(f.mono.targetHz, fE2)) < 25.0) ++e2CoastFrames;
            if (t >= 2.25 && std::abs(hzToCents(f.mono.targetHz, fB3)) < 25.0) ++b3Frames;
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "E2_coast_before_2s=%d, B3_switched_after_2s=%d", e2CoastFrames, b3Frames);
        check(e2CoastFrames >= 30 && b3Frames >= 55,
              "5. Clean switch from 3f-coasting 6E2 -> newly plucked 2B3 (3*6E2)", buf);
    }

    // =========================================================================
    // Test 6: Expressive Vocal Portamento & Vibrato ("Vocals are an instrument too!")
    //         Continuous glottal pulse series sliding A2 (110 Hz) -> C#3 -> E3 (164.81 Hz)
    //         with dynamic crescendo and 5.6 Hz +-28c vocal vibrato on E3!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = static_cast<std::size_t>(3.8 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::array<double, 8> ph{};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            if (t < 0.20 || t > 3.55) continue;
            const double td = t - 0.20;
            // Slide +700 cents (A2 110 Hz -> E3 164.8138 Hz) over td = 0.50..1.50s, then vibrato on E3
            double semiCents = 0.0;
            if (td >= 0.50 && td < 1.50) {
                const double u = (td - 0.50) / 1.00;
                semiCents = 700.0 * (u * u * (3.0 - 2.0 * u));
            } else if (td >= 1.50) {
                const double vib = 26.0 * std::sin(2.0 * kPi * 5.6 * (td - 1.50));
                semiCents = 700.0 + vib;
            }
            const double fInst = 110.0000 * std::exp2(semiCents / 1200.0);
            const double swell = (0.022 + 0.016 * std::sin(kPi * std::min(1.0, td / 2.8))) *
                                 (1.0 - std::exp(-td / 0.025));
            double s = 0.0;
            for (int h = 0; h < 8; ++h) {
                const double k = h + 1.0;
                const double fk = fInst * k;
                // Vocal formant peak around 550 Hz
                const double formant = 0.35 + 1.15 * std::exp(-std::pow((fk - 550.0) / 260.0, 2.0));
                ph[h] += 2.0 * kPi * fk / kSr;
                s += swell * (formant / std::pow(k, 0.65)) * std::sin(ph[h]);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        bool sawA2 = false, sawC3orCs3 = false, sawE3 = false;
        int vocalDropouts = 0;
        bool started = false;
        double e3CentsSum = 0.0;
        int e3Cnt = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t < 0.45 || t > 3.40) continue;
            if (f.mono.detection == Detection::tracked) {
                started = true;
                if (std::abs(hzToCents(f.mono.targetHz, 110.0000)) < 25.0) sawA2 = true;
                if (std::abs(hzToCents(f.mono.targetHz, 130.8128)) < 60.0) sawC3orCs3 = true;
                if (t >= 2.00 && std::abs(hzToCents(f.mono.targetHz, 164.8138)) < 25.0) {
                    sawE3 = true;
                    e3CentsSum += f.mono.cents;
                    ++e3Cnt;
                }
            } else if (started) {
                ++vocalDropouts;
            }
        }
        const double meanVibCents = (e3Cnt > 0) ? (e3CentsSum / e3Cnt) : 99.0;
        char buf[220];
        std::snprintf(buf, sizeof(buf), "glide(A2=%d -> C/C#3=%d -> E3=%d), dropouts=%d, E3_vibratoMean=%+.2fc (%d frames)",
                      sawA2 ? 1 : 0, sawC3orCs3 ? 1 : 0, sawE3 ? 1 : 0, vocalDropouts, meanVibCents, e3Cnt);
        check(sawA2 && sawC3orCs3 && sawE3 && vocalDropouts == 0 && e3Cnt >= 45 && std::abs(meanVibCents) <= 2.20,
              "6. Vocal Portamento & Vibrato (A2 -> E3 continuous glide + +-26c vibrato, 0 dropouts)", buf);
    }

    std::printf("\nVideo 8 (1000031841.mp4) E2 Sustain, Stiffness, Peg-Wind & Vocal Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
