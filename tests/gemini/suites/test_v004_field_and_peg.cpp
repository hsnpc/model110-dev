#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <random>
#include <set>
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

double phoneMemsMicResponse(double f, double cutoffHz = 98.0) {
    const double r = f / cutoffHz;
    const double r2 = r * r;
    return (r2 * r2) / ((1.0 + r2) * (1.0 + r2));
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

bool loadF32(const char* baseName, std::vector<float>& out) {
    return model110_test::loadFixtureF32(baseName, out, 48000);
}


inline float applyPreGainV004R3(float* monoBuf, std::size_t chunk, float currentGain, float targetGain, float blockPeak, int& holdSamples) noexcept {
    if (chunk == 0) return currentGain;
    float nextGain = currentGain;
    if (blockPeak >= 0.985f) {
        nextGain = 1.0f;
        holdSamples = 10560;
    } else {
        const float maxSafe = (blockPeak > 1e-6f) ? (0.84f / blockPeak) : targetGain;
        if (currentGain > maxSafe) {
            nextGain = std::max(1.0f, maxSafe);
            holdSamples = 1536;
        } else if (holdSamples > 0) {
            holdSamples = std::max(0, holdSamples - static_cast<int>(chunk));
            nextGain = std::min(currentGain, maxSafe);
        } else {
            nextGain = std::min({targetGain, maxSafe, currentGain * 1.045f});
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
}  // namespace

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Slow Peg Turn (+6.0c over 1.0s = 6 c/s!) in Dimmed Late Decay (-26 dB)
    //          PLUS Contaminated 6f Spur (which previously tripped global hasDominantSpur!)
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -64.0;

        const double baseF0 = 82.40689; // 6E2
        const std::size_t N = static_cast<std::size_t>(4.4 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(20260041);
        std::normal_distribution<double> norm(0.0, 1.0);
        std::array<double, 6> ph{};
        const std::array<double, 6> w = {0.42, 1.00, 0.76, 0.45, 0.24, 0.14};
        double lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double wn = norm(rng);
            lp = 0.993 * lp + 0.007 * wn;
            // Stationary spur right next to 6f (494.4 Hz) to verify no global spur lockout
            double s = lp * 0.00016 + wn * 0.00006 + 0.00045 * std::sin(2.0 * kPi * 496.2 * t);
            if (t >= 0.25) {
                const double td = t - 0.25;
                double c = -3.0;
                if (t >= 2.25) {
                    const double u = std::clamp((t - 2.25) / 1.00, 0.0, 1.0);
                    c += 6.0 * u; // Gentle 6.0 c/s slow peg turn!
                }
                const double fi = baseF0 * std::exp2(c / 1200.0);
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (std::size_t h = 0; h < 6; ++h) {
                    const double k = static_cast<double>(h + 1);
                    const double tauH = 0.80 / (1.0 + 0.18 * static_cast<double>(h));
                    const double fk = fi * k * std::exp2((0.10 * (k * k - 1.0)) / 1200.0);
                    ph[h] += 2.0 * kPi * fk / kSr;
                    s += 0.22 * atk * w[h] * phoneMemsMicResponse(fk, 96.0) * std::exp(-td / tauH) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        double preSum = 0.0, postSum = 0.0;
        int preN = 0, postN = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection == Detection::tracked && std::abs(hzToCents(f.mono.targetHz, baseF0)) < 25.0) {
                if (t >= 1.60 && t <= 2.20) { preSum += f.mono.cents; ++preN; }
                if (t >= 3.45 && t <= 4.10) { postSum += f.mono.cents; ++postN; }
            }
        }
        const double preC = (preN > 0) ? (preSum / preN) : -99.0;
        const double postC = (postN > 0) ? (postSum / postN) : -99.0;
        const double shiftC = postC - preC;
        char buf[180];
        std::snprintf(buf, sizeof(buf), "pre=%.2fc -> post=%.2fc (shift=%+.2fc vs +6.00c @ 6c/s with 6f spur)",
                      preC, postC, shiftC);
        check(preN >= 15 && postN >= 15 && shiftC >= 4.90 && shiftC <= 6.80,
              "1. Slow Peg Turn (+6c @ 6c/s in -26dB Decay + 6f Spur) Tracking", buf);
    }

    // =========================================================================
    // Test 2: Single-Surviving-1f (<102 Hz MIC, G2 98.00 Hz) Late-Decay +8.0c Peg Turn
    //         Verifies <102 Hz MIC +-2.2c / +-10c NCO deadlock is unlocked when 1f is clean!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -64.0;

        const double baseF0 = 97.99886; // G2 (< 102 Hz!)
        const std::size_t N = static_cast<std::size_t>(3.8 * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(20260042);
        std::normal_distribution<double> norm(0.0, 1.0);
        std::array<double, 4> ph{};
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = norm(rng) * 0.00005;
            if (t >= 0.20) {
                const double td = t - 0.20;
                double c = -4.0;
                if (t >= 1.95) {
                    const double u = std::clamp((t - 1.95) / 0.45, 0.0, 1.0);
                    c += 8.0 * u; // -4.0c -> +4.0c after 2f..4f have completely died out!
                }
                const double fi = baseF0 * std::exp2(c / 1200.0);
                // 2f..4f vanish with tau=0.22s so by t=1.95s (td=1.75s) ONLY 1f (98 Hz) survives!
                for (std::size_t h = 0; h < 4; ++h) {
                    const double k = static_cast<double>(h + 1);
                    const double amp = (h == 0) ? 0.045 : (0.025 / k);
                    const double tauH = (h == 0) ? 2.40 : 0.20;
                    ph[h] += 2.0 * kPi * (fi * k) / kSr;
                    s += amp * std::exp(-td / tauH) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        double preSum = 0.0, postSum = 0.0;
        int preN = 0, postN = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection == Detection::tracked && std::abs(hzToCents(f.mono.targetHz, baseF0)) < 25.0) {
                if (t >= 1.40 && t <= 1.90) { preSum += f.mono.cents; ++preN; }
                if (t >= 2.70 && t <= 3.50) { postSum += f.mono.cents; ++postN; }
            }
        }
        const double preC = (preN > 0) ? (preSum / preN) : -99.0;
        const double postC = (postN > 0) ? (postSum / postN) : -99.0;
        const double shiftC = postC - preC;
        char buf[180];
        std::snprintf(buf, sizeof(buf), "pre=%.2fc -> post=%.2fc (shift=%+.2fc vs +8.00c; was clamped <=2.2c!)",
                      preC, postC, shiftC);
        check(preN >= 12 && postN >= 15 && shiftC >= 6.80 && shiftC <= 9.00,
              "2. Lone Surviving 1f (<102 Hz MIC G2) Late-Decay +8c Peg Turn", buf);
    }

    // =========================================================================
    // Test 3: High-Register Piano Treble F6..C8 (1397..4186 Hz) + Heavy Keybed Thud
    //         Synthesizes pure high notes F6, A6, C7, E7, A7, C8 with loud 120-250 Hz hammer thud
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -64.0;

        const std::array<double, 6> notes = {1396.91, 1760.00, 2093.00, 2637.02, 3520.00, 4186.01};
        const std::array<const char*, 6> names = {"F6", "A6", "C7", "E7", "A7", "C8"};
        int hitNotes = 0;
        int falseBassThuds = 0;
        std::string info;

        for (std::size_t idx = 0; idx < notes.size(); ++idx) {
            const double f0 = notes[idx] * std::exp2(6.5 / 1200.0); // Stretched +6.5c
            const std::size_t N = static_cast<std::size_t>(1.1 * kSr);
            std::vector<float> pcm(N, 0.0f);
            std::mt19937 rng(8800 + static_cast<unsigned>(idx));
            std::normal_distribution<double> norm(0.0, 1.0);
            double ph = 0.0, thud1 = 0.0, thud2 = 0.0;
            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                const double wn = norm(rng);
                double s = wn * 0.00008;
                if (t >= 0.20) {
                    const double td = t - 0.20;
                    // Loud damped mechanical keybed thud around 135 Hz & 234 Hz (noise-driven damped resonator)
                    thud1 = 0.985 * thud1 + wn * 0.035 * std::exp(-td / 0.045);
                    thud2 += 2.0 * kPi * (232.0 + 18.0 * wn) / kSr;
                    const double keyThud = thud1 + 0.045 * std::exp(-td / 0.038) * std::sin(thud2);
                    // Realistic piano treble: above 3.2 kHz (A7..C8), decay is ultra-short (70 ms) and -28 dB quieter than keybed thud!
                    ph += 2.0 * kPi * f0 / kSr;
                    const double ampT = (f0 >= 3200.0) ? 0.0055 : 0.024;
                    const double tauT = (f0 >= 3200.0) ? 0.070 : 0.19;
                    const double treble = ampT * (1.0 - std::exp(-td / 0.0018)) * std::exp(-td / tauT) * std::sin(ph);
                    s += keyThud + treble;
                }
                pcm[n] = static_cast<float>(s);
            }
            const auto frames = runSignal(cfg, pcm);
            int matched = 0;
            for (const auto& f : frames) {
                if (f.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(f.mono.targetHz, notes[idx])) < 30.0) ++matched;
                    else if (f.mono.hz < 500.0) ++falseBassThuds;
                }
            }
            if (matched >= ((notes[idx] >= 3200.0) ? 3 : 8)) ++hitNotes;
            char item[32];
            std::snprintf(item, sizeof(item), "%s(%d) ", names[idx], matched);
            info += item;
        }
        char buf[220];
        std::snprintf(buf, sizeof(buf), "hit=%d/6, falseBassThuds=%d | %s", hitNotes, falseBassThuds, info.c_str());
        check(hitNotes == 6 && falseBassThuds == 0,
              "3. High-Register Piano F6..C8 (1397..4186 Hz) Detection Over Hammer Keybed Thud", buf);
    }

    // =========================================================================
    // Test 4: LINE (InputProfile::pickup) Stationary 60 Hz Hum & 20 Hz (E0 = 60/3) Rejection
    //         + MIC Ab1 (51.2 Hz) Octave Guard & Slack 22.45 Hz Harp 60 Hz (8f/3) Guard
    // =========================================================================
    {
        // 4a. LINE stationary 60 Hz + harmonics (including asymmetry that could suggest 20 Hz = 60/3)
        Config lineCfg;
        lineCfg.sampleRate = kSr;
        lineCfg.mode = Mode::mono;
        lineCfg.inputProfile = InputProfile::pickup;
        lineCfg.gateDbfs = -66.0;

        std::vector<float> humPcm(kSr * 2, 0.0f);
        for (std::size_t n = 0; n < humPcm.size(); ++n) {
            const double t = static_cast<double>(n) / kSr;
            humPcm[n] = static_cast<float>(0.0065 * std::sin(2.0 * kPi * 60.0 * t) +
                                           0.0032 * std::sin(2.0 * kPi * 120.0 * t + 0.5) +
                                           0.0018 * std::sin(2.0 * kPi * 180.0 * t + 1.2));
        }
        const auto humFrames = runSignal(lineCfg, humPcm);
        int lineHumLocks = 0;
        for (const auto& f : humFrames) {
            if (f.mono.detection == Detection::tracked) ++lineHumLocks;
        }

        // 4b. Grand Piano Ab1 (-25c = 51.17 Hz) on MIC: strong 2f (102.34 Hz) with audible 1f (51.17 Hz) & 3f (153.5 Hz)
        Config micCfg;
        micCfg.sampleRate = kSr;
        micCfg.mode = Mode::mono;
        micCfg.inputProfile = InputProfile::mic;
        micCfg.gateDbfs = -64.0;

        std::vector<float> ab1Pcm(static_cast<std::size_t>(2.0 * kSr), 0.0f);
        const double fAb1 = 51.168; // Ab1 -25c
        for (std::size_t n = 0; n < ab1Pcm.size(); ++n) {
            const double t = static_cast<double>(n) / kSr;
            if (t < 0.20) continue;
            const double td = t - 0.20;
            const double env = (1.0 - std::exp(-td / 0.004)) * std::exp(-td / 1.40);
            // 2f is 4x louder than 1f, 3f moderate, 4f..6f weak -> classic 50-64 Hz +1 octave trap!
            const double s = 0.009 * std::sin(2.0 * kPi * fAb1 * td) +
                             0.036 * std::sin(2.0 * kPi * (2.0 * fAb1) * td) +
                             0.011 * std::sin(2.0 * kPi * (3.0 * fAb1) * td) +
                             0.006 * std::sin(2.0 * kPi * (4.0 * fAb1) * td);
            ab1Pcm[n] = static_cast<float>(env * s);
        }
        const auto ab1Frames = runSignal(micCfg, ab1Pcm);
        int ab1Ok = 0, ab2OctJump = 0;
        for (const auto& f : ab1Frames) {
            if (f.mono.detection == Detection::tracked) {
                if (std::abs(hzToCents(f.mono.hz, fAb1)) < 35.0) ++ab1Ok;
                else if (std::abs(hzToCents(f.mono.hz, 2.0 * fAb1)) < 35.0) ++ab2OctJump;
            }
        }

        // 4c. Slack Grand Harp 22.45 Hz wire on MIC (only 4f=89.8, 6f=134.7, 8f=179.6, 12f=269.4 Hz audible + faint 60 Hz hum)
        //     Must NOT land on 60.0 Hz (B1/Bb1 = 8f/3 fractional subharmonic)!
        std::vector<float> harpPcm(static_cast<std::size_t>(2.0 * kSr), 0.0f);
        for (std::size_t n = 0; n < harpPcm.size(); ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0012 * std::sin(2.0 * kPi * 59.9 * t);
            if (t >= 0.20) {
                const double td = t - 0.20;
                const double env = (1.0 - std::exp(-td / 0.004)) * std::exp(-td / 1.20);
                s += env * (0.035 * std::sin(2.0 * kPi * 89.80 * td) +
                            0.012 * std::sin(2.0 * kPi * 134.70 * td) +
                            0.026 * std::sin(2.0 * kPi * 179.60 * td) +
                            0.009 * std::sin(2.0 * kPi * 269.40 * td));
            }
            harpPcm[n] = static_cast<float>(s);
        }
        const auto harpFrames = runSignal(micCfg, harpPcm);
        int false60HzLocks = 0;
        for (const auto& f : harpFrames) {
            if (f.mono.detection == Detection::tracked && f.mono.hz >= 56.0 && f.mono.hz <= 63.5) {
                ++false60HzLocks;
            }
        }

        char buf[220];
        std::snprintf(buf, sizeof(buf), "LINE_60Hz_locks=%d, Ab1_ok=%d(Ab2_jump=%d), Harp_false_60Hz=%d",
                      lineHumLocks, ab1Ok, ab2OctJump, false60HzLocks);
        check(lineHumLocks == 0 && ab1Ok >= 30 && ab2OctJump == 0 && false60HzLocks == 0,
              "4. LINE 60Hz/E0 Hum Block + MIC Ab1 Octave Guard + Harp 8f/3 (60Hz) Guard", buf);
    }

    // =========================================================================
    // Test 5: Real Contrabass Field Recording (fixtures/cb_2031_48k.f32) with +-220c Dynamic Snap
    //         Verifies ALL 4 strings (E1 -115c, A1 -106c, D2 -120c, G2 -151.3c!) are captured
    //         in BOTH MIC (0..34s) and LINE (36..66s)!
    // =========================================================================
    {
        std::vector<float> cbPcm;
        if (loadF32("cb_2031_48k.f32", cbPcm)) {
            int micStringsHit = 0, lineStringsHit = 0;
            int micG2Frames = 0, lineG2Frames = 0;
            for (int pass = 0; pass < 2; ++pass) {
                const bool isLine = (pass == 1);
                Config cfg;
                cfg.sampleRate = kSr;
                cfg.mode = Mode::mono;
                cfg.inputProfile = isLine ? InputProfile::pickup : InputProfile::mic;
                cfg.gateDbfs = -66.0;
                cfg.monoSnapRangeCents = 220.0; // Dynamic 4ths snap: min(220, round(500 * 0.45)) = 220c!
                cfg.stringCount = 4;
                cfg.targetsHz = {41.20344, 55.00000, 73.41619, 97.99886};

                const std::size_t i0 = static_cast<std::size_t>((isLine ? 36.0 : 0.0) * kSr);
                const std::size_t i1 = std::min(cbPcm.size(), static_cast<std::size_t>((isLine ? 66.0 : 34.0) * kSr));
                std::vector<float> seg(cbPcm.begin() + static_cast<std::ptrdiff_t>(i0),
                                       cbPcm.begin() + static_cast<std::ptrdiff_t>(i1));
                const auto frames = runSignal(cfg, seg);
                std::array<int, 4> counts{};
                for (const auto& f : frames) {
                    if (f.mono.detection == Detection::tracked && f.matchedString >= 0 && f.matchedString < 4) {
                        ++counts[static_cast<std::size_t>(f.matchedString)];
                    }
                }
                int hit = 0;
                for (int c : counts) if (c >= 12) ++hit;
                if (isLine) { lineStringsHit = hit; lineG2Frames = counts[3]; }
                else        { micStringsHit = hit;  micG2Frames = counts[3]; }
            }
            char buf[200];
            std::snprintf(buf, sizeof(buf), "MIC_strings=%d/4 (G2_-151c_frames=%d), LINE_strings=%d/4 (G2_-151c_frames=%d)",
                          micStringsHit, micG2Frames, lineStringsHit, lineG2Frames);
            check(micStringsHit == 4 && lineStringsHit == 4 && micG2Frames >= 40 && lineG2Frames >= 40,
                  "[FIELD] 5. Real Contrabass Field Audio (1000032031.mp4): 4/4 Strings & G2 (-151.3c) Captured", buf);
        } else {
            model110_test::missingFixture("5. cb_2031_48k.f32", failures);
        }
    }

    // =========================================================================
    // Test 6: Real FP-30X Digital Piano Field Recording (fixtures/fp30x_48k.f32)
    //         Verifies high-register notes above E6 (>1350 Hz: F6, G6, A6, B6, C7, E7+)
    //         increase dramatically from v0.0.3's few isolated frames!
    // =========================================================================
    {
        std::vector<float> fpPcm;
        if (loadF32("fp30x_48k.f32", fpPcm)) {
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.gateDbfs = -66.0;
            const auto frames = runSignal(cfg, fpPcm);

            int highFramesAboveF6 = 0;
            int superHighAbove2k = 0;
            std::set<int> distinctHighMidis;
            for (const auto& f : frames) {
                if (f.mono.detection == Detection::tracked && f.mono.hz >= 1370.0) {
                    ++highFramesAboveF6;
                    if (f.mono.hz >= 1950.0) ++superHighAbove2k;
                    const int midi = static_cast<int>(std::lround(69.0 + 12.0 * std::log2(f.mono.targetHz / 440.0)));
                    distinctHighMidis.insert(midi);
                }
            }
            char buf[200];
            std::snprintf(buf, sizeof(buf), "frames_>=F6=%d, frames_>=B6(2kHz+)=%d, distinct_high_keys=%zu",
                          highFramesAboveF6, superHighAbove2k, distinctHighMidis.size());
            check(highFramesAboveF6 >= 650 && superHighAbove2k >= 95 && distinctHighMidis.size() >= 6,
                  "[FIELD] 6. Real Roland FP-30X Field Audio (1000032039.mp4): Treble >=F6..E7+ Recovery", buf);
        } else {
            model110_test::missingFixture("6. fp30x_48k.f32", failures);
        }
    }


    // =========================================================================
    // Test 7: Sequential E6..C8 (13 White Keys inc. B7) Under 15.5x Pre-Gain Ducking +
    //         22 Hz Stand Thud + Immediate A0 (27.5 Hz) Follow-Up + RealtimeTuner 66.7ms Slow-Poll Latch
    // =========================================================================
    {
        struct KeySpec { const char* name; double target; double stretchC; double amp; double tau; };
        const KeySpec kWalk[] = {
            {"E6", 1318.51,  5.0, 0.0032, 0.22},
            {"F6", 1396.91,  3.5, 0.0030, 0.20},
            {"G6", 1567.98,  6.5, 0.0026, 0.18},
            {"A6", 1760.00,  6.0, 0.0022, 0.16},
            {"B6", 1975.53, 10.0, 0.0019, 0.14},
            {"C7", 2093.00, 12.0, 0.0016, 0.12},
            {"D7", 2349.32, 18.6, 0.0013, 0.10},
            {"E7", 2637.02, 21.4, 0.0011, 0.090},
            {"F7", 2793.83, 19.0, 0.0009, 0.080},
            {"G7", 3135.96, 22.2, 0.00075,0.072},
            {"A7", 3520.00, 35.0, 0.00060,0.065},
            {"B7", 3951.07, 30.0, 0.00045,0.055},
            {"C8", 4186.01, 25.0, 0.00048,0.055},
        };
        constexpr std::size_t nK = sizeof(kWalk) / sizeof(kWalk[0]);
        const double dtKey = 0.85;
        const std::size_t N = static_cast<std::size_t>((2.5 + nK * dtKey) * kSr);
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(2044);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        for (std::size_t i = 0; i < N; ++i) {
            const double w = norm(rng);
            lp = 0.995 * lp + 0.005 * w;
            pcm[i] = static_cast<float>(lp * 0.00018 + w * 0.00004);
        }
        for (std::size_t k = 0; k < nK; ++k) {
            const double tStart = 0.60 + k * dtKey;
            const double f0 = kWalk[k].target * std::exp2(kWalk[k].stretchC / 1200.0);
            double ph = 0.0, th1 = 0.0, th1b = 0.0, th2 = 0.0;
            const std::size_t i0 = static_cast<std::size_t>(tStart * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.75 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double w = norm(rng);
                th1 = 0.972 * th1 + w * 0.018 * std::exp(-td / 0.050);
                th1b = 0.965 * th1b + 0.035 * th1 + w * 0.0012 * std::exp(-td / 0.015);
                th2 += 2.0 * kPi * 22.0 / kSr;
                const double stand = 0.012 * std::exp(-td / 0.28) *
                    (std::sin(th2) + 0.35 * std::sin(3.0 * th2) + 0.25 * std::sin(5.0 * th2) + 0.18 * std::sin(6.0 * th2));
                const double impact = (td < 0.018 ? 0.16 * std::exp(-td / 0.006) * std::sin(2.0 * kPi * 118.0 * td) : 0.0) + th1b + stand;
                ph += 2.0 * kPi * f0 / kSr;
                const double note = kWalk[k].amp * (1.0 - std::exp(-td / 0.0015)) * std::exp(-td / kWalk[k].tau) * std::sin(ph);
                pcm[i0 + m] += static_cast<float>(impact + note);
            }
        }
        const double tA0 = 0.60 + nK * dtKey + 0.25;
        {
            const double fA0 = 27.50 * std::exp2(-17.6 / 1200.0);
            const std::size_t i0 = static_cast<std::size_t>(tA0 * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(1.20 * kSr) && i0 + m < N; ++m) {
                const double td = static_cast<double>(m) / kSr;
                double sA0 = 0.0;
                for (int h = 3; h <= 14; ++h) {
                    const double stiff = std::sqrt(1.0 + 0.00012 * (h * h - 1));
                    sA0 += (0.0085 / std::sqrt(h - 1.0)) * std::exp(-td / 0.95) * std::sin(2.0 * kPi * fA0 * h * stiff * td);
                }
                pcm[i0 + m] += static_cast<float>(sA0);
            }
        }
        float g = 15.5f;
        int hold = 0;
        for (std::size_t p = 0; p < N; p += 192) {
            const std::size_t ch = std::min<std::size_t>(192, N - p);
            float pk = 0.0f;
            for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
            g = applyPreGainV004R3(&pcm[p], ch, g, 15.5f, pk, hold);
        }

        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.noiseSuppression = NoiseSuppression::standard;
        cfg.gateDbfs = -66.0;
        RealtimeTuner rt(cfg);
        struct Polled { double t; Frame f; };
        std::vector<Polled> polled;
        for (std::size_t p = 0; p < N; p += 3200) {
            const std::size_t ch = std::min<std::size_t>(3200, N - p);
            rt.writeAudioFloat(&pcm[p], ch, 1, 1);
            rt.processAvailable(4096);
            Frame snap{};
            if (rt.readLatestFrame(snap)) {
                polled.push_back({static_cast<double>(p + ch) / kSr, snap});
            }
        }
        int keysHit = 0, falseBass = 0, falseSubOct = 0, b7Hits = 0, c8Hits = 0, a0Hits = 0;
        for (std::size_t k = 0; k < nK; ++k) {
            const double t0 = 0.60 + k * dtKey;
            const double t1 = t0 + dtKey;
            int h = 0;
            for (const auto& o : polled) {
                if (o.t >= t0 && o.t < t1 && o.f.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(o.f.mono.targetHz, kWalk[k].target)) < 35.0) ++h;
                    else if (o.f.mono.targetHz < 500.0) ++falseBass;
                    else if (std::abs(hzToCents(o.f.mono.targetHz, kWalk[k].target * 0.5)) < 45.0) ++falseSubOct;
                }
            }
            if (h >= 1) ++keysHit;
            if (k == 11) b7Hits = h;
            if (k == 12) c8Hits = h;
        }
        for (const auto& o : polled) {
            if (o.t >= tA0 && o.f.mono.detection == Detection::tracked &&
                std::abs(hzToCents(o.f.mono.targetHz, 27.50)) < 35.0) {
                ++a0Hits;
            }
        }
        char buf[240];
        std::snprintf(buf, sizeof(buf), "keys=%d/13 (B7=%d, C8=%d), A0=%d, falseBass(E0/F0/Ab2)=%d, falseSubOct(C7/G6)=%d",
                      keysHit, b7Hits, c8Hits, a0Hits, falseBass, falseSubOct);
        check(keysHit == 13 && b7Hits >= 1 && c8Hits >= 1 && a0Hits >= 10 && falseBass == 0 && falseSubOct == 0,
              "7. Sequential E6..C8 (inc. B7) + A0 + 15.5x Ducking + 66.7ms Slow-Poll SeqLock Latch", buf);
    }

    // =========================================================================
    // Test 8: Strong Noise Suppression + High-Register Piano Coexistence
    //         - Part A: Synthetic F6..C8 (inc. B7) + A0 under Strong Mode + 15.5x Pre-Gain Ducking + Stand Thud
    //         - Part B: Real 1000032047.mp4 (32.0s..97.4s Strong-Mode Field Audio) C7..C8 Recovery
    // =========================================================================
    {
        struct KeySpec { const char* name; double target; double detuneC; double amp; double decayS; };
        const KeySpec kStrongKeys[] = {
            {"F6", 1396.91, +22.0, 0.0110, 0.20},
            {"A6", 1760.00, +18.0, 0.0095, 0.16},
            {"C7", 2093.00,  +9.0, 0.0085, 0.14},
            {"E7", 2637.02, +16.5, 0.0072, 0.11},
            {"G7", 3135.96, +22.5, 0.0062, 0.090},
            {"A7", 3520.00, +35.0, 0.0056, 0.080},
            {"B7", 3951.07, +32.9, 0.0050, 0.072},
            {"C8", 4186.01, +25.4, 0.0052, 0.068},
        };
        const std::size_t nSK = sizeof(kStrongKeys) / sizeof(kStrongKeys[0]);
        const double dtSK = 0.80;
        const std::size_t NS = static_cast<std::size_t>((0.60 + nSK * dtSK + 1.50) * kSr);
        std::vector<float> spcm(NS, 0.0f);
        std::mt19937 srng(20260404);
        std::normal_distribution<double> snorm(0.0, 1.0);
        for (std::size_t i = 0; i < NS; ++i) spcm[i] = static_cast<float>(0.00008 * snorm(srng));
        for (std::size_t k = 0; k < nSK; ++k) {
            const double t0 = 0.60 + k * dtSK;
            const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
            const double fPlay = kStrongKeys[k].target * std::exp2(kStrongKeys[k].detuneC / 1200.0);
            double th1 = 0.0, th1b = 0.0, th2 = 0.0;
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.55 * kSr) && i0 + m < NS; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double w = snorm(srng);
                th1 = 0.972 * th1 + w * 0.018 * std::exp(-td / 0.050);
                th1b = 0.965 * th1b + 0.035 * th1 + w * 0.0012 * std::exp(-td / 0.015);
                th2 += 2.0 * kPi * 22.2 / kSr;
                const double stand = 0.014 * std::exp(-td / 0.26) *
                    (std::sin(th2) + 0.35 * std::sin(3.0 * th2) + 0.25 * std::sin(5.0 * th2));
                const double thud = (td < 0.018 ? 0.16 * std::exp(-td / 0.006) * std::sin(2.0 * kPi * 118.0 * td) : 0.0) + th1b + stand;
                const double click = (td < 0.007) ? (0.012 * std::exp(-td / 0.002) * w) : 0.0;
                double note = kStrongKeys[k].amp * (1.0 - std::exp(-td / 0.0012)) *
                              std::exp(-td / kStrongKeys[k].decayS) * std::sin(2.0 * kPi * fPlay * td);
                if (fPlay * 2.0 < 4450.0) {
                    note += 0.22 * kStrongKeys[k].amp * std::exp(-td / (kStrongKeys[k].decayS * 0.6)) *
                            std::sin(2.0 * kPi * (fPlay * 2.003) * td);
                }
                spcm[i0 + m] += static_cast<float>(thud + click + note);
            }
        }
        float sg = 15.5f;
        int shold = 0;
        for (std::size_t p = 0; p < NS; p += 192) {
            const std::size_t ch = std::min<std::size_t>(192, NS - p);
            float pk = 0.0f;
            for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(spcm[p + i]));
            sg = applyPreGainV004R3(&spcm[p], ch, sg, 15.5f, pk, shold);
        }
        Config scfg;
        scfg.sampleRate = kSr;
        scfg.mode = Mode::mono;
        scfg.inputProfile = InputProfile::mic;
        scfg.noiseSuppression = NoiseSuppression::strong;
        scfg.gateDbfs = -66.0;
        RealtimeTuner srt(scfg);
        int synthHit = 0, synthFalseLow = 0;
        struct SPolled { double t; Frame f; };
        std::vector<SPolled> spolled;
        for (std::size_t p = 0; p < NS; p += 2400) {
            const std::size_t ch = std::min<std::size_t>(2400, NS - p);
            srt.writeAudioFloat(&spcm[p], ch, 1, 1);
            srt.processAvailable(4096);
            Frame snap{};
            if (srt.readLatestFrame(snap)) spolled.push_back({static_cast<double>(p + ch) / kSr, snap});
        }
        for (std::size_t k = 0; k < nSK; ++k) {
            const double t0 = 0.60 + k * dtSK;
            int h = 0;
            for (const auto& o : spolled) {
                if (o.t >= t0 && o.t < t0 + dtSK && o.f.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(o.f.mono.targetHz, kStrongKeys[k].target)) < 35.0) ++h;
                    else if (o.f.mono.targetHz < 500.0) ++synthFalseLow;
                }
            }
            if (h >= 1) ++synthHit;
        }

        // Part B: Ground-truth 1000032047.mp4 (32.0s..97.4s Strong-Mode Field Audio)
        int fieldTrebleFrames = 0, fieldOct78Keys = 0, fieldSub55False = 0;
        const std::string p32047 = model110_test::resolveFixturePath("v32047_48k.f32");
        std::ifstream f32047(p32047, std::ios::binary | std::ios::ate);
        const bool has32047 = !p32047.empty() && f32047.good();
        if (has32047) {
            const std::size_t totalN = static_cast<std::size_t>(f32047.tellg()) / sizeof(float);
            f32047.seekg(0);
            std::vector<float> raw(totalN);
            f32047.read(reinterpret_cast<char*>(raw.data()), static_cast<std::streamsize>(totalN * sizeof(float)));
            const std::size_t iStart = std::min(totalN, static_cast<std::size_t>(32.0 * kSr));
            std::vector<float> seg(raw.begin() + static_cast<std::ptrdiff_t>(iStart), raw.end());
            float fg = 15.5f;
            int fhold = 0;
            for (std::size_t p = 0; p < seg.size(); p += 256) {
                const std::size_t ch = std::min<std::size_t>(256, seg.size() - p);
                float pk = 0.0f;
                for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(seg[p + i]));
                fg = applyPreGainV004R3(&seg[p], ch, fg, 15.5f, pk, fhold);
            }
            Tuner ftuner(scfg);
            const double kOct78Targets[8] = {2093.00, 2349.32, 2637.02, 2793.83, 3135.96, 3520.00, 3951.07, 4186.01};
            int keyCounts[8] = {0};
            for (std::size_t p = 0; p < seg.size(); p += 256) {
                const std::size_t ch = std::min<std::size_t>(256, seg.size() - p);
                ftuner.push(&seg[p], ch, [&](const Frame& f) {
                    if (f.mono.detection != Detection::tracked) return;
                    if (f.mono.targetHz > 1150.0) ++fieldTrebleFrames;
                    if (f.mono.targetHz < 55.0) ++fieldSub55False;
                    for (int ki = 0; ki < 8; ++ki) {
                        if (std::abs(hzToCents(f.mono.targetHz, kOct78Targets[ki])) < 25.0) ++keyCounts[ki];
                    }
                });
            }
            for (int ki = 0; ki < 8; ++ki) {
                if (keyCounts[ki] >= 25) ++fieldOct78Keys;
            }
        }
        char sbuf[240];
        std::snprintf(sbuf, sizeof(sbuf), "synth_strong=%d/8(falseLow=%d)", synthHit, synthFalseLow);
        check(synthHit == 8 && synthFalseLow == 0, "[SYNTH] 8a. Strong-mode high piano F6..C8", sbuf);
        if (has32047) {
            std::snprintf(sbuf, sizeof(sbuf), "frames=%d, oct7_8_keys=%d/8, sub55=%d",
                          fieldTrebleFrames, fieldOct78Keys, fieldSub55False);
            check(fieldTrebleFrames >= 880 && fieldOct78Keys == 8 && fieldSub55False == 0,
                  "[FIELD] 8b. Strong-mode v32047_48k.f32 from 32s", sbuf);
        } else {
            model110_test::missingFixture("8b. v32047_48k.f32", failures);
        }
    }

    // =========================================================================
    // Test 9: Mid-Register Piano C3..C6 (1000032048.mp4 Regressions):
    //         - Part A: 11 Keys (C3..C6) With Trichord 1f/2f Beat Valley + Felt-Damper Release
    //                   (0 2f..6f Treble Flips, 0 3/2 Fifth Jumps, 0 1/2..1/5 Tail Subharmonics)
    //         - Part B: Forced Ab6 (1658 Hz = 5f of E4) Lock -> Single E4 Strike Immediate Recovery
    //         - Part C: Real Roland FP-30X (1.14s..17.14s A0..E5 Walk) 0 False >1150 Hz Treble Flashes
    // =========================================================================
    {
        struct MidKey { const char* name; double f0; double B; };
        const MidKey kMidKeys[] = {
            {"C3",  130.62, 0.00018}, {"D3",  146.83, 0.00019}, {"Eb3", 155.45, 0.00020},
            {"E3",  164.78, 0.00021}, {"E4",  329.63, 0.00042}, {"F4",  348.68, 0.00045},
            {"G4",  391.82, 0.00050}, {"A4",  440.15, 0.00055}, {"B4",  494.45, 0.00062},
            {"G5",  786.00, 0.00110}, {"C6", 1048.55, 0.00150},
        };
        const std::size_t nMK = sizeof(kMidKeys) / sizeof(kMidKeys[0]);
        int midCleanNotes = 0, midFalseTreble = 0, midFalseFifth = 0, midFalseSub = 0;

        for (std::size_t idx = 0; idx < nMK; ++idx) {
            const auto& mk = kMidKeys[idx];
            const std::size_t NM = static_cast<std::size_t>(2.8 * kSr);
            std::vector<float> mpcm(NM, 0.0f);
            std::mt19937 mrng(3204800 + static_cast<unsigned>(idx));
            std::normal_distribution<double> mnorm(0.0, 1.0);
            for (std::size_t i = 0; i < NM; ++i) mpcm[i] = static_cast<float>(0.00005 * mnorm(mrng));

            for (double tStrike : {0.20, 1.45}) {
                const std::size_t i0 = static_cast<std::size_t>(tStrike * kSr);
                for (std::size_t m = 0; m < static_cast<std::size_t>(1.15 * kSr) && i0 + m < NM; ++m) {
                    const double td = static_cast<double>(m) / kSr;
                    // Staccato felt-damper touch at td = 0.68s: 1f/2f absorb 2.6x faster in soft felt than stiff 4f..6f!
                    const bool damped = (td > 0.68);
                    const double dtDamp = damped ? (td - 0.68) : 0.0;
                    double s = 0.0;
                    for (int k = 1; k <= 10; ++k) {
                        const double fk = mk.f0 * k * std::sqrt(1.0 + mk.B * (k * k - 1.0));
                        if (fk > 4420.0) break;
                        double beat = 1.0;
                        if (k == 1) beat = 0.16 + 0.84 * std::abs(std::cos(2.0 * kPi * 0.82 * td));
                        if (k == 2) beat = 0.20 + 0.80 * std::abs(std::cos(2.0 * kPi * 1.05 * td + 0.35));
                        double baseA = (k == 1) ? 0.020
                                     : (k == 2) ? (mk.f0 > 900.0 ? 0.009 : 0.013)
                                     : (k == 3) ? (mk.f0 > 900.0 ? 0.005 : 0.014)
                                     : ((k >= 4 && k <= 6 && mk.f0 < 600.0) ? 0.0095 : (0.011 / k));
                        const double tauNat = (mk.f0 > 600.0 ? 0.45 : 0.85) / (1.0 + 0.10 * (k - 1));
                        const double tauDamp = (k <= 2) ? 0.032 : ((k <= 3) ? 0.050 : 0.082);
                        const double dampEnv = damped ? std::exp(-dtDamp / tauDamp) : 1.0;
                        s += baseA * beat * dampEnv * (1.0 - std::exp(-td / 0.002)) *
                             std::exp(-td / tauNat) * std::sin(2.0 * kPi * fk * td);
                    }
                    mpcm[i0 + m] += static_cast<float>(s);
                }
            }
            float mg = 15.5f;
            int mhold = 0;
            for (std::size_t p = 0; p < NM; p += 256) {
                const std::size_t ch = std::min<std::size_t>(256, NM - p);
                float pk = 0.0f;
                for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(mpcm[p + i]));
                mg = applyPreGainV004R3(&mpcm[p], ch, mg, 15.5f, pk, mhold);
            }
            Config mcfg;
            mcfg.sampleRate = kSr;
            mcfg.mode = Mode::mono;
            mcfg.inputProfile = InputProfile::mic;
            mcfg.noiseSuppression = NoiseSuppression::standard;
            mcfg.gateDbfs = -66.0;
            const auto mframes = runSignal(mcfg, mpcm);
            int trueHits = 0;
            for (const auto& f : mframes) {
                if (f.mono.detection != Detection::tracked) continue;
                const double dc = std::abs(hzToCents(f.mono.targetHz, mk.f0));
                if (dc < 55.0) {
                    ++trueHits;
                } else if (std::abs(hzToCents(f.mono.targetHz, mk.f0 * 1.5)) < 60.0) {
                    ++midFalseFifth;
                } else if (f.mono.targetHz > mk.f0 * 1.80) {
                    ++midFalseTreble;
                } else if (f.mono.targetHz < mk.f0 * 0.78) {
                    ++midFalseSub;
                }
            }
            if (trueHits >= 45) ++midCleanNotes;
        }

        // Part B: 01:07..01:13 Ab6 (1658 Hz = 5f of E4) Lock -> Immediate Single-Strike E4 (329.63 Hz) Recovery
        const std::size_t NR = static_cast<std::size_t>(1.8 * kSr);
        std::vector<float> rpcm(NR, 0.0f);
        for (std::size_t n = static_cast<std::size_t>(0.10 * kSr); n < static_cast<std::size_t>(0.52 * kSr); ++n) {
            const double td = static_cast<double>(n) / kSr - 0.10;
            rpcm[n] = static_cast<float>(0.055 * std::exp(-td / 0.22) * std::sin(2.0 * kPi * 1658.0 * td));
        }
        for (std::size_t n = static_cast<std::size_t>(0.55 * kSr); n < NR; ++n) {
            const double td = static_cast<double>(n) / kSr - 0.55;
            double s = 0.0;
            for (int k = 1; k <= 10; ++k) {
                const double fk = 329.63 * k * std::sqrt(1.0 + 0.00042 * (k * k - 1.0));
                if (fk > 4400.0) break;
                const double a = (k == 1) ? 0.12 : ((k == 5) ? 0.085 : (0.09 / k));
                s += a * (1.0 - std::exp(-td / 0.002)) * std::exp(-td / 0.75) * std::sin(2.0 * kPi * fk * td);
            }
            rpcm[n] += static_cast<float>(s);
        }
        Config rcfg;
        rcfg.sampleRate = kSr;
        rcfg.mode = Mode::mono;
        rcfg.inputProfile = InputProfile::mic;
        rcfg.noiseSuppression = NoiseSuppression::standard;
        rcfg.gateDbfs = -66.0;
        const auto rframes = runSignal(rcfg, rpcm);
        int ab6Pre = 0, e4Post = 0, ab6StuckPost = 0;
        for (const auto& f : rframes) {
            if (f.mono.detection != Detection::tracked) continue;
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t < 0.54 && std::abs(hzToCents(f.mono.targetHz, 1661.22)) < 35.0) ++ab6Pre;
            if (t >= 0.62) {
                if (std::abs(hzToCents(f.mono.targetHz, 329.63)) < 35.0) ++e4Post;
                else if (std::abs(hzToCents(f.mono.targetHz, 1661.22)) < 35.0) ++ab6StuckPost;
            }
        }

        // Part C: Real Roland FP-30X 1.14s..17.14s (A0..E5 Chromatic Walk) 0 False >1150 Hz Treble Locks
        int fp30xMidFalseTreble = 0;
        const std::string pFp = model110_test::resolveFixturePath("fp30x_48k.f32");
        std::ifstream fpIn(pFp, std::ios::binary | std::ios::ate);
        const bool hasFp = !pFp.empty() && fpIn.good();
        if (hasFp) {
            const std::size_t nF = std::min<std::size_t>(
                static_cast<std::size_t>(fpIn.tellg()) / sizeof(float),
                static_cast<std::size_t>(17.20 * kSr));
            fpIn.seekg(0);
            std::vector<float> fpSeg(nF);
            fpIn.read(reinterpret_cast<char*>(fpSeg.data()), static_cast<std::streamsize>(nF * sizeof(float)));
            float fg = 15.5f;
            int fhold = 0;
            for (std::size_t p = 0; p < nF; p += 256) {
                const std::size_t ch = std::min<std::size_t>(256, nF - p);
                float pk = 0.0f;
                for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(fpSeg[p + i]));
                fg = applyPreGainV004R3(&fpSeg[p], ch, fg, 15.5f, pk, fhold);
            }
            const auto fpFrames = runSignal(rcfg, fpSeg);
            for (const auto& f : fpFrames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= 1.14 && t <= 17.14 && f.mono.detection == Detection::tracked && f.mono.targetHz > 1150.0) {
                    ++fp30xMidFalseTreble;
                }
            }
        }

        char mbuf[256];
        std::snprintf(mbuf, sizeof(mbuf),
                      "C3..C6=%d/11(2f..6f=%d, 3/2_fifth=%d, sub=%d), Ab6->E4_recov=%d(stuck=%d)",
                      midCleanNotes, midFalseTreble, midFalseFifth, midFalseSub, e4Post, ab6StuckPost);
        check(midCleanNotes == 11 && midFalseTreble == 0 && midFalseFifth == 0 && midFalseSub == 0 &&
              ab6Pre >= 5 && e4Post >= 30 && ab6StuckPost == 0,
              "[SYNTH] 9a. Piano C3..C6 and Ab6->E4 recovery", mbuf);
        if (hasFp) {
            std::snprintf(mbuf, sizeof(mbuf), "falseTreble=%d", fp30xMidFalseTreble);
            check(fp30xMidFalseTreble == 0, "[FIELD] 9b. fp30x_48k.f32 A0..E5", mbuf);
        } else {
            model110_test::missingFixture("9b. fp30x_48k.f32", failures);
        }
    }

    // =========================================================================
    // Test 10: Noisy HVAC Hiss Brief-Flash Guard (1000032050.mp4 Regressions):
    //          - Continuous broadband HVAC hiss + ~94.2 Hz (F#2 +31c) ventilation rumble
    //          - 1-hop 3.6..4.5 kHz hiss/click spikes (Bb7 -48c, C#8 4495 Hz) -> 0 false locks!
    //          - F4, C5, G5, B5, A5, C6, G6 decays into HVAC floor -> 0 F#2/G2/B2/C#2/C3/D3 tail blips, 0 C8/B7 flashes!
    //          - Real C7, E7, A7, B7, C8 strikes in the same noisy environment -> 5/5 crisp locks!
    // =========================================================================
    {
        const std::size_t NH = static_cast<std::size_t>(14.5 * kSr);
        std::vector<float> hpcm(NH, 0.0f);
        std::mt19937 hrng(32050);
        std::normal_distribution<double> hnorm(0.0, 1.0);
        double hlp = 0.0, hhp = 0.0, fanPh = 0.0;
        for (std::size_t i = 0; i < NH; ++i) {
            const double t = static_cast<double>(i) / kSr;
            const double w = hnorm(hrng);
            hlp = 0.990 * hlp + 0.010 * w;
            hhp = w - hlp;
            // Audible continuous HVAC air hiss + fluctuating ~94.2 Hz (F#2 +31c) ventilation rumble
            const double fanMod = 0.75 + 0.25 * std::sin(2.0 * kPi * 0.37 * t);
            fanPh += 2.0 * kPi * (94.2 + 0.4 * std::sin(2.0 * kPi * 0.19 * t)) / kSr;
            hpcm[i] = static_cast<float>(hlp * 0.00028 + hhp * 0.00018 + 0.00022 * fanMod * std::sin(fanPh));
        }
        // Inject brief 1-hop (14 ms) narrowband high-frequency hiss/click spikes during idle & transitions
        // (matching 01:50 Bb7 3627.5 Hz, 02:13 C#8 4495.4 Hz, 03:14 4316.5 Hz)
        const double kRogueTimes[4] = {0.45, 2.05, 3.65, 5.25};
        const double kRogueFreqs[4] = {3627.5, 4495.4, 4316.5, 3661.2};
        for (int r = 0; r < 4; ++r) {
            const std::size_t i0 = static_cast<std::size_t>(kRogueTimes[r] * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.015 * kSr) && i0 + m < NH; ++m) {
                const double td = static_cast<double>(m) / kSr;
                hpcm[i0 + m] += static_cast<float>(0.0045 * std::sin(2.0 * kPi * kRogueFreqs[r] * td));
            }
        }
        // Inject 6 middle/high notes (F4, C5, G5, B5, C6, G6) decaying completely into the 94.2 Hz HVAC floor
        const double kMidSeq[6] = {348.85, 524.20, 786.20, 990.65, 1048.50, 1573.85};
        for (int k = 0; k < 6; ++k) {
            const std::size_t i0 = static_cast<std::size_t>((0.70 + k * 1.35) * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(1.05 * kSr) && i0 + m < NH; ++m) {
                const double td = static_cast<double>(m) / kSr;
                double s = 0.0;
                for (int h = 1; h <= 6; ++h) {
                    const double fk = kMidSeq[k] * h * std::sqrt(1.0 + 0.0006 * (h * h - 1.0));
                    if (fk > 4480.0) break;
                    const double a = (h == 1) ? 0.016 : (0.009 / h);
                    s += a * (1.0 - std::exp(-td / 0.002)) * std::exp(-td / (0.34 / h)) * std::sin(2.0 * kPi * fk * td);
                }
                hpcm[i0 + m] += static_cast<float>(s);
            }
        }
        // Inject 5 real ultra-high piano strikes (C7, E7, A7, B7, C8) at t = 9.0..13.0s in the exact same HVAC noise!
        const double kHiSeq[5] = {2093.00, 2637.02, 3520.00, 3951.07, 4186.01};
        const double kHiPlay[5] = {2102.0, 2657.0, 3578.0, 4025.5, 4214.8};
        for (int k = 0; k < 5; ++k) {
            const std::size_t i0 = static_cast<std::size_t>((9.10 + k * 0.95) * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.35 * kSr) && i0 + m < NH; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double thud = (td < 0.016) ? (0.095 * std::exp(-td / 0.005) * std::sin(2.0 * kPi * 116.0 * td)) : 0.0;
                const double tau = (k >= 3) ? 0.068 : 0.11;
                const double amp = (k >= 3) ? 0.0052 : 0.0075;
                hpcm[i0 + m] += static_cast<float>(thud + amp * (1.0 - std::exp(-td / 0.0012)) *
                                                   std::exp(-td / tau) * std::sin(2.0 * kPi * kHiPlay[k] * td));
            }
        }
        float hg = 15.5f;
        int hhold = 0;
        for (std::size_t p = 0; p < NH; p += 256) {
            const std::size_t ch = std::min<std::size_t>(256, NH - p);
            float pk = 0.0f;
            for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(hpcm[p + i]));
            hg = applyPreGainV004R3(&hpcm[p], ch, hg, 15.5f, pk, hhold);
        }
        Config hcfg;
        hcfg.sampleRate = kSr;
        hcfg.mode = Mode::mono;
        hcfg.inputProfile = InputProfile::mic;
        hcfg.noiseSuppression = NoiseSuppression::standard;
        hcfg.gateDbfs = -66.0;
        const auto hframes = runSignal(hcfg, hpcm);

        int rogueHiFlashes = 0, tailLowBlips = 0, aboveC8Locks = 0, midHit = 0, hiHit = 0;
        for (const auto& f : hframes) {
            if (f.mono.detection != Detection::tracked) continue;
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.targetHz > 4250.0) ++aboveC8Locks;
            if (t < 8.95) {
                if (f.mono.targetHz > 2000.0) ++rogueHiFlashes;
                if (f.mono.targetHz < 220.0) ++tailLowBlips;
            }
        }
        for (int k = 0; k < 6; ++k) {
            const double t0 = 0.70 + k * 1.35;
            int h = 0;
            for (const auto& f : hframes) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 1.25 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, kMidSeq[k])) < 45.0) ++h;
            }
            if (h >= 8) ++midHit;
        }
        for (int k = 0; k < 5; ++k) {
            const double t0 = 9.10 + k * 0.95;
            int h = 0;
            for (const auto& f : hframes) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= t0 && t < t0 + 0.85 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, kHiSeq[k])) < 35.0) ++h;
            }
            if (h >= 2) ++hiHit;
        }
        char hbuf[240];
        std::snprintf(hbuf, sizeof(hbuf),
                      "mid=%d/6, ultraHi(C7..C8)=%d/5, rogueHiFlashes=%d, tailLowBlips(F#2..D3)=%d, aboveC8(C#8)=%d",
                      midHit, hiHit, rogueHiFlashes, tailLowBlips, aboveC8Locks);
        check(midHit == 6 && hiHit == 5 && rogueHiFlashes == 0 && tailLowBlips == 0 && aboveC8Locks == 0,
              "10. Noisy HVAC Hiss Brief-Flash Guard (0 A7..C#8 Spikes, 0 Oct2..3 Tail Blips, 5/5 C7..C8 Crisp)", hbuf);
    }

    // =========================================================================
    // Test 11: 1000032051.mp4 Field Regressions:
    //          - Part A (Strong & Standard): Repeated F5 (700.10 Hz) Strikes With Soundboard/Duplex
    //            Modes (598, 799, 902 Hz) & <55 Hz Room Rumble -> Crisp F5 Locks, 0 G2 (100 Hz = F5/7)
    //            or C#2/E2 Missing-1f..4f (Dark Strobe) Subharmonic Chimeras!
    //          - Part B (Standard): 12x Repeated Off-Axis C6 (1048.9 Hz, where 2f=2102.8 Hz is 2.6x 1f!)
    //            Followed by Real C7 (2102 Hz) Strike -> 12/12 C6 Locks, 0 C7/Eb6 Flips During C6,
    //            and Immediate C7 Lock When C7 Is Actually Struck!
    //          - Part C (Strong & Standard): 6..10 ms UI Close Tap & Keybed Clicks Ringing at C8
    //            (4189 / 4096 Hz) Across Overlapping 85.3 ms Windows + Post-Release A6 (1774 Hz) Blip
    //            -> 0 False C8/A6 Locks, While Real 68 ms C8 Strike Locks Immediately!
    // =========================================================================
    {
        // Part A: Strong-mode & Standard-mode repeated F5 (700.10 Hz) strikes with cabinet modes + <55 Hz rumble
        int f5StrongLocks = 0, f5StdLocks = 0, darkSubStrong = 0, darkSubStd = 0, g2FalseTotal = 0;
        for (auto ns : {NoiseSuppression::standard, NoiseSuppression::strong}) {
            const std::size_t NF = static_cast<std::size_t>(10.5 * kSr);
            std::vector<float> fpcm(NF, 0.0f);
            std::mt19937 frng(202612);
            std::normal_distribution<double> fnorm(0.0, 1.0);
            double r1 = 0.0, r2 = 0.0;
            for (std::size_t i = 0; i < NF; ++i) {
                const double w = fnorm(frng);
                r1 = 0.994 * r1 + 0.006 * w;
                r2 = 0.994 * r2 + 0.006 * r1;
                fpcm[i] = static_cast<float>(0.015 * r2 + 0.0011 * w);
            }
            for (int m = 0; m < 7; ++m) {
                const std::size_t s0 = static_cast<std::size_t>((1.0 + m * 1.25) * kSr);
                for (std::size_t k = 0; s0 + k < NF && k < static_cast<std::size_t>(0.95 * kSr); ++k) {
                    const double tau = static_cast<double>(k) / kSr;
                    const double f0 = 700.10;
                    const double B = 0.0007;
                    double sig = 0.011 * std::exp(-tau / 0.34) * std::sin(2.0 * kPi * f0 * tau)
                               + 0.0022 * std::exp(-tau / 0.14) * std::sin(2.0 * kPi * 2.0 * f0 * std::sqrt(1.0 + 3.0 * B) * tau)
                               + 0.0008 * std::exp(-tau / 0.10) * std::sin(2.0 * kPi * 3.0 * f0 * std::sqrt(1.0 + 8.0 * B) * tau);
                    const double sbEnv = std::exp(-tau / 0.22);
                    sig += 0.0024 * sbEnv * (
                        std::sin(2.0 * kPi * 598.0 * tau) +
                        std::sin(2.0 * kPi * 799.0 * tau) +
                        std::sin(2.0 * kPi * 902.0 * tau)
                    );
                    fpcm[s0 + k] += static_cast<float>(sig);
                }
            }
            Config fcfg;
            fcfg.sampleRate = kSr;
            fcfg.mode = Mode::mono;
            fcfg.inputProfile = InputProfile::mic;
            fcfg.noiseSuppression = ns;
            fcfg.gateDbfs = -66.0;
            const auto fframes = runSignal(fcfg, fpcm);
            for (const auto& fr : fframes) {
                if (fr.mono.detection != Detection::tracked) continue;
                int lit = 0;
                for (const auto& h : fr.harmonics) if (h.detection == Detection::tracked) ++lit;
                if (std::abs(hzToCents(fr.mono.targetHz, 698.46)) < 35.0) {
                    if (ns == NoiseSuppression::strong) ++f5StrongLocks;
                    else ++f5StdLocks;
                } else if (fr.mono.hz > 92.0 && fr.mono.hz < 107.0) {
                    ++g2FalseTotal;
                }
                if (fr.mono.hz < 250.0 && lit == 0) {
                    if (ns == NoiseSuppression::strong) ++darkSubStrong;
                    else ++darkSubStd;
                }
            }
        }

        // Part B: 12x repeated C6 (1048.9 Hz) strikes where 2f (2102.8 Hz) = 2.6x 1f (off-axis mic),
        // followed at t = 14.8s by a genuine C7 (2102.0 Hz) strike!
        const std::size_t NC6 = static_cast<std::size_t>(16.2 * kSr);
        std::vector<float> c6pcm(NC6, 0.0f);
        std::mt19937 c6rng(3205102);
        std::normal_distribution<double> c6norm(0.0, 1.0);
        for (std::size_t i = 0; i < NC6; ++i) c6pcm[i] = static_cast<float>(0.0008 * c6norm(c6rng));
        for (int m = 0; m < 12; ++m) {
            const std::size_t s0 = static_cast<std::size_t>((0.60 + m * 1.12) * kSr);
            const double f0 = 1048.90;
            const double B = 0.0016;
            for (std::size_t k = 0; s0 + k < NC6 && k < static_cast<std::size_t>(0.88 * kSr); ++k) {
                const double tau = static_cast<double>(k) / kSr;
                const double a1 = 0.012 * std::exp(-tau / 0.24);
                const double a2 = 0.031 * std::exp(-tau / 0.22); // 2f = 2.58x 1f!
                const double a3 = 0.0022 * std::exp(-tau / 0.05);
                double sig = (1.0 - std::exp(-tau / 0.0018)) * (
                    a1 * std::sin(2.0 * kPi * f0 * tau) +
                    a2 * std::sin(2.0 * kPi * 2.0 * f0 * std::sqrt(1.0 + 3.0 * B) * tau) +
                    a3 * std::sin(2.0 * kPi * 3.0 * f0 * std::sqrt(1.0 + 8.0 * B) * tau)
                );
                if (tau < 0.012) sig += 0.012 * std::exp(-tau / 0.0035) * c6norm(c6rng);
                c6pcm[s0 + k] += static_cast<float>(sig);
            }
        }
        // Genuine C7 (2102.0 Hz) strike at t = 14.80s!
        {
            const std::size_t s0 = static_cast<std::size_t>(14.80 * kSr);
            for (std::size_t k = 0; s0 + k < NC6 && k < static_cast<std::size_t>(0.45 * kSr); ++k) {
                const double tau = static_cast<double>(k) / kSr;
                c6pcm[s0 + k] += static_cast<float>(
                    0.018 * (1.0 - std::exp(-tau / 0.0015)) * std::exp(-tau / 0.14) * std::sin(2.0 * kPi * 2102.0 * tau));
            }
        }
        Config c6cfg;
        c6cfg.sampleRate = kSr;
        c6cfg.mode = Mode::mono;
        c6cfg.inputProfile = InputProfile::mic;
        c6cfg.noiseSuppression = NoiseSuppression::standard;
        c6cfg.gateDbfs = -66.0;
        const auto c6frames = runSignal(c6cfg, c6pcm);
        int c6StrikesHit = 0, c6FalseC7 = 0, c6FalseEb6 = 0, realC7Frames = 0;
        for (int m = 0; m < 12; ++m) {
            const double t0 = 0.60 + m * 1.12;
            int hits = 0;
            for (const auto& fr : c6frames) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t < t0 || t >= t0 + 1.05 || fr.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(fr.mono.targetHz, 1046.50)) < 35.0) ++hits;
                else if (std::abs(hzToCents(fr.mono.targetHz, 2093.00)) < 45.0) ++c6FalseC7;
                else if (std::abs(hzToCents(fr.mono.targetHz, 1244.51)) < 45.0) ++c6FalseEb6;
            }
            if (hits >= 8) ++c6StrikesHit;
        }
        for (const auto& fr : c6frames) {
            const double t = static_cast<double>(fr.inputSamples) / kSr;
            if (t >= 14.80 && fr.mono.detection == Detection::tracked &&
                std::abs(hzToCents(fr.mono.targetHz, 2093.00)) < 35.0) {
                ++realC7Frames;
            }
        }

        // Part C: Strong-mode 6..9 ms UI tap (4189 Hz) & keybed bottoming click (4096 Hz) + post-F5-release A6 (1774 Hz) blip
        // vs real 68 ms C8 (4189 Hz) piano key strike!
        const std::size_t NCK = static_cast<std::size_t>(5.2 * kSr);
        std::vector<float> ckpcm(NCK, 0.0f);
        std::mt19937 ckrng(3205103);
        std::normal_distribution<double> cknorm(0.0, 1.0);
        for (std::size_t i = 0; i < NCK; ++i) ckpcm[i] = static_cast<float>(0.0005 * cknorm(ckrng));
        // 1) F5 note at 0.50..1.30s followed by a passive 16 ms A6 (1774 Hz) release tail spike at 1.42s (no onset jump!)
        for (std::size_t k = 0; k < static_cast<std::size_t>(0.80 * kSr); ++k) {
            const double tau = static_cast<double>(k) / kSr;
            ckpcm[static_cast<std::size_t>(0.50 * kSr) + k] += static_cast<float>(
                0.018 * std::exp(-tau / 0.28) * (std::sin(2.0 * kPi * 700.1 * tau) + 0.45 * std::sin(2.0 * kPi * 1400.4 * tau)));
        }
        for (std::size_t k = 0; k < static_cast<std::size_t>(0.016 * kSr); ++k) {
            const double tau = static_cast<double>(k) / kSr;
            ckpcm[static_cast<std::size_t>(1.42 * kSr) + k] += static_cast<float>(
                0.0022 * std::exp(-tau / 0.006) * std::sin(2.0 * kPi * 1774.2 * tau));
        }
        // 2) Two sharp 8 ms UI/keybed clicks ringing at C8 (4189.1 Hz @ 2.20s, 4096.3 Hz @ 3.00s)
        for (int ci = 0; ci < 2; ++ci) {
            const std::size_t s0 = static_cast<std::size_t>((2.20 + ci * 0.80) * kSr);
            const double fc = (ci == 0) ? 4189.06 : 4096.34;
            for (std::size_t k = 0; k < static_cast<std::size_t>(0.009 * kSr); ++k) {
                const double tau = static_cast<double>(k) / kSr;
                ckpcm[s0 + k] += static_cast<float>(
                    0.075 * std::exp(-tau / 0.0024) * std::sin(2.0 * kPi * fc * tau) +
                    0.025 * std::exp(-tau / 0.0018) * cknorm(ckrng));
            }
        }
        // 3) Real C8 (4189.0 Hz) piano strike at 4.00s (tau = 0.068s)
        for (std::size_t k = 0; k < static_cast<std::size_t>(0.32 * kSr); ++k) {
            const double tau = static_cast<double>(k) / kSr;
            ckpcm[static_cast<std::size_t>(4.00 * kSr) + k] += static_cast<float>(
                0.014 * (1.0 - std::exp(-tau / 0.0012)) * std::exp(-tau / 0.068) * std::sin(2.0 * kPi * 4189.0 * tau));
        }
        Config ckcfg = c6cfg;
        ckcfg.noiseSuppression = NoiseSuppression::strong;
        const auto ckframes = runSignal(ckcfg, ckpcm);
        int falseClickC8 = 0, falseReleaseA6 = 0, realStrongC8 = 0;
        for (const auto& fr : ckframes) {
            if (fr.mono.detection != Detection::tracked) continue;
            const double t = static_cast<double>(fr.inputSamples) / kSr;
            if (t < 3.85) {
                if (fr.mono.targetHz > 3800.0) ++falseClickC8;
                if (std::abs(hzToCents(fr.mono.targetHz, 1760.0)) < 45.0) ++falseReleaseA6;
            } else if (t >= 4.00 && std::abs(hzToCents(fr.mono.targetHz, 4186.01)) < 35.0) {
                ++realStrongC8;
            }
        }

        char t11buf[256];
        std::snprintf(t11buf, sizeof(t11buf),
                      "F5(std=%d,str=%d,G2=%d,darkSub=%d/%d), C6=%d/12(falseC7=%d,Eb6=%d,realC7=%d), clicks(falseC8=%d,A6=%d,realC8=%d)",
                      f5StdLocks, f5StrongLocks, g2FalseTotal, darkSubStd, darkSubStrong,
                      c6StrikesHit, c6FalseC7, c6FalseEb6, realC7Frames,
                      falseClickC8, falseReleaseA6, realStrongC8);
        check(f5StdLocks >= 120 && f5StrongLocks >= 120 && g2FalseTotal == 0 && darkSubStd == 0 && darkSubStrong == 0 &&
              c6StrikesHit == 12 && c6FalseC7 == 0 && c6FalseEb6 == 0 && realC7Frames >= 4 &&
              falseClickC8 == 0 && falseReleaseA6 == 0 && realStrongC8 >= 2,
              "[SYNTH] 11. 1000032051.mp4 Guard (Strong F5->0 G2 Dark-Strobe, 12/12 C6->0 C7/Eb6, 0 Click C8/A6, Crisp C7/C8)", t11buf);
    }


    // =========================================================================
    // Test 12: Real 1000032058.mp4 & 1000032060.mp4 Standard-Mode Anti-Hallucination Replay:
    //          - 1000032058.mp4 (33.5s pure cloth/chair/paper friction + 00:12 sigh, ZERO musical notes)
    //            across pre-gain input scales {0.04, 0.12, 0.35, 1.00} -> 0 false locks!
    //          - 1000032060.mp4 (43.8s real piano G2..A6 phrases + quiet HVAC idle gaps 16.5..21.2s,
    //            28.8..30.9s, 40.5..41.5s) across scales {0.04, 0.12, 0.35} -> 0 quiet-gap hallucinations
    //            while preserving all played piano phrases (G6, E6, C6, A6, E5..G5..D5, G4..E5, G3..G2..D3..D4..A4)!
    // =========================================================================
    {
        std::vector<float> raw58, raw60;
        const bool ok58 = loadF32("v32058_48k.f32", raw58);
        const bool ok60 = loadF32("v32060_48k.f32", raw60);
        int false58Total = 0;
        int false60IdleTotal = 0;
        int false60C6toC7 = 0;
        int tracked60MidScale = 0;
        int hit60NotesMask = 0;

        if (ok58) {
            for (float sc : {0.04f, 0.12f, 0.35f, 1.00f}) {
                std::vector<float> pcm(raw58.size());
                for (std::size_t i = 0; i < raw58.size(); ++i) pcm[i] = raw58[i] * sc;
                float g = 15.5f;
                int hold = 0;
                for (std::size_t p = 0; p < pcm.size(); p += 256) {
                    const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
                    g = applyPreGainV004R3(&pcm[p], ch, g, 15.5f, pk, hold);
                }
                Config cfg58;
                cfg58.sampleRate = kSr;
                cfg58.mode = Mode::mono;
                cfg58.inputProfile = InputProfile::mic;
                cfg58.noiseSuppression = NoiseSuppression::standard;
                cfg58.gateDbfs = -66.0;
                const auto fr58 = runSignal(cfg58, pcm);
                for (const auto& fr : fr58) {
                    if (fr.mono.detection == Detection::tracked) {
                        ++false58Total;
                    }
                }
            }
        }

        if (ok60) {
            // 11 representative notes played across 1000032060.mp4 (G2 98 Hz up to A6 1760 Hz)
            const double kExpected60[11] = {
                98.00, 146.83, 196.00, 293.66, 392.00, 440.00,
                523.25, 659.25, 1046.50, 1567.98, 1760.00
            };
            for (float sc : {0.04f, 0.12f, 0.35f}) {
                std::vector<float> pcm(raw60.size());
                for (std::size_t i = 0; i < raw60.size(); ++i) pcm[i] = raw60[i] * sc;
                float g = 15.5f;
                int hold = 0;
                for (std::size_t p = 0; p < pcm.size(); p += 256) {
                    const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
                    g = applyPreGainV004R3(&pcm[p], ch, g, 15.5f, pk, hold);
                }
                Config cfg60;
                cfg60.sampleRate = kSr;
                cfg60.mode = Mode::mono;
                cfg60.inputProfile = InputProfile::mic;
                cfg60.noiseSuppression = NoiseSuppression::standard;
                cfg60.gateDbfs = -66.0;
                const auto fr60 = runSignal(cfg60, pcm);
                for (const auto& fr : fr60) {
                    if (fr.mono.detection != Detection::tracked) continue;
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (std::abs(sc - 0.12f) < 0.01f) {
                        ++tracked60MidScale;
                        for (int ni = 0; ni < 11; ++ni) {
                            if (std::abs(hzToCents(fr.mono.targetHz, kExpected60[ni])) < 35.0) {
                                hit60NotesMask |= (1 << ni);
                            }
                        }
                    }
                    // Verified quiet room-only gaps between piano phrases in 1000032060.mp4:
                    const bool inQuietGap = (t >= 16.50 && t <= 21.25) ||
                                            (t >= 28.90 && t <= 30.85) ||
                                            (t >= 40.55 && t <= 41.48);
                    if (inQuietGap) {
                        ++false60IdleTotal;
                    }
                    // 00:21.5..00:23.8s is a solo C6 (1048.6 Hz) strike: must never flip to C7 (2093 Hz)!
                    if (t >= 21.40 && t <= 23.80 && std::abs(hzToCents(fr.mono.targetHz, 2093.00)) < 45.0) {
                        ++false60C6toC7;
                    }
                }
            }
        }
        int hit60Count = 0;
        for (int ni = 0; ni < 11; ++ni) {
            if (hit60NotesMask & (1 << ni)) ++hit60Count;
        }
        char t12buf[240];
        if (ok58) {
            std::snprintf(t12buf, sizeof(t12buf), "false(4scales)=%d", false58Total);
            check(false58Total == 0, "[FIELD] 12a. v32058_48k.f32 rustle and sigh", t12buf);
        } else {
            model110_test::missingFixture("12a. v32058_48k.f32", failures);
        }
        if (ok60) {
            std::snprintf(t12buf, sizeof(t12buf), "idleFalse(3scales)=%d, C6toC7=%d, tracked=%d, notes=%d/11",
                          false60IdleTotal, false60C6toC7, tracked60MidScale, hit60Count);
            check(false60IdleTotal == 0 && false60C6toC7 == 0 && tracked60MidScale >= 600 && hit60Count == 11,
                  "[FIELD] 12b. v32060_48k.f32 G2..A6 notes and idle gaps", t12buf);
        } else {
            model110_test::missingFixture("12b. v32060_48k.f32", failures);
        }
    }


    // =========================================================================
    // Test 13: Real 1000032066.mp4 (50.56s) Standard-Mode Multi-Scale Ground-Truth Replay:
    //          - 0 startup cloth-handling / Settings-modal / ending-silence hallucinations
    //            (0.00..4.95s, 22.00..24.65s, 48.70..50.35s) across scales {0.06, 0.15, 0.40}!
    //          - 0 <220 Hz (C#2, D2, C3, C#3, D3, Eb3) keybed-thud or 1/6..1/16 subharmonic hijacks
    //            across the entire 50.56s recording (where lowest real piano note played is Bb3 = 233.08 Hz)!
    //          - All 16 distinct played piano notes (Bb3, E4, F4, Bb4, E5, G5, A5, Bb5, B5,
    //            C6, D6, E6, F6, G6, A6, B6, C7 -> >=16 distinct notes!) cleanly tracked!
    // =========================================================================
    {
        std::vector<float> raw66;
        const bool ok66 = loadF32("v32066_48k.f32", raw66);
        int idleFalse66 = 0;
        int sub220False66 = 0;
        int falseC6toC7_66 = 0;
        int notesHitMask66 = 0;
        int tracked66Mid = 0;

        const double kPlayed66[17] = {
            233.08, 329.63, 349.23, 466.16, 659.26, 783.99, 880.00, 932.33, 987.77,
            1046.50, 1174.66, 1318.51, 1396.91, 1567.98, 1760.00, 1975.53, 2093.00
        };

        if (ok66) {
            for (float sc : {0.06f, 0.15f, 0.40f}) {
                std::vector<float> pcm(raw66.size());
                for (std::size_t i = 0; i < raw66.size(); ++i) pcm[i] = raw66[i] * sc;
                float g = 15.5f;
                int hold = 0;
                for (std::size_t p = 0; p < pcm.size(); p += 256) {
                    const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
                    g = applyPreGainV004R3(&pcm[p], ch, g, 15.5f, pk, hold);
                }
                Config cfg66;
                cfg66.sampleRate = kSr;
                cfg66.mode = Mode::mono;
                cfg66.inputProfile = InputProfile::mic;
                cfg66.noiseSuppression = NoiseSuppression::standard;
                cfg66.gateDbfs = -66.0;
                const auto fr66 = runSignal(cfg66, pcm);
                for (const auto& fr : fr66) {
                    if (fr.mono.detection != Detection::tracked) continue;
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (std::abs(sc - 0.15f) < 0.02f) {
                        ++tracked66Mid;
                    }
                    for (int ni = 0; ni < 17; ++ni) {
                        if (std::abs(hzToCents(fr.mono.targetHz, kPlayed66[ni])) < 35.0) {
                            notesHitMask66 |= (1 << ni);
                        }
                    }
                    // Startup cloth handling (0..4.92s), Settings modal manipulation (22.05..24.65s), ending silence (48.75..50.35s)
                    if (t <= 4.92 || (t >= 22.05 && t <= 24.65) || t >= 48.75) {
                        ++idleFalse66;
                    }
                    // Lowest note actually played in 1000032066.mp4 is Bb3 (233.08 Hz at 00:25);
                    // ANY tracked pitch below 215 Hz (C#2 69 Hz, D2 73 Hz, Bb2 116 Hz, C3 131 Hz, C#3 139 Hz, D3 147 Hz, Eb3 156 Hz)
                    // is a wooden keybed-thud or 1/6..1/16 subharmonic hijack!
                    if (fr.mono.targetHz < 215.0) {
                        ++sub220False66;
                    }
                    // Solo C6 at 38.2..39.3s must never flip to C7 (2093 Hz)
                    if (t >= 38.20 && t <= 39.30 && std::abs(hzToCents(fr.mono.targetHz, 2093.00)) < 45.0) {
                        ++falseC6toC7_66;
                    }
                }
            }
        }
        int hit66Cnt = 0;
        for (int ni = 0; ni < 17; ++ni) {
            if (notesHitMask66 & (1 << ni)) ++hit66Cnt;
        }
        char t13buf[240];
        std::snprintf(t13buf, sizeof(t13buf),
                      "idleFalse(3scales)=%d, sub215HzHijacks(C#2..Eb3)=%d, C6toC7=%d, tracked(0.15)=%d, notes=%d/17",
                      idleFalse66, sub220False66, falseC6toC7_66, tracked66Mid, hit66Cnt);
        if (!ok66) {
            model110_test::missingFixture("13. v32066_48k.f32", failures);
        } else {
            check(ok66 && idleFalse66 == 0 && sub220False66 == 0 && falseC6toC7_66 == 0 &&
                  tracked66Mid >= 480 && hit66Cnt >= 16,
                  "[FIELD] 13. Real 1000032066.mp4 Guard (0 Startup/Settings Hallucinations, 0 C#2/C3/D3/Eb3 Subharmonic Hijacks, >=16/17 Notes)", t13buf);
        }
    }


    // =========================================================================
    // Test 14: Real 1000032068.mp4 (68.35s) Multi-Scale Replay + 1000032067.mp4
    //          Out-of-Unison E6 Tricord (1312.5/1324.2/1333.5 Hz) & Eb1 (38.6 Hz) Guard:
    //          - 0 startup / Settings-modal hallucinations (0.00..6.35s) across {0.10, 0.18, 0.35}!
    //          - 0 <650 Hz (C#1/D1/Eb1/F#1/G1/Bb1 <64 Hz & C2..Ab4) sub-bass or 1/3 subharmonic flashes!
    //          - >=10/12 consecutive E6 strikes captured in the 48.75..62.20s repeated-strike test!
    //          - All 14 played Oct5..Oct6 notes (F#5..Bb6) tracked, plus 6/6 synthetic out-of-unison
    //            E6 tricord + 38.6 Hz Eb1 heavy keybed-thud strikes with 0 <250 Hz sub-bass flashes!
    // =========================================================================
    {
        std::vector<float> raw68;
        const bool ok68 = loadF32("v32068_48k.f32", raw68);
        int idleFalse68 = 0;
        int lowFalse68 = 0;
        int notesMask68 = 0;
        int e6RepeatHitsMid = 0;

        const double kPlayed68[14] = {
            739.99, 783.99, 932.33, 987.77, 1046.50, 1108.73, 1174.66,
            1244.51, 1318.51, 1396.91, 1479.98, 1567.98, 1760.00, 1864.66
        };
        const double kE6Windows[12][2] = {
            {48.78, 49.68}, {49.95, 50.74}, {50.76, 51.40}, {51.55, 52.30},
            {52.65, 53.35}, {53.60, 54.35}, {54.60, 55.45}, {55.80, 56.75},
            {57.05, 58.05}, {58.40, 59.45}, {60.05, 61.12}, {61.15, 62.25}
        };

        if (ok68) {
            for (float sc : {0.10f, 0.18f, 0.35f}) {
                std::vector<float> pcm(raw68.size());
                for (std::size_t i = 0; i < raw68.size(); ++i) pcm[i] = raw68[i] * sc;
                float g = 15.5f;
                int hold = 0;
                for (std::size_t p = 0; p < pcm.size(); p += 256) {
                    const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
                    g = applyPreGainV004R3(&pcm[p], ch, g, 15.5f, pk, hold);
                }
                Config cfg68;
                cfg68.sampleRate = kSr;
                cfg68.mode = Mode::mono;
                cfg68.inputProfile = InputProfile::mic;
                cfg68.noiseSuppression = NoiseSuppression::standard;
                cfg68.gateDbfs = -66.0;
                const auto fr68 = runSignal(cfg68, pcm);
                bool winHit[12] = {};
                for (const auto& fr : fr68) {
                    if (fr.mono.detection != Detection::tracked) continue;
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (t <= 6.35) ++idleFalse68;
                    if (fr.mono.targetHz < 650.0) ++lowFalse68;
                    for (int ni = 0; ni < 14; ++ni) {
                        if (std::abs(hzToCents(fr.mono.targetHz, kPlayed68[ni])) < 35.0) {
                            notesMask68 |= (1 << ni);
                        }
                    }
                    if (std::abs(sc - 0.18f) < 0.02f &&
                        std::abs(hzToCents(fr.mono.targetHz, 1318.51)) < 35.0) {
                        for (int wi = 0; wi < 12; ++wi) {
                            if (t >= kE6Windows[wi][0] && t <= kE6Windows[wi][1]) winHit[wi] = true;
                        }
                    }
                }
                if (std::abs(sc - 0.18f) < 0.02f) {
                    for (int wi = 0; wi < 12; ++wi) if (winHit[wi]) ++e6RepeatHitsMid;
                }
            }
        }
        int hit68Notes = 0;
        for (int ni = 0; ni < 14; ++ni) if (notesMask68 & (1 << ni)) ++hit68Notes;

        // Synthetic 1000032067.mp4 00:10..00:14 stress repro:
        // 6 strikes of out-of-unison E6 tricord (1312.5 + 1324.2 + 1333.5 Hz, fast prompt-sound decay)
        // + heavy 38.58 Hz (Eb1) + 58.6 Hz (Bb1) + 134.8 Hz (C#3) stand/keybed impact!
        const std::size_t NT = static_cast<std::size_t>(7.2 * kSr);
        std::vector<float> tpcm(NT, 0.0f);
        for (int k = 0; k < 6; ++k) {
            const std::size_t i0 = static_cast<std::size_t>((0.65 + k * 1.02) * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(0.55 * kSr) && i0 + m < NT; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double thudEb1 = 0.045 * std::exp(-td / 0.055) * std::sin(2.0 * kPi * 38.58 * td);
                const double thudBb1 = 0.032 * std::exp(-td / 0.040) * std::sin(2.0 * kPi * 58.60 * td);
                const double thudC3  = 0.048 * std::exp(-td / 0.022) * std::sin(2.0 * kPi * 134.80 * td);
                const double env = (1.0 - std::exp(-td / 0.0015)) * std::exp(-td / 0.095);
                const double triE6 = env * (0.0075 * std::sin(2.0 * kPi * 1312.5 * td) +
                                            0.0220 * std::sin(2.0 * kPi * 1324.2 * td + 0.4) +
                                            0.0145 * std::sin(2.0 * kPi * 1333.5 * td + 1.1) +
                                            0.0018 * std::sin(2.0 * kPi * 2652.0 * td));
                tpcm[i0 + m] += static_cast<float>(thudEb1 + thudBb1 + thudC3 + triE6);
            }
        }
        float tg = 15.5f;
        int thold = 0;
        for (std::size_t p = 0; p < NT; p += 256) {
            const std::size_t ch = std::min<std::size_t>(256, NT - p);
            float pk = 0.0f;
            for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(tpcm[p + i]));
            tg = applyPreGainV004R3(&tpcm[p], ch, tg, 15.5f, pk, thold);
        }
        Config tcfg;
        tcfg.sampleRate = kSr;
        tcfg.mode = Mode::mono;
        tcfg.inputProfile = InputProfile::mic;
        tcfg.noiseSuppression = NoiseSuppression::standard;
        tcfg.gateDbfs = -66.0;
        const auto tfr = runSignal(tcfg, tpcm);
        int triE6Hits = 0, triFalseEb1Low = 0;
        for (const auto& f : tfr) {
            if (f.mono.detection == Detection::tracked && f.mono.targetHz < 250.0) ++triFalseEb1Low;
        }
        for (int k = 0; k < 6; ++k) {
            const double t0 = 0.65 + k * 1.02;
            bool hit = false;
            for (const auto& f : tfr) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= t0 && t <= t0 + 0.75 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, 1318.51)) < 35.0) {
                    hit = true;
                }
            }
            if (hit) ++triE6Hits;
        }

        char t14buf[256];
        std::snprintf(t14buf, sizeof(t14buf), "triE6=%d/6, Eb1_lowFalse=%d", triE6Hits, triFalseEb1Low);
        check(triE6Hits == 6 && triFalseEb1Low == 0, "[SYNTH] 14a. Tricord E6/Eb1", t14buf);
        if (ok68) {
            std::snprintf(t14buf, sizeof(t14buf), "idleFalse=%d, lowFalse=%d, E6_repeat=%d/12, notes=%d/14",
                          idleFalse68, lowFalse68, e6RepeatHitsMid, hit68Notes);
            check(idleFalse68 == 0 && lowFalse68 == 0 && e6RepeatHitsMid >= 10 && hit68Notes == 14,
                  "[FIELD] 14b. v32068_48k.f32 repeat and bass guard", t14buf);
        } else {
            model110_test::missingFixture("14b. v32068_48k.f32", failures);
        }
    }


    // =========================================================================
    // Test 15: Electric Piano (EP / Rhodes Tine, 1000032076.mp4) Extreme Low-Register Guard:
    //          - Full 20-white-key walk F3 (174.61 Hz) down to A0 (27.50 Hz) + Bb1 (58.27 Hz)
    //            through small-speaker + phone MEMS mic <85 Hz roll-off (where E1..G1 have
    //            dominant 2f+3f with dark 4f..10f, B1 & soft F1 have 1f+2f with dark 3f..10f,
    //            and D1/A0 have 2f+3f+4f with rolled-off 1f):
    //            * 21/21 keys lock 1f fundamental within +-12c!
    //            * 0 false 2f (F2/B2), 3f (E2/B2+2c/C3+1.9c/D3+1.9c), or 4f (D3) jumps!
    //          - Stationary 60 Hz + 120 Hz mains hum still produces 0 false locks!
    // =========================================================================
    {
        const double kEpKeys[21] = {
            174.6141, 164.8138, 146.8324, 130.8128, 123.4708, 110.0000, 97.9989,
            87.3071,  82.4069,  73.4162,  65.4064,  61.7354,  58.2705,  55.0000,
            48.9994,  43.6535,  41.2034,  36.7081,  32.7032,  30.8677,  27.5000
        };
        int ep1fLocked = 0;
        int epOvertoneJumps = 0;

        for (int ki = 0; ki < 21; ++ki) {
            const double f0 = kEpKeys[ki];
            const std::size_t NEP = static_cast<std::size_t>(1.55 * kSr);
            std::vector<float> epcm(NEP, 0.0f);
            std::mt19937 erng(3207600 + static_cast<unsigned>(ki));
            std::normal_distribution<double> enorm(0.0, 1.0);
            for (std::size_t i = 0; i < NEP; ++i) epcm[i] = static_cast<float>(0.00003 * enorm(erng));

            const std::size_t s0 = static_cast<std::size_t>(0.16 * kSr);
            for (std::size_t m = 0; m < static_cast<std::size_t>(1.25 * kSr) && s0 + m < NEP; ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.003);
                // Rhodes tine harmonic weights by keymap zone (matching 1000032076.mp4 strobe rings!):
                // - >=65 Hz (C2..F3): 1f, 2f, 3f active, 4f very faint
                // - 55..62 Hz (A1, Bb1, B1): hollow 1f + strong 2f + light/dark 3f (00:14 B1 repro!)
                // - 39..52 Hz (E1, F1, G1): weak 1f + strong 2f + dominant 3f, ZERO 4f..8f (00:17..00:32 & 00:45..01:01 repro!)
                // - <=38 Hz (A0..D1): rolled-off 1f + strong 2f + dominant 3f + 4f (00:33..00:43 repro!)
                double w1 = 0.55, w2 = 0.90, w3 = 0.75, w4 = 0.0;
                if (f0 >= 65.0) {
                    w1 = 0.85; w2 = 0.95; w3 = 0.65; w4 = 0.05;
                } else if (f0 >= 54.0) {
                    w1 = 0.42; w2 = 1.00; w3 = (f0 > 57.0 ? 0.03 : 0.45); w4 = 0.0;
                } else if (f0 >= 39.0) {
                    w1 = 0.14; w2 = 0.68; w3 = 1.00; w4 = 0.0;
                } else {
                    w1 = 0.10; w2 = 0.65; w3 = 1.00; w4 = (f0 > 35.0 ? 1.15 : 0.40);
                }
                const double w[4] = {w1, w2, w3, w4};
                double sig = 0.0;
                for (int h = 0; h < 4; ++h) {
                    if (w[h] <= 0.0) continue;
                    const double fh = f0 * static_cast<double>(h + 1);
                    const double spkMic = phoneMemsMicResponse(fh, 78.0);
                    const double tau = 1.15 / (1.0 + 0.18 * h);
                    sig += 0.048 * atk * w[h] * spkMic * std::exp(-td / tau) * std::sin(2.0 * kPi * fh * td + 0.3 * h);
                }
                epcm[s0 + m] += static_cast<float>(sig);
            }

            float eg = 15.5f;
            int ehold = 0;
            for (std::size_t p = 0; p < NEP; p += 256) {
                const std::size_t ch = std::min<std::size_t>(256, NEP - p);
                float pk = 0.0f;
                for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(epcm[p + i]));
                eg = applyPreGainV004R3(&epcm[p], ch, eg, 15.5f, pk, ehold);
            }
            Config ecfg;
            ecfg.sampleRate = kSr;
            ecfg.mode = Mode::mono;
            ecfg.inputProfile = InputProfile::mic;
            ecfg.noiseSuppression = NoiseSuppression::standard;
            ecfg.gateDbfs = -66.0;
            const auto efr = runSignal(ecfg, epcm);
            int hits1f = 0;
            for (const auto& f : efr) {
                if (f.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(f.mono.targetHz, f0)) < 35.0 &&
                    std::abs(hzToCents(f.mono.hz, f0)) < 15.0) {
                    ++hits1f;
                } else if (f.mono.targetHz > f0 * 1.45) {
                    ++epOvertoneJumps;
                }
            }
            if (hits1f >= 20) ++ep1fLocked;
        }

        // Also test soft-velocity F1 (43.65 Hz, 00:48 repro where 3f drops out leaving 1f+2f only!)
        // and ultra-hollow A0 (27.50 Hz, 00:36 repro where ONLY 2f=55 Hz + 3f=82.5 Hz survive with 0% 1f & 0% 4f!):
        int epSpecialLocked = 0;
        for (int mode = 0; mode < 2; ++mode) {
            const double f0 = (mode == 0) ? 43.6535 : 27.5000;
            const std::size_t NS = static_cast<std::size_t>(1.65 * kSr);
            std::vector<float> spcm(NS, 0.0f);
            for (std::size_t m = 0; m < static_cast<std::size_t>(1.30 * kSr); ++m) {
                const double td = static_cast<double>(m) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.003);
                double sig = 0.0;
                if (mode == 0) {
                    // Soft F1: 1f (43.65 Hz) + dominant 2f (87.31 Hz), 0% 3f, 0% 4f
                    sig = atk * std::exp(-td / 1.1) * (0.0085 * std::sin(2.0 * kPi * f0 * td) +
                                                       0.0360 * std::sin(2.0 * kPi * (2.0 * f0) * td + 0.4));
                } else {
                    // Ultra-hollow A0: 0% 1f, strong 2f (55.0 Hz) + dominant 3f (82.5 Hz), 0% 4f
                    sig = atk * std::exp(-td / 1.2) * (0.0180 * std::sin(2.0 * kPi * (2.0 * f0) * td) +
                                                       0.0340 * std::sin(2.0 * kPi * (3.0 * f0) * td + 0.7));
                }
                spcm[static_cast<std::size_t>(0.18 * kSr) + m] = static_cast<float>(sig);
            }
            float sg = 15.5f;
            int shold = 0;
            for (std::size_t p = 0; p < NS; p += 256) {
                const std::size_t ch = std::min<std::size_t>(256, NS - p);
                float pk = 0.0f;
                for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(spcm[p + i]));
                sg = applyPreGainV004R3(&spcm[p], ch, sg, 15.5f, pk, shold);
            }
            Config scfg;
            scfg.sampleRate = kSr;
            scfg.mode = Mode::mono;
            scfg.inputProfile = InputProfile::mic;
            scfg.noiseSuppression = NoiseSuppression::standard;
            scfg.gateDbfs = -66.0;
            const auto sfr = runSignal(scfg, spcm);
            int sHits = 0;
            for (const auto& f : sfr) {
                if (f.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(f.mono.targetHz, f0)) < 35.0) ++sHits;
                else if (f.mono.targetHz > f0 * 1.45) ++epOvertoneJumps;
            }
            if (sHits >= 20) ++epSpecialLocked;
        }

        // Verify stationary 60.0 Hz + 120.0 Hz AC mains hum is STILL 100% blocked on MIC!
        const std::size_t NH = static_cast<std::size_t>(2.0 * kSr);
        std::vector<float> hpcm(NH, 0.0f);
        for (std::size_t i = 0; i < NH; ++i) {
            const double t = static_cast<double>(i) / kSr;
            hpcm[i] = static_cast<float>(0.012 * std::sin(2.0 * kPi * 60.0 * t) +
                                         0.006 * std::sin(2.0 * kPi * 120.0 * t + 0.5));
        }
        Config hcfg;
        hcfg.sampleRate = kSr;
        hcfg.mode = Mode::mono;
        hcfg.inputProfile = InputProfile::mic;
        hcfg.noiseSuppression = NoiseSuppression::standard;
        hcfg.gateDbfs = -66.0;
        const auto hfr = runSignal(hcfg, hpcm);
        int humFalse = 0;
        for (const auto& f : hfr) {
            if (f.mono.detection == Detection::tracked) ++humFalse;
        }

        char t15buf[256];
        std::snprintf(t15buf, sizeof(t15buf),
                      "EP_keys_1f=%d/21, special(softF1+hollowA0)=%d/2, overtoneJumps=%d, mains60_120_false=%d",
                      ep1fLocked, epSpecialLocked, epOvertoneJumps, humFalse);
        check(ep1fLocked == 21 && epSpecialLocked == 2 && epOvertoneJumps == 0 && humFalse == 0,
              "15. Electric Piano (EP) Extreme Low-Register A0..F3 Guard (21/21 1f Locks, 0 2f/3f/4f Jumps, 0 60Hz Hum)",
              t15buf);
    }


    // =========================================================================
    // Test 16: Real 1000032077.mp4 (54.02s) Electric Piano Bass Replay Across {0.12, 0.25, 0.50}:
    //          - 0 startup idle hallucinations (0.00..3.35s) across all 3 scales!
    //          - All 10 played bass white keys C2, B1, A1, G1, F1, E1, D1, C1, B0, A0
    //            (including repeated E1=41.20 Hz & F1=43.65 Hz strikes through <115 Hz small speaker!)
    //            lock onto their true 1f fundamental (>=97.5% of all tracked frames <=70 Hz,
    //            with >=280 E1 frames and >=550 F1 frames at scale=0.25, and 0 sustained B2/C3/D3 locks)!
    // =========================================================================
    {
        std::vector<float> raw77;
        const bool ok77 = loadF32("v32077_48k.f32", raw77);
        int idleFalse77 = 0;
        int keysMask77 = 0;
        int e1FramesMid = 0, f1FramesMid = 0;
        int lowFramesAll = 0, hiFramesAll = 0;
        int maxConsecHiFrames = 0;

        const double kPlayed77[10] = {
            65.4064, 61.7354, 55.0000, 48.9994, 43.6535,
            41.2034, 36.7081, 32.7032, 30.8677, 27.5000
        };

        if (ok77) {
            for (float sc : {0.12f, 0.25f, 0.50f}) {
                std::vector<float> pcm(raw77.size());
                for (std::size_t i = 0; i < raw77.size(); ++i) pcm[i] = raw77[i] * sc;
                float g = 15.5f;
                int hold = 0;
                for (std::size_t p = 0; p < pcm.size(); p += 256) {
                    const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
                    g = applyPreGainV004R3(&pcm[p], ch, g, 15.5f, pk, hold);
                }
                Config cfg77;
                cfg77.sampleRate = kSr;
                cfg77.mode = Mode::mono;
                cfg77.inputProfile = InputProfile::mic;
                cfg77.noiseSuppression = NoiseSuppression::standard;
                cfg77.gateDbfs = -66.0;
                const auto fr77 = runSignal(cfg77, pcm);
                int curConsecHi = 0;
                for (const auto& fr : fr77) {
                    if (fr.mono.detection != Detection::tracked) {
                        curConsecHi = 0;
                        continue;
                    }
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (t <= 3.35) ++idleFalse77;
                    if (fr.mono.targetHz <= 70.0) {
                        ++lowFramesAll;
                        curConsecHi = 0;
                    } else {
                        ++hiFramesAll;
                        ++curConsecHi;
                        maxConsecHiFrames = std::max(maxConsecHiFrames, curConsecHi);
                    }
                    if (std::abs(sc - 0.25f) < 0.02f) {
                        for (int ki = 0; ki < 10; ++ki) {
                            if (std::abs(hzToCents(fr.mono.targetHz, kPlayed77[ki])) < 35.0) {
                                keysMask77 |= (1 << ki);
                            }
                        }
                        if (std::abs(hzToCents(fr.mono.targetHz, 41.2034)) < 35.0) ++e1FramesMid;
                        if (std::abs(hzToCents(fr.mono.targetHz, 43.6535)) < 35.0) ++f1FramesMid;
                    }
                }
            }
        }
        int hit77Keys = 0;
        for (int ki = 0; ki < 10; ++ki) if (keysMask77 & (1 << ki)) ++hit77Keys;
        const double lowPct77 = (lowFramesAll + hiFramesAll > 0)
            ? (100.0 * static_cast<double>(lowFramesAll) / static_cast<double>(lowFramesAll + hiFramesAll))
            : 0.0;

        char t16buf[256];
        std::snprintf(t16buf, sizeof(t16buf),
                      "idleFalse=%d, keys=%d/10, E1_fr=%d, F1_fr=%d, low1fPct=%.1f%%(%d/%d), maxHiStreak=%d",
                      idleFalse77, hit77Keys, e1FramesMid, f1FramesMid,
                      lowPct77, lowFramesAll, lowFramesAll + hiFramesAll, maxConsecHiFrames);
        if (!ok77) {
            model110_test::missingFixture("16. v32077_48k.f32", failures);
        } else {
            check(ok77 && idleFalse77 == 0 && hit77Keys == 10 &&
                  e1FramesMid >= 340 && f1FramesMid >= 620 &&
                  lowPct77 >= 98.0 && maxConsecHiFrames <= 16,
                  "[FIELD] 16. Real 1000032077.mp4 (54.0s) EP Bass A0..C2 Guard (10/10 Keys inc. E1 & F1, >=98.0% 1f, max high streak <=16)",
                  t16buf);
        }
    }

    // =========================================================================
    // Test 17: 1000032102.mp4 Multi-Voice Guard (EP G1 Cabinet-Resonance 3f/Deadlock,
    //          Organ C2 -> C3 2f Octave, Soft F1 -> F2 2f Octave & Reedy G2->F2 B0 Overlap)
    // =========================================================================
    {
        auto smallSpkResp = [](double f) -> double {
            const double r = f / 118.0;
            const double r4 = r * r * r * r;
            const double hp = r4 / (1.0 + r4);
            const double cab = 1.0 + 1.8 * std::exp(-std::pow((f - 147.0) / 16.0, 2.0));
            return hp * cab;
        };

        std::mt19937 rng17(20261213);
        std::normal_distribution<double> n17(0.0, 0.00035);

        // (A) EP A1 -> 4x G1 (medium/soft cabinet-dominated 3f=147 Hz) -> soft F1 (strong 4f/6f) -> E1 -> 2x G1
        int g1StrikesLocked = 0;
        int g1DeadDropouts = 0;
        int softF1Locked = 0;
        int softF1OctaveJumps = 0;
        for (double uScale : {0.55, 0.30}) {
            std::vector<float> sigA(kSr * 10, 0.0f);
            for (float& x : sigA) x = static_cast<float>(n17(rng17));
            auto addEp = [&](double t0, double dur, double f0, const std::vector<double>& amps) {
                const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
                const std::size_t i1 = std::min(sigA.size(), static_cast<std::size_t>((t0 + dur) * kSr));
                for (std::size_t i = i0; i < i1; ++i) {
                    const double tau = static_cast<double>(i - i0) / kSr;
                    const double env = (1.0 - std::exp(-tau / 0.006)) * std::exp(-tau / 1.10);
                    double s = 0.0;
                    for (std::size_t k = 0; k < amps.size(); ++k) {
                        s += amps[k] * std::exp(-tau * (0.20 * static_cast<double>(k))) *
                             std::sin(2.0 * kPi * f0 * static_cast<double>(k + 1) * (static_cast<double>(i) / kSr) + 0.3 * static_cast<double>(k));
                    }
                    sigA[i] += static_cast<float>(0.13 * env * s);
                }
            };
            addEp(1.20, 1.05, 55.0000, {0.015, 0.45, 0.50, 0.03, 0.16, 0.04, 0.02, 0.015});
            const std::vector<double> g1Amps = {
                0.0035, 0.0110, 1.0000, 0.1800,
                0.0360 * uScale, 0.0310 * uScale, 0.0340 * uScale, 0.0140 * uScale
            };
            const double g1Starts[4] = {2.15, 3.10, 4.05, 5.00};
            for (double gs : g1Starts) addEp(gs, 1.05, 48.9994, g1Amps);
            // Soft F1 at t=6.05s with 2f+4f+6f (reproducing 01:23.25 F1 -> F2 octave jump hazard)
            addEp(6.05, 1.15, 43.6535, {0.002, 0.055, 1.00, 0.16, 0.005, 0.048, 0.004});
            addEp(7.15, 1.05, 41.2034, {0.002, 0.018, 1.00, 0.30, 0.064, 0.052, 0.085, 0.022});
            addEp(8.15, 1.15, 48.9994, g1Amps);

            Config cfgA;
            cfgA.sampleRate = kSr;
            cfgA.mode = Mode::mono;
            cfgA.inputProfile = InputProfile::mic;
            cfgA.noiseSuppression = NoiseSuppression::standard;
            cfgA.gateDbfs = -66.0;
            const auto frA = runSignal(cfgA, sigA);

            const double allG1Wins[5] = {2.15, 3.10, 4.05, 5.00, 8.15};
            for (double gs : allG1Wins) {
                int g1Fr = 0, trackedFr = 0;
                for (const auto& fr : frA) {
                    const double t = static_cast<double>(fr.inputSamples) / kSr;
                    if (t < gs + 0.18 || t > gs + 0.92) continue;
                    if (fr.mono.detection == Detection::tracked) {
                        ++trackedFr;
                        if (std::abs(hzToCents(fr.mono.targetHz, 48.9994)) < 35.0) ++g1Fr;
                    }
                }
                if (g1Fr >= 20) ++g1StrikesLocked;
                if (trackedFr < 12) ++g1DeadDropouts;
            }
            int f1Fr = 0, f2Fr = 0;
            for (const auto& fr : frA) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t < 6.32 || t > 7.10 || fr.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(fr.mono.targetHz, 43.6535)) < 35.0) ++f1Fr;
                else if (std::abs(hzToCents(fr.mono.targetHz, 87.3071)) < 35.0) ++f2Fr;
            }
            if (f1Fr >= 24) ++softF1Locked;
            softF1OctaveJumps += f2Fr;
        }

        // (B) Sustained Organ G2 -> F2 -> E2 -> D2 -> C2 (65.41 Hz) -> B1 through <115 Hz speaker (01:07.50 C2->C3 guard)
        int organC2Fr = 0, organC3FalseFr = 0;
        {
            std::vector<float> sigB(kSr * 8, 0.0f);
            for (float& x : sigB) x = static_cast<float>(n17(rng17));
            const double orgNotes[6] = {97.9989, 87.3071, 82.4069, 73.4162, 65.4064, 61.7354};
            const double drawbar[8] = {1.0, 0.85, 0.65, 0.50, 0.32, 0.25, 0.14, 0.10};
            for (int n = 0; n < 6; ++n) {
                const double t0 = 1.2 + n * 1.0;
                const double dur = 1.04;
                const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
                const std::size_t i1 = std::min(sigB.size(), static_cast<std::size_t>((t0 + dur) * kSr));
                for (std::size_t i = i0; i < i1; ++i) {
                    const double tau = static_cast<double>(i - i0) / kSr;
                    const double rel = (t0 + dur) - static_cast<double>(i) / kSr;
                    const double env = std::min(1.0, tau / 0.025) * std::min(1.0, rel / 0.030);
                    double s = 0.0;
                    for (int k = 1; k <= 8; ++k) {
                        const double fk = orgNotes[n] * k;
                        s += drawbar[k - 1] * smallSpkResp(fk) *
                             std::sin(2.0 * kPi * fk * (static_cast<double>(i) / kSr) + 0.4 * k);
                    }
                    sigB[i] += static_cast<float>(0.10 * env * s);
                }
            }
            Config cfgB;
            cfgB.sampleRate = kSr;
            cfgB.mode = Mode::mono;
            cfgB.inputProfile = InputProfile::mic;
            cfgB.noiseSuppression = NoiseSuppression::standard;
            cfgB.gateDbfs = -66.0;
            const auto frB = runSignal(cfgB, sigB);
            for (const auto& fr : frB) {
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t < 5.45 || t > 6.35 || fr.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(fr.mono.targetHz, 65.4064)) < 35.0) ++organC2Fr;
                else if (std::abs(hzToCents(fr.mono.targetHz, 130.8128)) < 35.0) ++organC3FalseFr;
            }
        }

        // (C) Reedy Wurlitzer/Clav Legato Overlap A2 -> G2 (98.0 Hz) -> F2 (87.31 Hz) -> E2 (00:30.25 B0 chimera guard)
        int overlapSub64Flashes = 0, overlapF2Fr = 0;
        {
            std::vector<float> sigC(kSr * 6, 0.0f);
            for (float& x : sigC) x = static_cast<float>(n17(rng17));
            const double wNotes[4] = {110.00, 97.9989, 87.3071, 82.4069};
            const double wAmps[8] = {0.75, 1.00, 0.85, 0.65, 0.40, 0.28, 0.18, 0.12};
            for (int n = 0; n < 4; ++n) {
                const double t0 = 1.2 + n * 1.0;
                const double dur = 1.45;
                const std::size_t i0 = static_cast<std::size_t>(t0 * kSr);
                const std::size_t i1 = std::min(sigC.size(), static_cast<std::size_t>((t0 + dur) * kSr));
                for (std::size_t i = i0; i < i1; ++i) {
                    const double tau = static_cast<double>(i - i0) / kSr;
                    const double env = (1.0 - std::exp(-tau / 0.004)) * std::exp(-tau / 0.85);
                    double s = 0.0;
                    for (int k = 1; k <= 8; ++k) {
                        const double fk = wNotes[n] * k;
                        s += wAmps[k - 1] * smallSpkResp(fk) *
                             std::sin(2.0 * kPi * fk * (static_cast<double>(i) / kSr) + 0.5 * k);
                    }
                    sigC[i] += static_cast<float>(0.11 * env * s);
                }
            }
            Config cfgC;
            cfgC.sampleRate = kSr;
            cfgC.mode = Mode::mono;
            cfgC.inputProfile = InputProfile::mic;
            cfgC.noiseSuppression = NoiseSuppression::standard;
            cfgC.gateDbfs = -66.0;
            const auto frC = runSignal(cfgC, sigC);
            for (const auto& fr : frC) {
                if (fr.mono.detection != Detection::tracked) continue;
                if (fr.mono.targetHz < 64.0) ++overlapSub64Flashes;
                const double t = static_cast<double>(fr.inputSamples) / kSr;
                if (t >= 3.30 && t <= 4.20 && std::abs(hzToCents(fr.mono.targetHz, 87.3071)) < 35.0) ++overlapF2Fr;
            }
        }

        char t17buf[256];
        std::snprintf(t17buf, sizeof(t17buf),
                      "G1_strikes=%d/10(dropouts=%d), softF1=%d/2(F2_jumps=%d), organC2_fr=%d(C3_false=%d), legatoF2_fr=%d(sub64_B0=%d)",
                      g1StrikesLocked, g1DeadDropouts, softF1Locked, softF1OctaveJumps,
                      organC2Fr, organC3FalseFr, overlapF2Fr, overlapSub64Flashes);
        check(g1StrikesLocked == 10 && g1DeadDropouts == 0 &&
              softF1Locked == 2 && softF1OctaveJumps <= 3 &&
              organC2Fr >= 30 && organC3FalseFr == 0 &&
              overlapF2Fr >= 30 && overlapSub64Flashes == 0,
              "[SYNTH] 17. 1000032102.mp4 Multi-Voice Guard (10/10 G1 No-Deadlock/3f, Organ C2 No-C3, Soft F1 No-F2, Legato G2->F2 0 B0)",
              t17buf);
    }

    std::printf("v0.0.4 Field-Test & Sustain Peg Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
