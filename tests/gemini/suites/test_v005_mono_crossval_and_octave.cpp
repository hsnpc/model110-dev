#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>

#include "tuner.hpp"

using namespace model110;

namespace {
constexpr double kPi = 3.14159265358979323846;

double hzToCents(double hz, double ref) {
    return 1200.0 * std::log2(std::max(1e-9, hz) / std::max(1e-9, ref));
}

std::vector<Frame> runPcm(const Config& cfg, const std::vector<float>& pcm) {
    Tuner tuner(cfg);
    std::vector<Frame> out;
    for (std::size_t p = 0; p < pcm.size(); p += 192) {
        tuner.push(&pcm[p], std::min<std::size_t>(192, pcm.size() - p),
                   [&](const Frame& f) { out.push_back(f); });
    }
    return out;
}

std::vector<float> makeOctaveWave(double f0, double durS, int sr) {
    const std::size_t N = static_cast<std::size_t>(std::lround(durS * sr));
    std::vector<float> y(N, 0.0f);
    for (std::size_t i = 0; i < N; ++i) {
        const double t = static_cast<double>(i) / sr;
        const double atk = std::min(1.0, t / 0.004);
        double s = 0.0;
        for (int k = 1; k <= 8; ++k) {
            if (k * f0 >= std::min(17800.0, sr * 0.45)) break;
            s += (0.09 / std::pow(static_cast<double>(k), 0.85)) *
                 std::sin((2.0 * kPi * f0 * t + 0.31) * k) *
                 std::exp(-t * (1.10 + 0.15 * k));
        }
        y[i] = static_cast<float>(s * atk);
    }
    return y;
}
}  // namespace

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // =========================================================================
    // Test 1: Sustain Beat-Null Immunity & Peg-Turn Coexistence (Standard & Strong)
    // =========================================================================
    {
        constexpr int kSr = 48000;
        double worstHoldStd = 0.0, worstHoldStr = 0.0;
        double turnErrStd = 99.0, turnErrStr = 99.0;

        for (int modeIdx = 0; modeIdx < 2; ++modeIdx) {
            const auto ns = (modeIdx == 0) ? NoiseSuppression::standard : NoiseSuppression::strong;
            for (double deltaC : {0.0, -3.0}) {
                const double f0 = 110.0;  // A2
                const std::size_t pre = static_cast<std::size_t>(0.8 * kSr);
                const std::size_t N = static_cast<std::size_t>(2.2 * kSr);
                std::vector<float> pcm(pre + N, 0.0f);
                std::array<double, 7> ph{};
                for (std::size_t i = 0; i < 7; ++i) ph[i] = 0.41 * static_cast<double>(i + 1);
                double p1 = 0.0;
                for (std::size_t n = 0; n < N; ++n) {
                    const double t = static_cast<double>(n) / kSr;
                    const double rc = deltaC * std::clamp((t - 1.0) / 0.15, 0.0, 1.0);
                    const double fi = f0 * std::exp2(rc / 1200.0);
                    p1 += 2.0 * kPi * fi / kSr;
                    double s = 0.0;
                    for (int k = 1; k <= 7; ++k) {
                        const double env = (0.12 / std::pow(static_cast<double>(k), 0.85)) *
                                           std::exp(-t * (1.15 + 0.14 * k)) *
                                           (1.0 + 0.95 * std::cos(2.0 * kPi * 0.94 * t + 0.02 * k));
                        s += env * std::sin(k * p1 + 0.41 * k);
                    }
                    pcm[pre + n] = static_cast<float>(s * std::min(1.0, t / 0.006));
                }
                Config cfg;
                cfg.sampleRate = kSr;
                cfg.mode = Mode::mono;
                cfg.inputProfile = InputProfile::mic;
                cfg.noiseSuppression = ns;
                cfg.gateDbfs = (modeIdx == 0) ? -66.0 : -68.0;
                const auto frames = runPcm(cfg, pcm);
                double maxAbsHold = 0.0;
                std::vector<double> settled;
                for (const auto& f : frames) {
                    const double t = static_cast<double>(f.inputSamples) / kSr - 0.8;
                    if (f.mono.detection != Detection::tracked) continue;
                    const double c = hzToCents(f.mono.hz, f0);
                    if (deltaC == 0.0 && t >= 0.45) {
                        maxAbsHold = std::max(maxAbsHold, std::abs(c));
                    } else if (deltaC != 0.0 && t >= 1.35 && t <= 1.65) {
                        settled.push_back(std::abs(c - deltaC));
                    }
                }
                if (deltaC == 0.0) {
                    if (modeIdx == 0) worstHoldStd = maxAbsHold;
                    else worstHoldStr = maxAbsHold;
                } else if (!settled.empty()) {
                    std::sort(settled.begin(), settled.end());
                    const double medErr = settled[settled.size() / 2];
                    if (modeIdx == 0) turnErrStd = medErr;
                    else turnErrStr = medErr;
                }
            }
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf),
                      "A2_beatHold(std=%.3fc, strong=%.3fc), A2_-3c_turnErr(std=%.3fc, strong=%.3fc)",
                      worstHoldStd, worstHoldStr, turnErrStd, turnErrStr);
        check(worstHoldStd <= 0.25 && worstHoldStr <= 0.25 && turnErrStd <= 0.35 && turnErrStr <= 0.35,
              "1. Sustain A2 Beat-Null Immunity & -3c Peg-Turn Coexistence (Std & Strong)", buf);
    }

    // =========================================================================
    // Test 2: Treble Carrier Modulo-Pi Trichord Phase-Reversal Stability (C7 Std & Strong)
    // =========================================================================
    {
        constexpr int kSr = 48000;
        const double f0 = 2093.0045;  // C7
        double worstC7Std = 0.0, worstC7Str = 0.0;
        int trackedStd = 0, trackedStr = 0;

        for (int modeIdx = 0; modeIdx < 2; ++modeIdx) {
            const std::size_t pre = static_cast<std::size_t>(0.6 * kSr);
            const std::size_t N = static_cast<std::size_t>(1.6 * kSr);
            std::vector<float> pcm(pre + N, 0.0f);
            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                double s = 0.0;
                for (int k = 1; k <= 3; ++k) {
                    const double a = (0.10 / std::pow(static_cast<double>(k), 0.85)) *
                                     std::exp(-t * (1.10 + 0.15 * k)) *
                                     std::cos(k * (2.0 * kPi * 0.00115 * f0 * (t - 0.68) + 0.5 * kPi));
                    s += a * std::sin(2.0 * kPi * k * f0 * t + 0.41 * k);
                }
                pcm[pre + n] = static_cast<float>(s * std::min(1.0, t / 0.005));
            }
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.noiseSuppression = (modeIdx == 0) ? NoiseSuppression::standard : NoiseSuppression::strong;
            cfg.gateDbfs = -66.0;
            const auto frames = runPcm(cfg, pcm);
            double maxC = 0.0;
            int cnt = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr - 0.6;
                if (t < 0.45 || f.mono.detection != Detection::tracked) continue;
                ++cnt;
                maxC = std::max(maxC, std::abs(hzToCents(f.mono.hz, f0)));
            }
            if (modeIdx == 0) { worstC7Std = maxC; trackedStd = cnt; }
            else { worstC7Str = maxC; trackedStr = cnt; }
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf),
                      "C7_trichordReversal(std_fr=%d maxErr=%.3fc, strong_fr=%d maxErr=%.3fc)",
                      trackedStd, worstC7Std, trackedStr, worstC7Str);
        check(trackedStd >= 45 && trackedStr >= 45 && worstC7Std <= 0.35 && worstC7Str <= 0.35,
              "2. Treble Carrier Modulo-Pi Trichord Phase-Reversal Stability (Std & Strong)", buf);
    }

    // =========================================================================
    // Test 3: C8 +50..+55c Upper Chromatic Margin & >+56c / >4800 Hz Rejection
    // =========================================================================
    {
        constexpr int kSr = 48000;
        const double c8Ref = 440.0 * std::exp2(39.0 / 12.0);
        int cold55Frames = 0, wrongTarget55 = 0, above57Frames = 0, above4800Frames = 0;
        double settled55Cents = 0.0;

        auto runC8Case = [&](double a4, double offsetC) {
            const double target = a4 * std::exp2(39.0 / 12.0);
            const double fPlay = target * std::exp2(offsetC / 1200.0);
            const std::size_t pre = static_cast<std::size_t>(0.5 * kSr);
            const std::size_t N = static_cast<std::size_t>(0.75 * kSr);
            std::vector<float> pcm(pre + N, 0.0f);
            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                pcm[pre + n] = static_cast<float>(0.075 * std::sin(2.0 * kPi * fPlay * t) *
                                                  std::min(1.0, t / 0.004) * std::exp(-5.0 * t));
            }
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.referenceHz = a4;
            cfg.gateDbfs = -66.0;
            return runPcm(cfg, pcm);
        };

        for (const auto& f : runC8Case(440.0, 55.0)) {
            if (f.mono.detection != Detection::tracked) continue;
            ++cold55Frames;
            if (std::abs(hzToCents(f.mono.targetHz, c8Ref)) > 0.02) ++wrongTarget55;
            settled55Cents = f.mono.cents;
        }
        for (const auto& f : runC8Case(440.0, 57.0)) {
            if (f.mono.detection == Detection::tracked) ++above57Frames;
        }
