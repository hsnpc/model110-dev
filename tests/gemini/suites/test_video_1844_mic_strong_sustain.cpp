#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <random>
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
    // Test 1: Video 10 & 11 (1000031843.mp4 / 1000031844.mp4) Strong Mode (-66 dB):
    //         0:00 Loud A5 (879.81 Hz) Camera Chime -> 4 Built-In MIC 6E2 Plucks
    //         with -41 dBFS 1742.69 Hz (A6 = 21f) Metallic Pick/Fret Transient,
    //         -61.3 dBFS Tonal Sustain (Previously Choked by Strong -60.4 dBFS Gate!),
    //         and Continuous Room 60.7 Hz (B1) Appliance Comb + Monotonic Body Tail!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.noiseSuppression = NoiseSuppression::strong;
        cfg.gateDbfs = -66.0;

        const std::size_t N = kSr * 14;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(184401);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            // Room floor + continuous 30.30/60.60 Hz (B1 -32c) stationary appliance comb (60.6, 121.2, 181.8, 242.4, 303.0 Hz)
            double s = lp * 0.00010 + w * 0.000040 +
                       0.00018 * std::sin(2.0 * kPi * 30.30 * t) +
                       0.00016 * std::sin(2.0 * kPi * 60.60 * t) +
                       0.00018 * std::sin(2.0 * kPi * 121.20 * t) +
                       0.00032 * std::sin(2.0 * kPi * 181.80 * t) +
                       0.00036 * std::sin(2.0 * kPi * 242.40 * t) +
                       0.00014 * std::sin(2.0 * kPi * 303.00 * t);

            // 0.03..0.33s: Loud 0:00 camera start chime A5 (879.81 Hz)
            if (t >= 0.03 && t <= 0.33) {
                const double td = t - 0.03;
                s += 0.38 * std::exp(-td / 0.09) * std::sin(2.0 * kPi * 879.81 * t);
            }

            // 4 low-level 6E2 plucks (t = 1.6, 4.5, 7.4, 10.3s) at -61.3 dBFS sustain!
            for (int p = 0; p < 4; ++p) {
                const double t0 = 1.60 + p * 2.90;
                if (t >= t0 && t <= t0 + 2.50) {
                    const double td = t - t0;
                    const double atk = 1.0 - std::exp(-td / 0.003);
                    const double f0 = 82.10; // -6.5c E2
                    // 45 ms metallic pick/fret transient at A6 = 1742.69 Hz (10 dB stronger than 3f on impact!)
                    if (td < 0.055) {
                        s += 0.0048 * std::exp(-td / 0.018) * std::sin(2.0 * kPi * 1742.69 * td);
                    }
                    // Brief 70 ms broadband pick impact envelope that settles to -61.3 dBFS tonal sustain
                    if (td < 0.070) {
                        s += 0.0018 * std::exp(-td / 0.025) * w * 0.35;
                    }
                    for (int k = 2; k <= 8; ++k) {
                        const double stiff = std::exp2((0.65 * (k * k - 1.0)) / 1200.0);
                        const double amp = (k == 3) ? 0.00088 : (0.00068 / std::sqrt(k - 1.0));
                        const double tau = 1.35 / (1.0 + 0.14 * (k - 2));
                        s += atk * amp * std::exp(-td / tau) * std::sin(2.0 * kPi * (f0 * k * stiff) * td);
                    }
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int plucksLocked = 0;
        int a6Spikes = 0;
        int b1OrB0Drops = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection != Detection::tracked) continue;
            if (t >= 0.90 && f.mono.targetHz > 1100.0) ++a6Spikes;
            if (f.mono.targetHz < 70.0) ++b1OrB0Drops;
        }
        for (int p = 0; p < 4; ++p) {
            const double t0 = 1.60 + p * 2.90;
            int hits = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= t0 && t <= t0 + 2.40 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) {
                    ++hits;
                }
            }
            if (hits >= 35) ++plucksLocked;
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "strong6E2Plucks=%d/4, A6_1742Hz_spikes=%d, B1_61Hz_drops=%d",
                      plucksLocked, a6Spikes, b1OrB0Drops);
        check(plucksLocked == 4 && a6Spikes == 0 && b1OrB0Drops == 0,
              "[SYNTH] 1. Video 10/11 Strong Mode (-66 dB): 4/4 Low-Gain 6E2 Plucks, 0 A6 Spikes, 0 B1 Decay Drops", buf);
    }

    // =========================================================================
    // Test 2: Built-In MIC Sustain Duration with 15.5x Zero-THD Pre-Gain + Strong Mode
    //         on 6E2 (82.41 Hz) and 4D3 (146.83 Hz) Over 5-Second Natural Decay
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.noiseSuppression = NoiseSuppression::strong;
        cfg.gateDbfs = -66.0;

        auto measureSustain = [&](double f0, double targetHz) -> int {
            const std::size_t N = kSr * 6;
            std::vector<float> pcm(N, 0.0f);
            std::mt19937 rng(static_cast<unsigned>(f0 * 100));
            std::normal_distribution<double> norm(0.0, 1.0);
            double lp = 0.0;
            std::array<double, 7> ph{};
            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                const double w = norm(rng);
                lp = 0.993 * lp + 0.007 * w;
                // Realistic raw Oboe VoiceRecognition ADC level before 15.5x pre-gain
                double rawS = lp * 0.000010 + w * 0.000004;
                if (t >= 0.40) {
                    const double td = t - 0.40;
                    const double atk = 1.0 - std::exp(-td / 0.003);
                    for (int h = 0; h < 7; ++h) {
                        const int k = h + 1;
                        if (f0 < 95.0 && k == 1) continue; // Phone MEMS <100 Hz roll-off
                        const double stiff = std::exp2((0.60 * (k * k - 1.0)) / 1200.0);
                        const double tau = 1.35 / (1.0 + 0.14 * h);
                        const double amp = 0.00042 / std::pow(static_cast<double>(k), 0.55);
                        ph[static_cast<std::size_t>(h)] += 2.0 * kPi * (f0 * k * stiff) / kSr;
                        rawS += atk * amp * std::exp(-td / tau) * std::sin(ph[static_cast<std::size_t>(h)]);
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
            int hits = 0;
            for (const auto& f : frames) {
                if (f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.targetHz, targetHz)) < 25.0) {
                    ++hits;
                }
            }
            return hits;
        };

        const int e2Frames = measureSustain(82.4069, 82.4069);
        const int d3Frames = measureSustain(146.8324, 146.8324);
        char buf[180];
        std::snprintf(buf, sizeof(buf), "E2_sustain=%d_fr(%.2fs), D3_sustain=%d_fr(%.2fs)",
                      e2Frames, e2Frames / 42.0, d3Frames, d3Frames / 42.0);
        check(e2Frames >= 120 && d3Frames >= 135,
              "2. Built-In MIC (15.5x Pre-Gain + Strong NS) Multi-Second Sustain (>=2.8s E2, >=3.2s D3)", buf);
    }

    // =========================================================================
    // Test 3: Direct End-to-End Replay of 70.4s 1000031844.mp4 Ground-Truth Audio
    //         - Part A (0..42.5s): Built-In MIC, Strong Mode (-66 dB), 0:00 A5 Camera Chime +
    //           6 Consecutive 6E2 Plucks + 5A2, 4D3, 3G3, 2B3, 1E4 Across Raw Oboe Scales
    //         - Part B (45.0..65.0s): External USB PIEZO (InputProfile::pickup, 22.0x Pre-Gain)
    // =========================================================================
    {
        const std::string p1844 = model110_test::resolveFixturePath("video_1844_48k.f32");
        std::ifstream in(p1844, std::ios::binary | std::ios::ate);
        if (!p1844.empty() && in.good()) {
            const std::size_t nFloats = static_cast<std::size_t>(in.tellg()) / sizeof(float);
            in.seekg(0);
            std::vector<float> rawAudio(nFloats);
            in.read(reinterpret_cast<char*>(rawAudio.data()), static_cast<std::streamsize>(nFloats * sizeof(float)));

            struct PluckWin { double t0; double t1; double expectedTargetHz; int minFrames; };
            const PluckWin kMicPlucks[11] = {
                { 1.5,  5.1,  82.4069, 45}, // 0:02 6E2 #1 (flashed A6 1742.69 Hz in video!)
                { 5.6,  7.7,  82.4069, 35}, // 0:06 6E2 #2 (missed in video!)
                { 8.0, 10.8,  82.4069, 30}, // 0:08 6E2 #3 (missed in video!)
                {11.0, 13.3,  82.4069, 35}, // 0:11 6E2 #4 (missed in video!)
                {13.6, 15.5,  82.4069, 35}, // 0:14 6E2 #5 (missed in video!)
                {15.6, 19.3,  82.4069, 60}, // 0:16 6E2 #6 (dropped to B1 61.74 Hz at 0:18 in video!)
                {20.0, 22.3, 110.0000, 60}, // 0:20 5A2
                {22.3, 26.3, 146.8324, 95}, // 0:22 4D3
                {26.3, 29.7, 195.9977, 95}, // 0:26 3G3
                {29.8, 33.1, 246.9417, 90}, // 0:30 2B3
                {33.2, 37.5, 329.6276, 95}, // 0:33 1E4
            };

            bool allOk = true;
            std::string summary;
            const std::size_t micEnd = std::min<std::size_t>(nFloats, static_cast<std::size_t>(42.5 * kSr));

            for (float rawScale : {0.0105f, 0.025f}) {
                std::vector<float> buf(rawAudio.begin(), rawAudio.begin() + static_cast<std::ptrdiff_t>(micEnd));
                for (std::size_t i = 0; i < buf.size(); ++i) {
                    buf[i] *= rawScale;
                }
                // Inject loud 0:00 A5 (879.81 Hz) camera recording chime before scaling through JNI pre-gain!
                for (std::size_t i = static_cast<std::size_t>(0.02 * kSr);
                     i < std::min<std::size_t>(buf.size(), static_cast<std::size_t>(0.35 * kSr)); ++i) {
                    const double t = static_cast<double>(i) / kSr;
                    buf[i] += static_cast<float>(0.45 * std::exp(-(t - 0.02) / 0.10) * std::sin(2.0 * kPi * 879.81 * t));
                }
                float g = 15.5f;
                int hold = 0;
                for (std::size_t pos = 0; pos < buf.size(); pos += 256) {
                    const std::size_t chunk = std::min<std::size_t>(256, buf.size() - pos);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < chunk; ++i) pk = std::max(pk, std::abs(buf[pos + i]));
                    g = applySmoothPreGainBlock(&buf[pos], chunk, g, 15.5f, pk, hold);
                }

                Config cfg;
                cfg.sampleRate = kSr;
                cfg.mode = Mode::mono;
                cfg.inputProfile = InputProfile::mic;
                cfg.noiseSuppression = NoiseSuppression::strong;
                cfg.gateDbfs = -66.0;
                const auto frames = runSignal(cfg, buf);

                int a6Spikes = 0;
                int sub70Drops = 0;
                int plucksHit = 0;
                for (const auto& f : frames) {
                    const double t = static_cast<double>(f.inputSamples) / kSr;
                    if (f.mono.detection != Detection::tracked) continue;
                    if (t > 0.90 && f.mono.targetHz > 1100.0) ++a6Spikes;
                    if (f.mono.targetHz < 70.0) ++sub70Drops;
                }
                for (const auto& pw : kMicPlucks) {
                    int h = 0;
                    for (const auto& f : frames) {
                        const double t = static_cast<double>(f.inputSamples) / kSr;
                        if (t >= pw.t0 && t <= pw.t1 && f.mono.detection == Detection::tracked &&
                            std::abs(hzToCents(f.mono.targetHz, pw.expectedTargetHz)) < 25.0) {
                            ++h;
                        }
                    }
                    if (h >= pw.minFrames) ++plucksHit;
                }
                char item[112];
                std::snprintf(item, sizeof(item), "MIC_%.4f(plucks=%d/11,A6=%d,B1=%d) ",
                              rawScale, plucksHit, a6Spikes, sub70Drops);
                summary += item;
                if (plucksHit < 11 || a6Spikes != 0 || sub70Drops != 0) {
                    allOk = false;
                }
            }

            // Part B: USB PIEZO segment (45.0s..end, InputProfile::pickup, 22.0x pre-gain)
            if (nFloats > static_cast<std::size_t>(63.0 * kSr)) {
                const std::size_t usbStart = static_cast<std::size_t>(45.0 * kSr);
                std::vector<float> usbBuf(rawAudio.begin() + static_cast<std::ptrdiff_t>(usbStart), rawAudio.end());
                float g = 22.0f;
                int hold = 0;
                for (std::size_t pos = 0; pos < usbBuf.size(); pos += 256) {
                    const std::size_t chunk = std::min<std::size_t>(256, usbBuf.size() - pos);
                    float pk = 0.0f;
                    for (std::size_t i = 0; i < chunk; ++i) pk = std::max(pk, std::abs(usbBuf[pos + i]));
                    g = applySmoothPreGainBlock(&usbBuf[pos], chunk, g, 22.0f, pk, hold);
                }
                Config usbCfg;
                usbCfg.sampleRate = kSr;
                usbCfg.mode = Mode::mono;
                usbCfg.inputProfile = InputProfile::pickup;
                usbCfg.noiseSuppression = NoiseSuppression::strong;
                usbCfg.gateDbfs = -66.0;
                const auto usbFrames = runSignal(usbCfg, usbBuf);

                const PluckWin kUsbPlucks[4] = {
                    {47.8, 50.2,  82.4069, 45},
                    {52.0, 55.2, 195.9977, 75},
                    {56.0, 59.0, 246.9417, 75},
                    {60.0, 63.2, 329.6276, 75},
                };
                int usbHit = 0;
                for (const auto& pw : kUsbPlucks) {
                    int h = 0;
                    for (const auto& f : usbFrames) {
                        const double t = 45.0 + static_cast<double>(f.inputSamples) / kSr;
                        if (t >= pw.t0 && t <= pw.t1 && f.mono.detection == Detection::tracked &&
                            std::abs(hzToCents(f.mono.targetHz, pw.expectedTargetHz)) < 25.0) {
                            ++h;
                        }
                    }
                    if (h >= pw.minFrames) ++usbHit;
                }
                char usbItem[64];
                std::snprintf(usbItem, sizeof(usbItem), "USB_PIEZO(%d/4)", usbHit);
                summary += usbItem;
                if (usbHit < 4) allOk = false;
            }

            check(allOk,
                  "[FIELD] 3. Real 70.4s 1000031844.mp4 Replay (11/11 Strong MIC Plucks, 0 A6, 0 B1, 4/4 USB Piezo)",
                  summary.c_str());
        } else {
            model110_test::missingFixture("3. video_1844_48k.f32", failures);
        }
    }

    std::printf("\nVideo 10/11 (1000031843/1844) Built-In MIC Strong & Sustain Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
