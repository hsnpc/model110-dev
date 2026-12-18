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

// Exact replica of android_jni_bridge.cpp's applySmoothPreGainBlock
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

// 4th-order (-24 dB/oct) phone MEMS mic acoustic high-pass response magnitude at frequency f
double phoneMemsMicResponse(double f, double cutoffHz) {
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

}  // namespace

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Hard-Plucked 6E2 (82.41 Hz) at Exact 1/5 Soundhole Node (5f & 10f = 0.0!)
    //         + Steep <105 Hz Phone MEMS Roll-Off (1f < 1.8% of 3f!)
    //         + +40c Fast Attack Tension Pitch-Stretch Glide
    //         + Continuous 30.35 Hz Room Wave + Preceding B3 (246.94 Hz) Release!
    //         (Directly tests Video 6 1:28-1:40 6x repeated hard 6E2 plucks!)
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 15;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(20266201);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        double roomPh = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            const double fRoom = 30.35 + 0.07 * std::sin(2.0 * kPi * 0.23 * t);
            roomPh += 2.0 * kPi * fRoom / kSr;
            pcm[n] = static_cast<float>(0.0110 * std::sin(roomPh) + lp * 0.00030 + w * 0.00012);
        }

        // First pluck 2B3 (246.94 Hz = 3*82.31 Hz!) at t=0.4s..1.8s so releaseAnchorHz_ holds 246.94 Hz!
        {
            double ph1 = 0.0, ph2 = 0.0;
            const std::size_t s0 = static_cast<std::size_t>(0.40 * kSr);
            for (std::size_t kN = 0; kN < static_cast<std::size_t>(1.50 * kSr); ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double env = (1.0 - std::exp(-td / 0.002)) * std::exp(-td / 0.42);
                ph1 += 2.0 * kPi * 246.94 / kSr;
                ph2 += 2.0 * kPi * 494.10 / kSr;
                pcm[s0 + kN] += static_cast<float>(0.025 * env * (0.45 * std::sin(ph1) + 1.00 * std::sin(ph2)));
            }
        }

        // Then 6 consecutive HARD 6E2 plucks picked at x = L/5 (sin(k*pi/5) -> 5f = 0, 10f = 0!)
        // every 2.0 seconds from t = 2.2s to 12.2s, with +40c initial tension stretch!
        const double f0True = 82.4069; // 0.0c true steady fundamental
        for (int p = 0; p < 6; ++p) {
            const std::size_t s0 = static_cast<std::size_t>((2.20 + p * 2.00) * kSr);
            std::array<double, 10> ph{};
            for (std::size_t kN = 0; kN < static_cast<std::size_t>(1.85 * kSr) && (s0 + kN) < N; ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.0018);
                // Hard pluck +40c tension stretch relaxing with 85 ms time constant
                const double stretchCents = 40.0 * std::exp(-td / 0.085);
                const double glideMul = std::exp2(stretchCents / 1200.0);
                // Initial 8 ms pick-impact click
                const double click = (td < 0.008) ? (0.045 * std::exp(-td / 0.002) * std::sin(2.0 * kPi * 1450.0 * td)) : 0.0;
                double sig = click;
                for (int h = 0; h < 10; ++h) {
                    const int k = h + 1;
                    // Exact physical plucking node factor at x = L/5: sin(k * pi / 5) -> 0 for k=5, 10!
                    const double pickNode = std::abs(std::sin(k * kPi / 5.0));
                    if (pickNode < 1e-4) continue;
                    // Hard pluck excites upper partials strongly; acoustic top-plate boosts 3f (247 Hz)
                    const double topPlate = (k == 3) ? 2.40 : ((k == 2) ? 1.15 : ((k == 4) ? 1.05 : (1.0 / std::pow(k, 0.55))));
                    const double micResp = phoneMemsMicResponse(f0True * k, 112.0); // 1f (82.4 Hz) crushed to 0.13 * 0.58 -> <1.8% of 3f!
                    const double stiff = std::exp2((0.90 * (k * k - 1.0)) / 1200.0);
                    const double fk = f0True * k * stiff * glideMul;
                    const double tau = 1.15 / (1.0 + 0.20 * h);
                    ph[h] += 2.0 * kPi * fk / kSr;
                    sig += 0.065 * atk * pickNode * topPlate * micResp * std::exp(-td / tau) * std::sin(ph[h]);
                }
                pcm[s0 + kN] += static_cast<float>(sig);
            }
        }

        const auto frames = runSignal(cfg, pcm);
        int plucksLocked = 0;
        int b0False = 0, b3False = 0;
        double worstSustainErr = 0.0;
        double maxLockLatencyMs = 0.0;
        std::string detail;

        for (int p = 0; p < 6; ++p) {
            const double tPluck = 2.20 + p * 2.00;
            int e2Cnt = 0;
            double firstLockMs = -1.0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t < tPluck || t > tPluck + 1.85) continue;
                if (f.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                    ++e2Cnt;
                    if (firstLockMs < 0.0) firstLockMs = (t - tPluck) * 1000.0;
                    if (t >= tPluck + 0.45 && t <= tPluck + 1.40) {
                        worstSustainErr = std::max(worstSustainErr, std::abs(f.mono.cents));
                    }
                } else if (f.mono.targetHz < 65.0) {
                    ++b0False;
                } else if (std::abs(hzToCents(f.mono.targetHz, 246.9417)) < 35.0) {
                    ++b3False;
                }
            }
            if (e2Cnt >= 30) {
                ++plucksLocked;
                maxLockLatencyMs = std::max(maxLockLatencyMs, firstLockMs);
            }
            char item[36];
            std::snprintf(item, sizeof(item), "P%d(%d,%.0fms) ", p + 1, e2Cnt, firstLockMs);
            detail += item;
        }
        char buf[260];
        std::snprintf(buf, sizeof(buf), "locked=%d/6, maxLat=%.0fms, B0=%d, B3=%d, maxSustainErr=%.2fc [%s]",
                      plucksLocked, maxLockLatencyMs, b0False, b3False, worstSustainErr, detail.c_str());
        check(plucksLocked == 6 && maxLockLatencyMs <= 220.0 && b0False == 0 && b3False == 0 && worstSustainErr <= 3.0,
              "1. Hard-plucked 6E2 at 1/5 node (5f=0, 1f<1.8%, +40c glide, 30.35Hz room wave, after B3)", buf);
    }

    // =========================================================================
    // Test 2: Close-Mic Violent Hard Slap on 6E2 Through JNI applySmoothPreGainBlock
    //         (Raw peak 0.36 -> triggers 9.5x -> 2.3x pre-gain attenuation)
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 4;
        std::vector<float> pcm(N, 0.0f);
        std::array<double, 8> ph{};
        const double f0 = 82.4069;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.00004 * std::sin(2.0 * kPi * 30.35 * t);
            if (t >= 0.30) {
                const double td = t - 0.30;
                const double stretch = std::exp2((36.0 * std::exp(-td / 0.080)) / 1200.0);
                // Violent 0.36 raw pick slap in first 6 ms followed by 0.032 raw string body
                const double slap = (td < 0.006) ? (0.32 * std::exp(-td / 0.0018) * std::sin(2.0 * kPi * 920.0 * td)) : 0.0;
                s += slap;
                for (int h = 0; h < 8; ++h) {
                    const int k = h + 1;
                    const double node = std::abs(std::sin(k * kPi / 5.0));
                    if (node < 1e-4) continue;
                    const double mic = phoneMemsMicResponse(f0 * k, 108.0);
                    const double stiff = std::exp2((0.85 * (k * k - 1.0)) / 1200.0);
                    ph[h] += 2.0 * kPi * (f0 * k * stiff * stretch) / kSr;
                    s += 0.035 * node * mic * std::exp(-td / (1.4 / (1.0 + 0.18 * h))) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        // Run through exact JNI 256-sample callback pre-gain stage
        float liveGain = 9.5f;
        int holdSamples = 0;
        for (std::size_t pos = 0; pos < N; pos += 256) {
            const std::size_t chunk = std::min<std::size_t>(256, N - pos);
            float pk = 0.0f;
            for (std::size_t i = 0; i < chunk; ++i) pk = std::max(pk, std::abs(pcm[pos + i]));
            liveGain = applySmoothPreGainBlock(&pcm[pos], chunk, liveGain, 9.5f, pk, holdSamples);
        }

        const auto frames = runSignal(cfg, pcm);
        int e2Frames = 0, wrongFrames = 0;
        double steadyCents = 99.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                ++e2Frames;
                if (t >= 0.90 && t <= 2.20) steadyCents = f.mono.cents;
            } else {
                ++wrongFrames;
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "E2=%d, wrong=%d, steadyCents=%+.2fc, finalGain=%.2fx",
                      e2Frames, wrongFrames, steadyCents, liveGain);
        check(e2Frames >= 85 && wrongFrames == 0 && std::abs(steadyCents) <= 2.2,
              "2. Close-mic violent 6E2 slap through JNI smooth pre-gain ceiling (9.5x -> 2.3x)", buf);
    }

    // =========================================================================
    // Test 3: 5-String Bass B0 (30.87 Hz) on Steep-Cutoff Smartphone MIC
    //         (-24 dB/oct below 115 Hz -> 1f=30.9Hz, 2f=61.7Hz, 3f=92.6Hz heavily rolled off,
    //          pow1to4 < 14%! Energy lives in 4f..13f = 123.5..401.3 Hz + +28c bass pluck glide!)
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const std::size_t N = kSr * 5;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(20263087);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        const double f0 = 30.8677; // Exact 5-string Bass B0
        std::array<double, 14> ph{};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            double s = lp * 0.00040 + w * 0.00014;
            if (t >= 0.30) {
                const double td = t - 0.30;
                const double atk = 1.0 - std::exp(-td / 0.004);
                const double glide = std::exp2((28.0 * std::exp(-td / 0.095)) / 1200.0);
                for (int h = 0; h < 14; ++h) {
                    const int k = h + 1;
                    // Steep 125 Hz phone speaker/mic cutoff: 1f=0.0037, 2f=0.038, 3f=0.125, 4f..12f dominant!
                    const double mic = phoneMemsMicResponse(f0 * k, 125.0);
                    const double strWeight = 1.0 / std::pow(k, 0.42);
                    const double stiff = std::exp2((0.18 * (k * k - 1.0)) / 1200.0);
                    ph[h] += 2.0 * kPi * (f0 * k * stiff * glide) / kSr;
                    s += 0.055 * atk * strWeight * mic * std::exp(-td / (2.4 / (1.0 + 0.10 * h))) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int b0Frames = 0, overtoneFlips = 0, otherWrong = 0;
        double steadyCents = 99.0;
        double firstLockMs = -1.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 30.8677)) < 25.0) {
                ++b0Frames;
                if (firstLockMs < 0.0) firstLockMs = (t - 0.30) * 1000.0;
                if (t >= 1.20 && t <= 3.20) steadyCents = f.mono.cents;
            } else if (f.mono.targetHz > 50.0) {
                ++overtoneFlips;
            } else {
                ++otherWrong;
            }
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "B0=%d, firstLock=%.0fms, steadyCents=%+.2fc, overtoneFlips=%d, otherWrong=%d",
                      b0Frames, firstLockMs, steadyCents, overtoneFlips, otherWrong);
        check(b0Frames >= 80 && overtoneFlips == 0 && otherWrong == 0 && std::abs(steadyCents) <= 2.5,
              "3. 5-String Bass B0 (30.87 Hz) on steep 125 Hz cutoff phone MIC (1f..3f weak, 4f..14f dominant)", buf);
    }

    // =========================================================================
    // Test 4: 88-Key Piano Bottom Note A0 (27.50 Hz) on Smartphone MIC (Cold Idle Chromatic)
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -62.0;

        const std::size_t N = kSr * 5;
        std::vector<float> pcm(N, 0.0f);
        const double f0 = 27.5000;
        std::array<double, 15> ph{};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0;
            if (t >= 0.30) {
                const double td = t - 0.30;
                const double atk = 1.0 - std::exp(-td / 0.005);
                for (int h = 0; h < 15; ++h) {
                    const int k = h + 1;
                    const double mic = phoneMemsMicResponse(f0 * k, 110.0);
                    const double stiff = std::exp2((0.15 * (k * k - 1.0)) / 1200.0);
                    ph[h] += 2.0 * kPi * (f0 * k * stiff) / kSr;
                    s += 0.050 * atk * (1.0 / std::pow(k, 0.45)) * mic * std::exp(-td / (2.8 / (1.0 + 0.08 * h))) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int a0Frames = 0, wrongFrames = 0;
        double steadyCents = 99.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 27.5000)) < 25.0) {
                ++a0Frames;
                if (t >= 1.30 && t <= 3.40) steadyCents = f.mono.cents;
            } else {
                ++wrongFrames;
            }
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "A0=%d, wrong=%d, steadyCents=%+.2fc", a0Frames, wrongFrames, steadyCents);
        check(a0Frames >= 80 && wrongFrames == 0 && std::abs(steadyCents) <= 2.5,
              "4. 88-Key Piano Bottom A0 (27.50 Hz) on Smartphone MIC (1f..3f rolled off, 4f..15f ladder)", buf);
    }

    // =========================================================================
    // Test 5: EXTREME C0 (16.3516 Hz) Direct Pickup/USB in Unlocked Chromatic Mode (Cold Idle!)
    //         Verifies ultraSize deadlock is gone and LockInStrobeBank (kMaxComb=1024) locks 1f..4f!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::pickup;
        cfg.gateDbfs = -64.0;

        const std::size_t N = kSr * 5;
        std::vector<float> pcm(N, 0.0f);
        const double f0 = 16.3516; // Exact C0 (0.0c)
        std::array<double, 8> ph{};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0;
            if (t >= 0.25) {
                const double td = t - 0.25;
                const double atk = 1.0 - std::exp(-td / 0.008);
                for (int h = 0; h < 8; ++h) {
                    const int k = h + 1;
                    ph[h] += 2.0 * kPi * (f0 * k) / kSr;
                    s += 0.060 * atk * (1.0 / std::pow(k, 0.55)) * std::exp(-td / 3.5) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int c0Frames = 0, wrongFrames = 0, strobe1fLit = 0;
        double steadyCents = 99.0;
        double firstLockMs = -1.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 16.3516)) < 25.0) {
                ++c0Frames;
                if (firstLockMs < 0.0) firstLockMs = (t - 0.25) * 1000.0;
                if (f.harmonics[0].detection == Detection::tracked && f.harmonics[0].confidence >= 0.35) {
                    ++strobe1fLit;
                }
                if (t >= 1.40 && t <= 3.50) steadyCents = f.mono.cents;
            } else {
                ++wrongFrames;
            }
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "C0=%d, firstLock=%.0fms, strobe1fLit=%d, wrong=%d, steadyCents=%+.2fc",
                      c0Frames, firstLockMs, strobe1fLit, wrongFrames, steadyCents);
        check(c0Frames >= 90 && wrongFrames == 0 && strobe1fLit >= 50 && std::abs(steadyCents) <= 0.60,
              "5. EXTREME C0 (16.35 Hz) Direct Pickup/USB from cold idle (Zero deadlock, 1024-comb strobe lock)", buf);
    }

    // =========================================================================
    // Test 6: EXTREME C0 (16.3516 Hz) on Smartphone MIC with 1f..4f COMPLETELY ROLLED OFF (<75 Hz = 0!)
    //         AND Simultaneous Loud 30.35 Hz (-29c B0) Room Fan Standing Wave!
    //         Only harmonics 6f (98.1 Hz) .. 16f (261.6 Hz) reach the phone mic!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 6;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(20261635);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        double fanPh = 0.0;
        const double f0 = 16.3516; // Exact C0
        std::array<double, 18> ph{};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            // Simultaneous 30.35 Hz room fan standing wave!
            fanPh += 2.0 * kPi * (30.35 + 0.06 * std::sin(2.0 * kPi * 0.2 * t)) / kSr;
            double s = 0.0095 * std::sin(fanPh) + lp * 0.00030 + w * 0.00010;

            if (t >= 0.80 && t <= 4.80) {
                const double td = t - 0.80;
                const double atk = 1.0 - std::exp(-td / 0.010);
                // 1f..4f (16.35..65.4 Hz) completely dead (0.0); 5f barely 8%; 6f..16f (98.1..261.6 Hz) carry 99% of C0!
                for (int k = 5; k <= 16; ++k) {
                    const double wK = (k == 5) ? 0.12 : (1.0 / std::pow(k - 4.0, 0.32));
                    const double mic = phoneMemsMicResponse(f0 * k, 105.0);
                    ph[k - 1] += 2.0 * kPi * (f0 * k) / kSr;
                    s += 0.022 * atk * wK * mic * std::exp(-td / 3.2) * std::sin(ph[k - 1]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int c0Frames = 0, b0FanFalse = 0, upperHarmFalse = 0;
        double steadyCents = 99.0;
        double firstLockMs = -1.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 16.3516)) < 25.0) {
                ++c0Frames;
                if (firstLockMs < 0.0) firstLockMs = (t - 0.80) * 1000.0;
                if (t >= 1.80 && t <= 4.20) steadyCents = f.mono.cents;
            } else if (std::abs(hzToCents(f.mono.targetHz, 30.8677)) < 60.0) {
                ++b0FanFalse;
            } else {
                ++upperHarmFalse;
            }
        }
        char buf[220];
        std::snprintf(buf, sizeof(buf), "C0=%d, firstLock=%.0fms, steadyCents=%+.2fc, B0_fan_false=%d, upper_false=%d",
                      c0Frames, firstLockMs, steadyCents, b0FanFalse, upperHarmFalse);
        check(c0Frames >= 80 && firstLockMs <= 620.0 && b0FanFalse == 0 && upperHarmFalse == 0 && std::abs(steadyCents) <= 1.20,
              "6. EXTREME C0 (16.35 Hz) on Phone MIC (1f..4f = 0, only 5f..16f over 30.35 Hz room fan!)", buf);
    }

    // =========================================================================
    // Test 7: Sub-Octave & Fifth-Dyad Discrimination Sanity Check Against False C0 (16.35 Hz)
    //         Playing C1 (32.70 Hz) OR simultaneous C1 (32.70 Hz) + G1 (49.00 Hz) fifth dyad
    //         in Chromatic MIC mode MUST NEVER drop to C0 (16.35 Hz)!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        // Part A: Single C1 (32.7032 Hz) missing 1f (only 2f..10f = 65.4..327 Hz) -> must lock C1 (32.70 Hz), ZERO C0!
        const std::size_t N = kSr * 4;
        std::vector<float> pcmC1(N, 0.0f);
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            if (t < 0.25) continue;
            const double td = t - 0.25;
            double s = 0.0;
            for (int k = 2; k <= 10; ++k) {
                const double fk = 32.7032 * k;
                s += 0.025 * phoneMemsMicResponse(fk, 100.0) * (1.0 / std::sqrt(k)) *
                     std::exp(-td / 2.5) * std::sin(2.0 * kPi * fk * t);
            }
            pcmC1[n] = static_cast<float>(s);
        }
        const auto frC1 = runSignal(cfg, pcmC1);
        int c1Hits = 0, falseC0OnC1 = 0;
        for (const auto& f : frC1) {
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 32.7032)) < 25.0) ++c1Hits;
            if (f.mono.targetHz < 22.0) ++falseC0OnC1;
        }

        // Part B: Simultaneous C1 (32.70 Hz) + G1 (48.999 Hz) fifth dyad ({2k} U {3k} of C0!) -> ZERO C0!
        std::vector<float> pcmDyad(N, 0.0f);
        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            if (t < 0.25) continue;
            const double td = t - 0.25;
            double s = 0.0;
            for (int k = 1; k <= 6; ++k) {
                s += 0.022 * phoneMemsMicResponse(32.7032 * k, 95.0) * (1.0 / std::sqrt(k)) *
                     std::exp(-td / 2.4) * std::sin(2.0 * kPi * (32.7032 * k) * t);
                s += 0.020 * phoneMemsMicResponse(48.9994 * k, 95.0) * (1.0 / std::sqrt(k)) *
                     std::exp(-td / 2.4) * std::sin(2.0 * kPi * (48.9994 * k) * t + 0.7);
            }
            pcmDyad[n] = static_cast<float>(s);
        }
        const auto frDyad = runSignal(cfg, pcmDyad);
        int falseC0OnDyad = 0;
        for (const auto& f : frDyad) {
            if (f.mono.detection == Detection::tracked && f.mono.targetHz < 22.0) ++falseC0OnDyad;
        }

        char buf[180];
        std::snprintf(buf, sizeof(buf), "C1_hits=%d, falseC0_on_C1=%d, falseC0_on_C1+G1_dyad=%d",
                      c1Hits, falseC0OnC1, falseC0OnDyad);
        check(c1Hits >= 75 && falseC0OnC1 == 0 && falseC0OnDyad == 0,
              "7. Sub-octave & C1+G1 fifth-dyad immunity (Never hallucinates C0 16.35 Hz from {2k} or {2k}U{3k})", buf);
    }

    // =========================================================================
    // Test 8: Video 6 (0:48-0:51) 4D3 Polarization 1f Null + +28% 3f (A4 440.4 Hz) Beat Swell
    //         Followed Directly by Hard 6E2 Pluck!
    //         Must NEVER excursion D3 -> A4 -> D3 during passive swell, and MUST lock 6E2 right after!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 6;
        std::vector<float> pcm(N, 0.0f);
        double ph1 = 0.0, ph2 = 0.0, ph3 = 0.0;
        const double fD3 = 146.85;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0085 * std::sin(2.0 * kPi * 30.35 * t);
            // t = 0.3..3.1s: 4D3 decays; around td = 1.0..1.5s, 1f & 2f hit a deep zero-node while 3f (A4 440.5Hz) swells +30%!
            if (t >= 0.30 && t < 3.10) {
                const double td = t - 0.30;
                const double node12 = (td >= 0.95 && td <= 1.45)
                    ? (0.02 + 0.98 * std::pow(std::cos(kPi * (td - 0.95) / 0.50), 2.0))
                    : 1.0;
                const double swell3 = (td >= 1.05 && td <= 1.65)
                    ? (1.0 + 0.32 * std::sin(kPi * (td - 1.05) / 0.60))
                    : 1.0;
                ph1 += 2.0 * kPi * fD3 / kSr;
                ph2 += 2.0 * kPi * (2.0 * fD3) / kSr;
                ph3 += 2.0 * kPi * 440.55 / kSr;
                s += 0.014 * std::exp(-td / 0.95) * node12 * std::sin(ph1)
                   + 0.011 * std::exp(-td / 0.85) * node12 * std::sin(ph2)
                   + 0.015 * std::exp(-td / 1.50) * swell3 * std::sin(ph3);
            }
            pcm[n] = static_cast<float>(s);
        }

        // At t = 3.2s, pluck 6E2 hard at 1/5 node!
        {
            const std::size_t s0 = static_cast<std::size_t>(3.20 * kSr);
            std::array<double, 8> ph{};
            for (std::size_t kN = 0; kN < static_cast<std::size_t>(2.4 * kSr) && (s0 + kN) < N; ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double glide = std::exp2((35.0 * std::exp(-td / 0.085)) / 1200.0);
                double sig = 0.0;
                for (int h = 0; h < 8; ++h) {
                    const int k = h + 1;
                    const double node = std::abs(std::sin(k * kPi / 5.0));
                    if (node < 1e-4) continue;
                    const double mic = phoneMemsMicResponse(82.4069 * k, 110.0);
                    ph[h] += 2.0 * kPi * (82.4069 * k * glide) / kSr;
                    sig += 0.055 * node * mic * std::exp(-td / (1.3 / (1.0 + 0.18 * h))) * std::sin(ph[h]);
                }
                pcm[s0 + kN] += static_cast<float>(sig);
            }
        }

        const auto frames = runSignal(cfg, pcm);
        int d3Frames = 0, a4Excursions = 0, e2Frames = 0, b0Frames = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t < 3.15) {
                if (std::abs(hzToCents(f.mono.targetHz, 146.8324)) < 25.0) ++d3Frames;
                else if (std::abs(hzToCents(f.mono.targetHz, 440.0000)) < 35.0) ++a4Excursions;
                else if (f.mono.targetHz < 65.0) ++b0Frames;
            } else if (t >= 3.30) {
                if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++e2Frames;
                else if (f.mono.targetHz < 65.0) ++b0Frames;
            }
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "D3=%d, A4_3f_excursions=%d, post_E2=%d, B0_false=%d",
                      d3Frames, a4Excursions, e2Frames, b0Frames);
        check(d3Frames >= 40 && a4Excursions == 0 && e2Frames >= 65 && b0Frames == 0,
              "[SYNTH] 8. Video 6 (0:48-0:51) D3 polarization null + +32% A4 (3f) beat swell -> Hard 6E2 pluck", buf);
    }

    std::printf("\nSub-Bass (C0-B0) & Hard-Pluck (6E2) Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