#ifdef MODEL110_GUARDED_C8
        // The 4.8 kHz ceiling was retired in v0.0.7. Apply the same
        // accuracy and range checks at the usual reference and its top limit.
        int wrongTarget490 = 0, above57Frames490 = 0;
        double settled490 = 0.0;
        const double c8At490 = 490.0 * std::exp2(39.0 / 12.0);
        for (const auto& f : runC8Case(490.0, 55.0)) {
            if (f.mono.detection != Detection::tracked) continue;
            ++above4800Frames;
            if (std::abs(hzToCents(f.mono.targetHz, c8At490)) > 0.02) ++wrongTarget490;
            settled490 = f.mono.cents;
        }
        for (const auto& f : runC8Case(490.0, 57.0)) {
            if (f.mono.detection == Detection::tracked) ++above57Frames490;
        }
        char buf[256];
        std::snprintf(buf, sizeof(buf),
            "C8+55c(440=%d/%.2fc,490=%d/%.2fc,wrongTarget=%d), +57c(440=%d,490=%d)",
            cold55Frames, settled55Cents, above4800Frames, settled490,
            wrongTarget55 + wrongTarget490, above57Frames, above57Frames490);
        check(cold55Frames >= 12 && wrongTarget55 == 0 && std::abs(settled55Cents - 55.0) <= 0.15 &&
              above57Frames == 0 && above4800Frames >= 12 && wrongTarget490 == 0 &&
              std::abs(settled490 - 55.0) <= 0.15 && above57Frames490 == 0,
              "3. C8 +55c tracking and +57c rejection at A4 = 440 Hz and 490 Hz", buf);
