#include <algorithm>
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
        std::printf("[%s] %s — %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Video 5 (0:08-0:20, 0:50, 1:21, 1:40) Chromatic 6E2 Pluck on Phone Mic
    // - Strong top-plate resonance at 247.5 Hz (3f = B3 is 16x 1f and 6x 2f!) + stiff 4f..6f
    // - Must lock E2 (82.41 Hz) with ZERO B0 (30.3 Hz) chimera frames and ZERO B3 (247 Hz) 3f flips!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0; // 60% slider default in Video 5

        const std::size_t N = kSr * 4;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(183801);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        const double f0 = 82.55; // +3.0c as seen at 1:21 & 1:40 in Video 5!
        // Post-mic effective amplitudes: 1f=0.06, 2f=0.16, 3f(247.6Hz B3!)=1.00, 4f=0.18, 5f=0.12, 6f=0.35
        const double amps[6] = {0.06, 0.16, 1.00, 0.18, 0.12, 0.35};
        double ph[6] = {0.1, 0.9, 1.7, 2.4, 0.5, 1.3};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double s = lp * 0.00045 + w * 0.00015;
            if (t >= 0.25) {
                const double td = t - 0.25;
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (int h = 0; h < 6; ++h) {
                    const double k = h + 1.0;
                    const double stiff = std::exp2((1.10 * (k * k - 1.0)) / 1200.0);
                    const double fk = f0 * k * stiff;
                    const double tau = 1.45 / (1.0 + 0.18 * h);
                    ph[h] += 2.0 * kPi * fk / kSr;
                    s += 0.018 * atk * amps[h] * std::exp(-td / tau) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int e2Frames = 0, b0ChimeraFrames = 0, b3ThirdHarmFrames = 0, otherWrong = 0;
        for (const auto& f : frames) {
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 82.4069)) < 25.0) ++e2Frames;
            else if (f.mono.targetHz < 55.0) ++b0ChimeraFrames;
            else if (std::abs(hzToCents(f.mono.targetHz, 246.9417)) < 35.0) ++b3ThirdHarmFrames;
            else ++otherWrong;
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "E2=%d, B0_chimera=%d, B3_3f_flip=%d, otherWrong=%d",
                      e2Frames, b0ChimeraFrames, b3ThirdHarmFrames, otherWrong);
        check(e2Frames >= 60 && b0ChimeraFrames == 0 && b3ThirdHarmFrames == 0 && otherWrong == 0,
              "[SYNTH] 1. Video 5 (0:08/0:12/1:21/1:40) 6E2 with 16x resonant 3f (B3) — Zero B0 chimera & Zero B3 flip", buf);
    }

    // =========================================================================
    // Test 2: Video 5 (0:22-0:25) Chromatic 5A2 (110 Hz) Soft Pluck
    // Must lock A2 (110 Hz) with ZERO F1 (43.5 Hz = 220/5) or Eb1 (38.9 Hz) chimera frames!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 4;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(183802);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        const double f0 = 109.92; // -1.3c as seen at 1:28 in Video 5
        const double amps[6] = {0.14, 1.00, 0.58, 0.72, 0.25, 0.15};
        double ph[6] = {};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double s = lp * 0.00045 + w * 0.00015;
            if (t >= 0.25) {
                const double td = t - 0.25;
                const double atk = 1.0 - std::exp(-td / 0.003);
                for (int h = 0; h < 6; ++h) {
                    const double k = h + 1.0;
                    const double stiff = std::exp2((0.80 * (k * k - 1.0)) / 1200.0);
                    ph[h] += 2.0 * kPi * (f0 * k * stiff) / kSr;
                    s += 0.015 * atk * amps[h] * std::exp(-td / (1.5 / (1.0 + 0.2 * h))) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int a2Frames = 0, sub75Chimeras = 0, wrong = 0;
        for (const auto& f : frames) {
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 110.0000)) < 25.0) ++a2Frames;
            else if (f.mono.targetHz < 75.0) ++sub75Chimeras;
            else ++wrong;
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "A2=%d, F1_Eb1_B0_chimeras=%d, wrong=%d", a2Frames, sub75Chimeras, wrong);
        check(a2Frames >= 60 && sub75Chimeras == 0 && wrong == 0,
              "[SYNTH] 2. Video 5 (0:22-0:24) 5A2 soft pluck — Zero F1 (43.5Hz) / Eb1 (38.9Hz) / B0 chimeras", buf);
    }

    // =========================================================================
    // Test 3: Video 5 (0:41-0:47, 1:15-1:19) Bridge-Plucked 1E4 (329.8 Hz) Where 2f (E5 661.4 Hz) is 6.2x 1f!
    // Must lock E4 (329.63 Hz) with ZERO E5 (659.26 Hz) 2f flips and ZERO B0 (30.4 Hz) tail ghosts!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 4;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(183803);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        const double f0 = 329.82; // +1.0c as seen in Video 5
        // 1f is only 16% of 2f (E5 = 661.4 Hz)!
        const double amps[4] = {0.16, 1.00, 0.14, 0.22};
        double ph[4] = {};

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.993 * lp + 0.007 * w;
            double s = lp * 0.00042 + w * 0.00014;
            if (t >= 0.25) {
                const double td = t - 0.25;
                const double atk = 1.0 - std::exp(-td / 0.002);
                for (int h = 0; h < 4; ++h) {
                    const double k = h + 1.0;
                    const double stiff = std::exp2((1.40 * (k * k - 1.0)) / 1200.0); // 2f = 661.24 Hz (+5.2c E5!)
                    ph[h] += 2.0 * kPi * (f0 * k * stiff) / kSr;
                    s += 0.022 * atk * amps[h] * std::exp(-td / (1.35 / (1.0 + 0.18 * h))) * std::sin(ph[h]);
                }
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int e4Frames = 0, e5OctaveFlips = 0, b0TailGhosts = 0, wrong = 0;
        for (const auto& f : frames) {
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 329.6276)) < 25.0) ++e4Frames;
            else if (std::abs(hzToCents(f.mono.targetHz, 659.2551)) < 35.0) ++e5OctaveFlips;
            else if (f.mono.targetHz < 55.0) ++b0TailGhosts;
            else ++wrong;
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "E4=%d, E5_2f_flip=%d, B0_tail_ghost=%d, wrong=%d",
                      e4Frames, e5OctaveFlips, b0TailGhosts, wrong);
        check(e4Frames >= 55 && e5OctaveFlips == 0 && b0TailGhosts == 0 && wrong == 0,
              "[SYNTH] 3. Video 5 (0:43/1:15/1:19) Bridge-plucked 1E4 (2f E5 6.2x stronger than 1f) — Zero E5 flip & Zero B0 ghost", buf);
    }

    // =========================================================================
    // Test 4: Video 5 (0:29-0:32) 3G3 (196.2 Hz) Decay Where 1f & 2f Dip Through a Deep Node While 3f (D5 589.1 Hz) Lingers
    // Must NEVER tunnel via HMM State-0 to D5 (587.33 Hz) or drop to B0 (30.33 Hz)!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0;

        const std::size_t N = kSr * 4;
        std::vector<float> pcm(N, 0.0f);
        const double f0 = 196.24; // +2.1c as seen at 0:30 in Video 5
        double ph1 = 0.0, ph2 = 0.0, ph3 = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            double s = 0.0;
            if (t >= 0.20) {
                const double td = t - 0.20;
                // 1f & 2f decay fast and hit a polarization cancellation node at td = 1.1..2.2s while 3f (D5 589.1 Hz) rings on!
                const double node12 = 0.04 + 0.96 * std::pow(std::cos(2.0 * kPi * 0.28 * td), 2.0);
                const double e1 = 0.032 * std::exp(-td / 0.70) * node12;
                const double e2 = 0.026 * std::exp(-td / 0.65) * node12;
                const double e3 = 0.022 * std::exp(-td / 1.45); // 3f lingers much longer!
                ph1 += 2.0 * kPi * f0 / kSr;
                ph2 += 2.0 * kPi * (2.0 * f0 * 1.0005) / kSr;
                ph3 += 2.0 * kPi * 589.13 / kSr;
                s = e1 * std::sin(ph1) + e2 * std::sin(ph2) + e3 * std::sin(ph3);
            }
            pcm[n] = static_cast<float>(s);
        }

        const auto frames = runSignal(cfg, pcm);
        int g3Frames = 0, d5JumpFrames = 0, b0Frames = 0, otherWrong = 0;
        for (const auto& f : frames) {
            if (f.mono.detection != Detection::tracked) continue;
            if (std::abs(hzToCents(f.mono.targetHz, 195.9977)) < 25.0) ++g3Frames;
            else if (std::abs(hzToCents(f.mono.targetHz, 587.3295)) < 35.0) ++d5JumpFrames;
            else if (f.mono.targetHz < 55.0) ++b0Frames;
            else ++otherWrong;
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "G3=%d, D5_3f_jump=%d, B0_ghost=%d, otherWrong=%d",
                      g3Frames, d5JumpFrames, b0Frames, otherWrong);
        check(g3Frames >= 35 && d5JumpFrames == 0 && b0Frames == 0 && otherWrong == 0,
              "[SYNTH] 4. Video 5 (0:29-0:32) 3G3 decay with lingering 3f (D5 589.1Hz) — Zero D5 jump & Zero B0 ghost", buf);
    }


    // =========================================================================
    // Test 5: Video 5 Exact Acoustic Room Environment — Continuous 30.33 Hz (-30.6c B0) Fan/Motor Hum
    //         Below Idle Gate (-62 dBFS) While Plucking & Letting 6E2, 4D3, 3G3, 2B3, 1E4 Decay to Silence!
    // Reproduces 0:09 (30.33Hz), 0:50-0:57 (30.24Hz 7s latch), 1:02 (30.48Hz), 1:15 (30.42Hz), 1:22 (30.33Hz)!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0; // 60% sensitivity in Video 5

        const double notes[5] = {82.55, 146.88, 196.24, 246.70, 329.81};
        const std::size_t N = kSr * 16;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(183805);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        double fanPh = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            // Breathing ~30.33 Hz (1820 RPM fan/compressor) sub-bass wave right below -60 dBFS idle gate!
            const double fanHz = 30.33 + 0.12 * std::sin(2.0 * kPi * 0.18 * t);
            const double fanAmp = 0.00088 * (0.82 + 0.18 * std::sin(2.0 * kPi * 0.35 * t));
            fanPh += 2.0 * kPi * fanHz / kSr;
            pcm[n] = static_cast<float>(fanAmp * std::sin(fanPh) + lp * 0.00030 + w * 0.00010);
        }

        // Pluck 6E2, 4D3, 3G3, 2B3, 1E4 every 3.0 seconds with full natural decay into the 30.33 Hz fan floor
        for (int s = 0; s < 5; ++s) {
            const std::size_t startN = static_cast<std::size_t>((0.6 + s * 3.0) * kSr);
            const double f0 = notes[s];
            const double amps[6] = {(s == 0 ? 0.08 : 0.45), 0.85, 1.00, 0.45, 0.25, 0.15};
            double ph[6] = {};
            for (std::size_t kN = 0; kN < static_cast<std::size_t>(2.8 * kSr) && (startN + kN) < N; ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.003);
                double sig = 0.0;
                for (int h = 0; h < 6; ++h) {
                    const double k = h + 1.0;
                    if (f0 * k > 5000.0) break;
                    const double stiff = std::exp2((0.85 * (k * k - 1.0)) / 1200.0);
                    ph[h] += 2.0 * kPi * (f0 * k * stiff) / kSr;
                    sig += 0.024 * atk * amps[h] * std::exp(-td / (0.95 / (1.0 + 0.20 * h))) * std::sin(ph[h]);
                }
                pcm[startN + kN] += static_cast<float>(sig);
            }
        }

        const auto frames = runSignal(cfg, pcm);
        int b0LatchFrames = 0;
        int validGuitarFrames = 0;
        for (const auto& f : frames) {
            if (f.mono.detection != Detection::tracked) continue;
            if (f.mono.targetHz < 65.0) ++b0LatchFrames;
            else ++validGuitarFrames;
        }
        char buf[180];
        std::snprintf(buf, sizeof(buf), "guitarFrames=%d, B0_30.3Hz_fan_latch_frames=%d", validGuitarFrames, b0LatchFrames);
        check(validGuitarFrames >= 200 && b0LatchFrames == 0,
              "[SYNTH] 5. Video 5 (0:09/0:50/1:02/1:15/1:22) 30.33 Hz room fan + 5 guitar plucks/decays — Zero B0 latch", buf);
    }


    // =========================================================================
    // Test 6: Video 6 (1000031839.mp4) 14x Pre-Amplified 30.35 Hz (-41 dBFS, 8.5x baseGate!) Apartment Standing Wave
    //         + Whisper-Soft 2:00 AM Plucks (SMALLER than the 30.35 Hz room wave!), Polarization Beat Rebounds
    //         on 4D3 (3f=A4 440.3Hz), 2B3 (2f=B4 493.4Hz), 1E4 (2f=E5 661.5Hz), & Soft 6E2 Re-Plucks (1:27-1:40)!
    // =========================================================================
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.gateDbfs = -60.0; // baseGate = 0.0010

        const std::size_t N = kSr * 20;
        std::vector<float> pcm(N, 0.0f);
        std::mt19937 rng(183906);
        std::normal_distribution<double> norm(0.0, 1.0);
        double lp = 0.0;
        double roomPh = 0.0;

        for (std::size_t n = 0; n < N; ++n) {
            const double t = static_cast<double>(n) / kSr;
            const double w = norm(rng);
            lp = 0.994 * lp + 0.006 * w;
            // LOUD 14x-amplified 30.35 Hz (-29c B0) room standing wave: amplitude 0.0115 (RMS = 0.0081 > 8x baseGate!!)
            const double fRoom = 30.35 + 0.08 * std::sin(2.0 * kPi * 0.21 * t);
            const double aRoom = 0.0115 * (0.86 + 0.14 * std::sin(2.0 * kPi * 0.42 * t));
            roomPh += 2.0 * kPi * fRoom / kSr;
            pcm[n] = static_cast<float>(aRoom * std::sin(roomPh) + lp * 0.00028 + w * 0.00010);
        }

        struct PluckSpec {
            double tStart;
            double f0;
            double targetHz;
            double amp; // Deliberately smaller than the 0.0115 room wave!
            double w1, w2, w3, w4;
        };
        const PluckSpec plucks[8] = {
            {0.8,  82.36,  82.4069, 0.0045, 0.10, 0.35, 1.00, 0.40}, // 6E2 (3f=B3 dominant!)
            {3.1,  109.89, 110.000, 0.0042, 0.22, 1.00, 0.65, 0.55}, // 5A2
            {5.4,  146.86, 146.832, 0.0044, 0.32, 0.48, 1.00, 0.30}, // 4D3 (3f=A4 440.5Hz dominant + beat rebound!)
            {7.7,  196.15, 195.998, 0.0042, 0.60, 0.85, 0.70, 0.25}, // 3G3
            {10.0, 246.72, 246.942, 0.0040, 0.30, 1.00, 0.35, 0.20}, // 2B3 (2f=B4 493.4Hz dominant + beat rebound!)
            {12.3, 329.85, 329.628, 0.0038, 0.15, 1.00, 0.16, 0.20}, // 1E4 (2f=E5 661.5Hz 6.7x stronger than 1f!)
            {14.8, 82.45,  82.4069, 0.0028, 0.12, 0.45, 1.00, 0.45}, // Whisper-soft 6E2 re-pluck #1 (1:28-1:34!)
            {17.2, 82.60,  82.4069, 0.0030, 0.12, 0.45, 1.00, 0.45}, // Whisper-soft 6E2 re-pluck #2 (1:35-1:41!)
        };

        for (int pIdx = 0; pIdx < 8; ++pIdx) {
            const auto& ps = plucks[pIdx];
            const std::size_t s0 = static_cast<std::size_t>(ps.tStart * kSr);
            const double ws[4] = {ps.w1, ps.w2, ps.w3, ps.w4};
            double ph[4] = {};
            for (std::size_t kN = 0; kN < static_cast<std::size_t>(2.0 * kSr) && (s0 + kN) < N; ++kN) {
                const double td = static_cast<double>(kN) / kSr;
                const double atk = 1.0 - std::exp(-td / 0.003);
                // Add realistic 0.45 Hz polarization beat rebound on 1f & 2f while 3f/2f lingers!
                const double beat12 = 0.22 + 0.78 * std::pow(std::cos(2.0 * kPi * 0.44 * td), 2.0);
                double sig = 0.0;
                for (int h = 0; h < 4; ++h) {
                    const double k = h + 1.0;
                    const double stiff = std::exp2((0.75 * (k * k - 1.0)) / 1200.0);
                    ph[h] += 2.0 * kPi * (ps.f0 * k * stiff) / kSr;
                    const double env = std::exp(-td / (0.85 / (1.0 + 0.16 * h))) * ((h == 0) ? beat12 : 1.0);
                    sig += ps.amp * atk * ws[h] * env * std::sin(ph[h]);
                }
                pcm[s0 + kN] += static_cast<float>(sig);
            }
        }

        const auto frames = runSignal(cfg, pcm);
        int b0Bb0FalseFrames = 0;
        int overtoneFlipFrames = 0;
        int lockedPluckCount = 0;
        std::string summary;

        for (const auto& f : frames) {
            if (f.mono.detection != Detection::tracked) continue;
            if (f.mono.targetHz < 65.0) ++b0Bb0FalseFrames;
        }
        for (int pIdx = 0; pIdx < 8; ++pIdx) {
            const auto& ps = plucks[pIdx];
            int hit = 0, flip = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t < ps.tStart + 0.12 || t > ps.tStart + 2.05) continue;
                if (f.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(f.mono.targetHz, ps.targetHz)) < 25.0) ++hit;
                else if (f.mono.targetHz > ps.targetHz * 1.4) { ++flip; ++overtoneFlipFrames; }
            }
            if (hit >= 15) ++lockedPluckCount;
            char item[32];
            std::snprintf(item, sizeof(item), "P%d(%d/%d) ", pIdx + 1, hit, flip);
            summary += item;
        }
        char buf[240];
        std::snprintf(buf, sizeof(buf), "B0_Bb0=%d, flips=%d, plucks=%d/8 [%s]",
                      b0Bb0FalseFrames, overtoneFlipFrames, lockedPluckCount, summary.c_str());
        check(b0Bb0FalseFrames == 0 && overtoneFlipFrames == 0 && lockedPluckCount == 8,
              "[SYNTH] 6. Video 6 (1000031839.mp4) 14x-gain 30.35Hz room wave (8.5x gate!) + 8 whisper-soft plucks", buf);
    }

    std::printf("\nVideo 5 (1000031838.mp4) Regression failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