#else
        for (const auto& f : runC8Case(490.0, 55.0)) {
            if (f.mono.detection == Detection::tracked) ++above4800Frames;
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf),
                      "C8+55c(frames=%d, wrongTarget=%d, cents=%.2fc), C8+57c=%d, A4=490_C8+55c(>4.8k)=%d",
                      cold55Frames, wrongTarget55, settled55Cents, above57Frames, above4800Frames);
        check(cold55Frames >= 12 && wrongTarget55 == 0 && std::abs(settled55Cents - 55.0) <= 0.15 &&
              above57Frames == 0 && above4800Frames == 0,
              "3. C8 +50..+55c Upper Chromatic Boundary & >+56c / >4800 Hz Cutoff", buf);
#endif
    }

    // =========================================================================
    // Test 4: 44.1 kHz & 48 kHz Treble Decay Subharmonic Guard + Hard C8 Over Keybed Thud
    // =========================================================================
    {
        int totalDetected = 0, subharmWrong = 0;
        for (int sr : {44100, 48000}) {
            for (double f0 : {2093.00, 2637.02, 3322.44, 4186.01}) {
                const std::size_t pre = static_cast<std::size_t>(0.6 * sr);
                const std::size_t N = static_cast<std::size_t>(0.9 * sr);
                std::vector<float> pcm(pre + N, 0.0f);
                std::mt19937 rng(static_cast<unsigned>(sr + static_cast<int>(f0)));
                std::normal_distribution<double> norm(0.0, 1.0);
                for (std::size_t n = 0; n < N; ++n) {
                    const double t = static_cast<double>(n) / sr;
                    const double atk = std::min(1.0, t / 0.003);
                    const double thud = 0.055 * std::sin(2.0 * kPi * 168.0 * t) * atk * std::exp(-t * 42.0);
                    double note = 0.0;
                    for (int k = 1; k <= 4; ++k) {
                        const double fk = f0 * k * std::sqrt(1.0 + 0.00032 * (k * k - 1));
                        if (fk >= sr * 0.44) break;
                        note += (0.068 / k) * std::sin(2.0 * kPi * fk * t + 0.2 * k) *
                                atk * std::exp(-t * (6.2 + 1.8 * k));
                    }
                    pcm[pre + n] = static_cast<float>(thud + note + 0.00008 * norm(rng));
                }
                Config cfg;
                cfg.sampleRate = sr;
                cfg.mode = Mode::mono;
                cfg.inputProfile = InputProfile::mic;
                cfg.gateDbfs = -66.0;
                const auto frames = runPcm(cfg, pcm);
                int good = 0;
                for (const auto& f : frames) {
                    if (f.mono.detection != Detection::tracked) continue;
                    if (std::abs(hzToCents(f.mono.hz, f0)) <= 50.0) ++good;
                    else ++subharmWrong;
                }
                if (good >= 6) ++totalDetected;
            }
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "44.1_48k_trebleKeys=%d/8, subharmonicOrThudWrong=%d",
                      totalDetected, subharmWrong);
        check(totalDetected == 8 && subharmWrong == 0,
              "4. 44.1/48 kHz Treble Decay 1/2 & 1/3 Subharmonic Guard + C8 Over Thud", buf);
    }

    // =========================================================================
    // Test 5: Seamless Upward-Octave-Over-Resonance (C6->C7, C7->C8, G5->G6 @ 44.1/48 kHz)
    //         vs Bright Single-Note Overtone Collision Immunity (C6h2, C6h4, E2h20, G3h12)
    // =========================================================================
    {
        int octSwitchesOk = 0, octLateWrong = 0;
        const std::pair<double, double> pairs[] = {
            {1046.5023, 2093.0045},  // C6 -> C7
            {2093.0045, 4186.0090},  // C7 -> C8
            {783.9909,  1567.9817},  // G5 -> G6
        };
        for (int sr : {44100, 48000}) {
            for (const auto& pr : pairs) {
                auto v = makeOctaveWave(pr.first, 1.40, sr);
                const std::size_t idx = static_cast<std::size_t>(std::lround(0.65 * sr));
                const auto w2 = makeOctaveWave(pr.second, 0.75, sr);
                for (std::size_t i = idx; i < v.size(); ++i) {
                    const double dt = static_cast<double>(i - idx) / sr;
                    v[i] = static_cast<float>(v[i] * std::exp(-dt / 0.030) +
                                              ((i - idx < w2.size()) ? w2[i - idx] : 0.0f));
                }
                std::vector<float> pcm(static_cast<std::size_t>(0.8 * sr), 0.0f);
                pcm.insert(pcm.end(), v.begin(), v.end());
                Config cfg;
                cfg.sampleRate = sr;
                cfg.mode = Mode::mono;
                cfg.inputProfile = InputProfile::mic;
                cfg.gateDbfs = -66.0;
                const auto frames = runPcm(cfg, pcm);
                int beforeGood = 0, afterGood = 0;
                double firstSwitchMs = -1.0;
                for (const auto& f : frames) {
                    const double t = static_cast<double>(f.inputSamples) / sr;
                    if (f.mono.detection != Detection::tracked) continue;
                    if (t >= 0.80 && t < 1.40) {
                        if (std::abs(hzToCents(f.mono.hz, pr.first)) < 50.0) ++beforeGood;
                    } else if (t >= 1.45 && t < 2.15) {
                        if (std::abs(hzToCents(f.mono.hz, pr.second)) < 50.0) {
                            ++afterGood;
                            if (firstSwitchMs < 0.0) firstSwitchMs = (t - 1.45) * 1000.0;
                        } else if (t >= 1.67) {
                            ++octLateWrong;
                        }
                    }
                }
                if (beforeGood >= 15 && afterGood >= 18 && firstSwitchMs >= 0.0 && firstSwitchMs <= 145.0) {
                    ++octSwitchesOk;
                }
            }
        }

        // Adversarial bright single notes (2f/4f/12f/20f +18 dB stronger than 1f) must NOT false-jump!
        struct BrightSpec { double f0; int hotOrder; };
        const BrightSpec brights[] = {
            {1046.5023, 2}, {1046.5023, 4}, {82.4069, 20}, {195.9977, 12}
        };
        int brightLocked = 0, brightFalseOct = 0;
        constexpr int kSr = 48000;
        for (const auto& bs : brights) {
            const std::size_t pre = static_cast<std::size_t>(0.6 * kSr);
            const std::size_t N = static_cast<std::size_t>(0.68 * kSr);
            std::vector<float> pcm(pre + N, 0.0f);
            const int maxK = std::max(bs.hotOrder + 1, 7);
            for (std::size_t n = 0; n < N; ++n) {
                const double t = static_cast<double>(n) / kSr;
                double s = 0.0;
                for (int k = 1; k < maxK; ++k) {
                    if (k * bs.f0 >= 0.44 * kSr) break;
                    const double a = (k == bs.hotOrder)
                        ? 0.13
                        : (0.13 * 0.12 / std::pow(static_cast<double>(k), 0.56));
                    const double fk = bs.f0 * k * std::sqrt(1.0 + 0.00005 * (k * k - 1));
                    s += a * std::sin(2.0 * kPi * fk * t + 0.15 * k);
                }
                pcm[pre + n] = static_cast<float>(s * std::min(1.0, t / 0.004) * std::exp(-2.0 * t));
            }
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.gateDbfs = -66.0;
            const auto frames = runPcm(cfg, pcm);
            int good = 0;
            for (const auto& f : frames) {
                if (f.mono.detection != Detection::tracked) continue;
                if (std::abs(hzToCents(f.mono.hz, bs.f0)) <= 50.0) ++good;
                else ++brightFalseOct;
            }
            if (good >= 15) ++brightLocked;
        }

        char buf[220];
        std::snprintf(buf, sizeof(buf),
                      "upwardOctaves_44_48k=%d/6(lateWrong=%d), singleBrightCollision=%d/4(falseOctave=%d)",
                      octSwitchesOk, octLateWrong, brightLocked, brightFalseOct);
        check(octSwitchesOk == 6 && octLateWrong == 0 && brightLocked == 4 && brightFalseOct == 0,
              "5. Seamless Upward-Octave-Over-Resonance (C6->C7, C7->C8, G5->G6) vs Bright-Note Immunity", buf);
    }

    std::printf("\nv0.0.5 Cross-Validated MONO & Upward-Octave Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
