#include "tuner.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

namespace {

constexpr double kTwoPi = 6.28318530717958647692;

double noteHz(int midiFromA4) {
    return 440.0 * std::exp2(static_cast<double>(midiFromA4) / 12.0);
}

double centsDiff(double a, double b) {
    return 1200.0 * std::log2(std::max(1e-9, a) / std::max(1e-9, b));
}

// Mirrors Android native bridge mic pre-gain (15.5x smooth limiter)
struct SmoothMicPreGain {
    float g = 15.5f;
    void process(float* buf, std::size_t n) {
        constexpr float kTarget = 15.5f;
        constexpr float kCeil = 0.88f;
        for (std::size_t i = 0; i < n; ++i) {
            const float a = std::fabs(buf[i]);
            const float maxG = (a > 1e-6f) ? std::min(kTarget, kCeil / a) : kTarget;
            if (maxG < g) {
                g = maxG;
            } else {
                g += 0.0004f * (maxG - g);
            }
            buf[i] = std::clamp(buf[i] * g, -0.95f, 0.95f);
        }
    }
};

void addPianoNote(std::vector<float>& pcm,
                  int sr,
                  double tStart,
                  double f0,
                  double amp,
                  double tau1f,
                  double bStiff = -1.0,
                  bool addHammerThud = true) {
    const std::size_t i0 = static_cast<std::size_t>(std::max(0.0, tStart * sr));
    if (i0 >= pcm.size()) return;
    if (bStiff < 0.0) bStiff = (f0 >= 900.0) ? 0.00014 : 0.000045;
    const int maxHarm = (f0 >= 2200.0) ? 3 : ((f0 >= 1200.0) ? 5 : 8);
    std::uint32_t lcg = static_cast<std::uint32_t>(f0 * 97.0 + tStart * 1000.0) ^ 0x9E3779B9u;
    double thudLp = 0.0;
    const double lpAlpha = 1.0 - std::exp(-kTwoPi * 165.0 / static_cast<double>(sr));
    for (std::size_t i = i0; i < pcm.size(); ++i) {
        const double dt = static_cast<double>(i - i0) / static_cast<double>(sr);
        if (dt > tau1f * 6.5) break;
        const double attack = std::min(1.0, dt / 0.0035);
        double s = 0.0;
        for (int k = 1; k <= maxHarm; ++k) {
            const double fk = f0 * static_cast<double>(k) *
                std::sqrt(1.0 + bStiff * static_cast<double>(k * k - 1));
            if (fk >= 0.465 * static_cast<double>(sr)) break;
            const double relK = (f0 >= 1500.0)
                ? ((k == 1) ? 1.0 : 0.24 / std::pow(static_cast<double>(k), 1.35))
                : ((f0 < 130.0 && k == 1) ? 0.55 : (1.0 / std::pow(static_cast<double>(k), 0.88)));
            const double tauK = tau1f / (1.0 + 0.34 * static_cast<double>(k - 1));
            s += (amp * relK) * std::exp(-dt / tauK) *
                 std::sin(kTwoPi * fk * dt + 0.37 * static_cast<double>(k));
        }
        if (addHammerThud && dt < 0.028) {
            // Realistic low-Q wooden keybed/hammer broadband impact thump (<165 Hz)
            lcg = lcg * 1664525u + 1013904223u;
            const double wn = (static_cast<double>(lcg >> 8) / 8388608.0) - 1.0;
            thudLp += lpAlpha * (wn - thudLp);
            const double thudEnv = std::exp(-dt / 0.0065) * std::min(1.0, dt / 0.0012);
            s += (amp * 0.55) * thudEnv * thudLp;
        }
        pcm[i] += static_cast<float>(attack * s);
    }
}

struct LegatoPairMetrics {
    int n1Hits = 0;
    int n2Hits = 0;
    int stuckOn1 = 0;
    int bounceBackTo1 = 0;
    int wrongOther = 0;
    double firstN2DelayMs = -1.0;
};

LegatoPairMetrics runTwoNoteLegato(int sr,
                                   model110::NoiseSuppression nsMode,
                                   double f1,
                                   double tau1,
                                   double f2,
                                   double tau2,
                                   double amp2Ratio,
                                   double gapSec = 0.32) {
    const double tPre = 0.50;
    const double t1 = tPre;
    const double t2 = t1 + gapSec;
    const double totalSec = t2 + 0.92;
    std::vector<float> pcm(static_cast<std::size_t>(totalSec * sr), 0.0f);

    // Base amplitude scaled before 15.5x mic pre-gain (matches live phone capture level)
    const double baseAmp = 0.042;
    addPianoNote(pcm, sr, t1, f1, baseAmp, tau1);
    addPianoNote(pcm, sr, t2, f2, baseAmp * amp2Ratio, tau2);

    SmoothMicPreGain preGain{};
    preGain.process(pcm.data(), pcm.size());

    model110::Config cfg{};
    cfg.sampleRate = sr;
    cfg.mode = model110::Mode::mono;
    cfg.inputProfile = model110::InputProfile::mic;
    cfg.noiseSuppression = nsMode;
    cfg.gateDbfs = (nsMode == model110::NoiseSuppression::strong) ? -68.0 : -66.0;
    cfg.referenceHz = 440.0;

    model110::Tuner tuner(cfg);
    LegatoPairMetrics m{};
    bool acquiredN2 = false;
    int consecN2 = 0;

    const std::size_t block = 256;
    for (std::size_t pos = 0; pos < pcm.size(); pos += block) {
        const std::size_t n = std::min(block, pcm.size() - pos);
        const double tEnd = static_cast<double>(pos + n) / static_cast<double>(sr);
        tuner.push(pcm.data() + pos, n, [&](const model110::Frame& fr) {
            if (fr.mono.detection != model110::Detection::tracked || fr.mono.hz <= 0.0) {
                return;
            }
            const double hz = fr.mono.hz;
            const bool is1 = std::abs(centsDiff(hz, f1)) <= 48.0;
            const bool is2 = std::abs(centsDiff(hz, f2)) <= 48.0;
            if (tEnd >= t1 && tEnd < t2) {
                if (is1) ++m.n1Hits;
                else ++m.wrongOther;
            } else if (tEnd >= t2) {
                if (is2) {
                    ++m.n2Hits;
                    if (m.firstN2DelayMs < 0.0) {
                        m.firstN2DelayMs = (tEnd - t2) * 1000.0;
                    }
                    if (++consecN2 >= 2) acquiredN2 = true;
                } else if (is1) {
                    consecN2 = 0;
                    if (!acquiredN2) {
                        ++m.stuckOn1;
                    } else if (tEnd >= t2 + 0.14) {
                        ++m.bounceBackTo1;
                    }
                } else {
                    consecN2 = 0;
                    if (tEnd >= t2 + 0.09) ++m.wrongOther;
                }
            }
        });
    }
    return m;
}

} // namespace

int main() {
    int passed = 0;
    int failed = 0;
    auto check = [&](bool ok, const char* label, const char* detail = "") {
        if (ok) {
            ++passed;
            std::printf("  [PASS] %s %s\n", label, detail);
        } else {
            ++failed;
            std::printf("  [FAIL] %s %s\n", label, detail);
        }
    };

    std::printf("=== Suite 20: All-Register Semitone, Whole-Tone & Melodic Leap Legato ===\n");

    // -------------------------------------------------------------------------
    // 1. User-reported undamped treble piano transitions (tau2 < tau1!)
    //    across 48 kHz & 44.1 kHz, Standard & Strong, amp2 = 0.70 and soft 0.48
    // -------------------------------------------------------------------------
    struct CaseSpec {
        const char* name;
        int m1;
        double tau1;
        int m2;
        double tau2;
        double maxDelayMs;
    };
    const std::array<CaseSpec, 13> trebleAndUpperCases = {{
        {"G6 -> A6 (upward whole-tone)",   22, 0.78, 24, 0.30, 145.0},
        {"G#6 -> A6 (upward semitone)",    23, 0.72, 24, 0.30, 145.0},
        {"C7 -> D7 (upward whole-tone)",   27, 0.48, 29, 0.17, 145.0},
        {"C#7 -> D7 (upward semitone)",    28, 0.42, 29, 0.17, 145.0},
        {"D7 -> E7 (upward whole-tone)",   29, 0.38, 31, 0.16, 145.0},
        {"A7 -> B7 (top-octave whole)",    36, 0.24, 38, 0.14, 150.0},
        {"B7 -> C8 (top-octave semitone)", 38, 0.22, 39, 0.13, 150.0},
        {"A6 -> G6 (downward whole-tone)", 24, 0.52, 22, 0.70, 145.0},
        {"A6 -> G#6 (downward semitone)",  24, 0.52, 23, 0.65, 145.0},
        {"D7 -> C7 (downward whole-tone)", 29, 0.34, 27, 0.48, 145.0},
        {"D6 -> C6 (across 1145 Hz down)", 17, 0.90, 15, 1.00, 155.0},
        {"G6 -> D7 (upward 5th leap)",     22, 0.78, 29, 0.18, 145.0},
        {"D7 -> G6 (downward 5th leap)",   29, 0.38, 22, 0.72, 145.0},
    }};

    for (const auto& cs : trebleAndUpperCases) {
        for (int sr : {48000, 44100}) {
            for (auto ns : {model110::NoiseSuppression::standard, model110::NoiseSuppression::strong}) {
                for (double amp2 : {0.70, 0.48}) {
                    const auto m = runTwoNoteLegato(sr, ns, noteHz(cs.m1), cs.tau1,
                                                    noteHz(cs.m2), cs.tau2, amp2, 0.32);
                    char buf[256];
                    std::snprintf(buf, sizeof(buf),
                                  "[%dHz %s amp2=%.2f] n1=%d n2=%d delay=%.1fms bounce=%d wrong=%d",
                                  sr, (ns == model110::NoiseSuppression::strong ? "Strong" : "Std"),
                                  amp2, m.n1Hits, m.n2Hits, m.firstN2DelayMs, m.bounceBackTo1, m.wrongOther);
                    const bool ok = (m.n1Hits >= 5 &&
                                     m.n2Hits >= 6 &&
                                     m.firstN2DelayMs >= 0.0 &&
                                     m.firstN2DelayMs <= cs.maxDelayMs &&
                                     m.bounceBackTo1 == 0 &&
                                     m.wrongOther <= 1);
                    if (!ok || (sr == 48000 && ns == model110::NoiseSuppression::standard && amp2 == 0.48)) {
                        check(ok, cs.name, buf);
                    } else {
                        ++passed;
                    }
                }
            }
        }
    }

    // -------------------------------------------------------------------------
    // 2. Pedaled Low, Mid & Cross-Register Legato (sustain pedal held down!)
    // -------------------------------------------------------------------------
    const std::array<CaseSpec, 11> midLowCases = {{
        {"E2 -> F#2 (bass whole-tone)",      -29, 1.80, -27, 1.60, 225.0},
        {"A2 -> B2 (bass whole-tone)",       -24, 1.75, -22, 1.55, 210.0},
        {"C3 -> D3 (low-mid whole-tone)",    -21, 1.65, -19, 1.45, 195.0},
        {"E3 -> G3 (low-mid minor 3rd)",     -17, 1.60, -14, 1.40, 185.0},
        {"B3 -> C4 (midrange semitone)",     -10, 1.50,  -9, 1.35, 185.0},
        {"C4 -> D4 (midrange whole-tone)",    -9, 1.50,  -7, 1.30, 175.0},
        {"C4 -> E4 (midrange major 3rd)",     -9, 1.50,  -5, 1.25, 175.0},
        {"C4 -> G4 (midrange perfect 5th)",   -9, 1.50,  -2, 1.20, 175.0},
        {"G4 -> C4 (downward perfect 5th)",   -2, 1.35,  -9, 1.45, 175.0},
        {"G5 -> A5 (upper-mid whole-tone)",   10, 1.10,  12, 0.95, 155.0},
        {"A5 -> D6 (cross-1145Hz 4th leap)",  12, 1.05,  17, 0.75, 155.0},
    }};

    for (const auto& cs : midLowCases) {
        for (auto ns : {model110::NoiseSuppression::standard, model110::NoiseSuppression::strong}) {
            for (double amp2 : {0.72, 0.52}) {
                const auto m = runTwoNoteLegato(48000, ns, noteHz(cs.m1), cs.tau1,
                                                noteHz(cs.m2), cs.tau2, amp2, 0.36);
                char buf[256];
                std::snprintf(buf, sizeof(buf),
                              "[48kHz %s amp2=%.2f] n1=%d n2=%d delay=%.1fms bounce=%d wrong=%d",
                              (ns == model110::NoiseSuppression::strong ? "Strong" : "Std"),
                              amp2, m.n1Hits, m.n2Hits, m.firstN2DelayMs, m.bounceBackTo1, m.wrongOther);
                const bool ok = (m.n1Hits >= 5 &&
                                 m.n2Hits >= 8 &&
                                 m.firstN2DelayMs >= 0.0 &&
                                 m.firstN2DelayMs <= cs.maxDelayMs &&
                                 m.bounceBackTo1 == 0 &&
                                 m.wrongOther <= 1);
                if (!ok || (ns == model110::NoiseSuppression::standard && amp2 == 0.52)) {
                    check(ok, cs.name, buf);
                } else {
                    ++passed;
                }
            }
        }
    }

    // -------------------------------------------------------------------------
    // 3. Return Trills (G6 -> A6 -> G6, C7 -> D7 -> C7): verify suppressedLegato_
    //    clears immediately when the first key is genuinely re-struck!
    // -------------------------------------------------------------------------
    for (int pairIdx = 0; pairIdx < 2; ++pairIdx) {
        const double fA = (pairIdx == 0) ? noteHz(22) : noteHz(27); // G6 or C7
        const double fB = (pairIdx == 0) ? noteHz(24) : noteHz(29); // A6 or D7
        const double tauA = (pairIdx == 0) ? 0.78 : 0.48;
        const double tauB = (pairIdx == 0) ? 0.30 : 0.18;
        const int sr = 48000;
        const double t1 = 0.50, t2 = 0.82, t3 = 1.14;
        std::vector<float> pcm(static_cast<std::size_t>(2.00 * sr), 0.0f);
        addPianoNote(pcm, sr, t1, fA, 0.042, tauA);
        // Same-string hammer contact at t3 damps key A's earlier oscillation over ~8 ms before launching the new wave,
        // while undamped neighbor key B (added below) continues ringing freely across t3!
        for (std::size_t i = static_cast<std::size_t>(t3 * sr); i < pcm.size(); ++i) {
            const double dtRestrike = static_cast<double>(i - static_cast<std::size_t>(t3 * sr)) / sr;
            pcm[i] *= static_cast<float>(std::exp(-dtRestrike / 0.008));
        }
        addPianoNote(pcm, sr, t2, fB, 0.042 * 0.58, tauB);
        addPianoNote(pcm, sr, t3, fA, 0.042 * 0.62, tauA);
        SmoothMicPreGain pg{};
        pg.process(pcm.data(), pcm.size());

        model110::Config cfg{};
        cfg.sampleRate = sr;
        cfg.mode = model110::Mode::mono;
        cfg.inputProfile = model110::InputProfile::mic;
        model110::Tuner tuner(cfg);

        int hits1 = 0, hits2 = 0, hits3 = 0;
        double delay3Ms = -1.0;
        for (std::size_t pos = 0; pos < pcm.size(); pos += 256) {
            const std::size_t n = std::min<std::size_t>(256, pcm.size() - pos);
            const double tEnd = static_cast<double>(pos + n) / sr;
            tuner.push(pcm.data() + pos, n, [&](const model110::Frame& fr) {
                if (fr.mono.detection != model110::Detection::tracked) return;
                const double hz = fr.mono.hz;
                if (tEnd >= t1 && tEnd < t2 && std::abs(centsDiff(hz, fA)) <= 48.0) ++hits1;
                if (tEnd >= t2 && tEnd < t3 && std::abs(centsDiff(hz, fB)) <= 48.0) ++hits2;
                if (tEnd >= t3 && std::abs(centsDiff(hz, fA)) <= 48.0) {
                    ++hits3;
                    if (delay3Ms < 0.0) delay3Ms = (tEnd - t3) * 1000.0;
                }
            });
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "hits=(%d, %d, %d) returnDelay=%.1fms", hits1, hits2, hits3, delay3Ms);
        check(hits1 >= 6 && hits2 >= 6 && hits3 >= 8 && delay3Ms >= 0.0 && delay3Ms <= 145.0,
              (pairIdx == 0) ? "Return trill G6 -> A6 -> G6" : "Return trill C7 -> D7 -> C7", buf);
    }

    // -------------------------------------------------------------------------
    // 4. 4-Note Undamped Treble Chromatic/Scale Run (C7 -> C#7 -> D7 -> D#7)
    //    with progressively shorter taus and all 4 strings ringing simultaneously
    // -------------------------------------------------------------------------
    {
        const int sr = 48000;
        const std::array<double, 4> fs = {noteHz(27), noteHz(28), noteHz(29), noteHz(30)};
        const std::array<double, 4> taus = {0.52, 0.44, 0.34, 0.22};
        const std::array<double, 4> ts = {0.50, 0.80, 1.10, 1.40};
        std::vector<float> pcm(static_cast<std::size_t>(2.30 * sr), 0.0f);
        for (int i = 0; i < 4; ++i) {
            addPianoNote(pcm, sr, ts[i], fs[i], 0.042 * (1.0 - 0.10 * i), taus[i]);
        }
        SmoothMicPreGain pg{};
        pg.process(pcm.data(), pcm.size());

        model110::Config cfg{};
        cfg.sampleRate = sr;
        cfg.mode = model110::Mode::mono;
        cfg.inputProfile = model110::InputProfile::mic;
        model110::Tuner tuner(cfg);

        std::array<int, 4> hits{};
        int lateBounce = 0;
        for (std::size_t pos = 0; pos < pcm.size(); pos += 256) {
            const std::size_t n = std::min<std::size_t>(256, pcm.size() - pos);
            const double tEnd = static_cast<double>(pos + n) / sr;
            tuner.push(pcm.data() + pos, n, [&](const model110::Frame& fr) {
                if (fr.mono.detection != model110::Detection::tracked) return;
                const double hz = fr.mono.hz;
                for (int i = 0; i < 4; ++i) {
                    const double tNext = (i < 3) ? ts[i + 1] : 2.30;
                    if (tEnd >= ts[i] && tEnd < tNext && std::abs(centsDiff(hz, fs[i])) <= 48.0) {
                        ++hits[i];
                    }
                }
                if (tEnd >= ts[3] + 0.14) {
                    for (int oldI = 0; oldI < 3; ++oldI) {
                        if (std::abs(centsDiff(hz, fs[oldI])) <= 48.0) ++lateBounce;
                    }
                }
            });
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "hits=(%d, %d, %d, %d) lateBounce=%d",
                      hits[0], hits[1], hits[2], hits[3], lateBounce);
        check(hits[0] >= 5 && hits[1] >= 5 && hits[2] >= 5 && hits[3] >= 5 && lateBounce == 0,
              "4-note undamped run C7 -> C#7 -> D7 -> D#7", buf);
    }

    // -------------------------------------------------------------------------
    // 5. Non-Regression Guards:
    //    (a) Single note with deep dual-polarization beating + -24 dB sympathetic
    //        neighbor hum must NEVER false-switch!
    //    (b) Continuous peg bend G3 -> G#3 -> G3 must track both ways unblocked!
    // -------------------------------------------------------------------------
    {
        const int sr = 48000;
        std::vector<float> pcm(static_cast<std::size_t>(2.20 * sr), 0.0f);
        const double fMain = noteHz(22); // G6
        const double fSymp = noteHz(24); // A6 sympathetic string at -24 dB
        for (std::size_t i = static_cast<std::size_t>(0.50 * sr); i < pcm.size(); ++i) {
            const double dt = static_cast<double>(i - static_cast<std::size_t>(0.50 * sr)) / sr;
            const double beat = 0.55 + 0.45 * std::cos(kTwoPi * 2.1 * dt);
            const double envSymp = (1.0 - std::exp(-dt / 0.18)) * std::exp(-dt / 0.90);
            double s = 0.042 * beat * std::exp(-dt / 0.85) * std::sin(kTwoPi * fMain * dt)
                     + 0.042 * 0.063 * envSymp * std::sin(kTwoPi * fSymp * dt);
            pcm[i] = static_cast<float>(std::min(1.0, dt / 0.004) * s);
        }
        SmoothMicPreGain pg{};
        pg.process(pcm.data(), pcm.size());

        model110::Config cfg{};
        cfg.sampleRate = sr;
        model110::Tuner tuner(cfg);
        int mainHits = 0, falseSwitch = 0;
        for (std::size_t pos = 0; pos < pcm.size(); pos += 256) {
            const std::size_t n = std::min<std::size_t>(256, pcm.size() - pos);
            tuner.push(pcm.data() + pos, n, [&](const model110::Frame& fr) {
                if (fr.mono.detection != model110::Detection::tracked) return;
                if (std::abs(centsDiff(fr.mono.hz, fMain)) <= 48.0) ++mainHits;
                else ++falseSwitch;
            });
        }
        char buf[128];
        std::snprintf(buf, sizeof(buf), "mainHits=%d falseSwitch=%d", mainHits, falseSwitch);
        check(mainHits >= 20 && falseSwitch == 0, "Beating G6 + -24 dB sympathetic A6 immunity", buf);
    }

    {
        const int sr = 48000;
        std::vector<float> pcm(static_cast<std::size_t>(2.80 * sr), 0.0f);
        const double fG3 = noteHz(-14);
        const double fGs3 = noteHz(-13);
        double phase = 0.0;
        for (std::size_t i = static_cast<std::size_t>(0.40 * sr); i < pcm.size(); ++i) {
            const double dt = static_cast<double>(i - static_cast<std::size_t>(0.40 * sr)) / sr;
            double cShift = 0.0;
            if (dt >= 0.50 && dt < 1.00) cShift = 100.0 * ((dt - 0.50) / 0.50);
            else if (dt >= 1.00 && dt < 1.50) cShift = 100.0;
            else if (dt >= 1.50 && dt < 2.00) cShift = 100.0 * (1.0 - (dt - 1.50) / 0.50);
            const double fInst = fG3 * std::exp2(cShift / 1200.0);
            phase += kTwoPi * fInst / sr;
            double s = 0.0;
            for (int k = 1; k <= 5; ++k) {
                s += (0.045 / k) * std::exp(-dt / 3.2) * std::sin(k * phase);
            }
            pcm[i] = static_cast<float>(std::min(1.0, dt / 0.005) * s);
        }
        SmoothMicPreGain pg{};
        pg.process(pcm.data(), pcm.size());

        model110::Config cfg{};
        cfg.sampleRate = sr;
        model110::Tuner tuner(cfg);
        int g3Early = 0, gs3Mid = 0, g3Return = 0;
        for (std::size_t pos = 0; pos < pcm.size(); pos += 256) {
            const std::size_t n = std::min<std::size_t>(256, pcm.size() - pos);
            const double tEnd = static_cast<double>(pos + n) / sr;
            tuner.push(pcm.data() + pos, n, [&](const model110::Frame& fr) {
                if (fr.mono.detection != model110::Detection::tracked) return;
                if (tEnd >= 0.50 && tEnd < 0.88 && std::abs(centsDiff(fr.mono.hz, fG3)) <= 45.0) ++g3Early;
                if (tEnd >= 1.48 && tEnd < 1.88 && std::abs(centsDiff(fr.mono.hz, fGs3)) <= 45.0) ++gs3Mid;
                if (tEnd >= 2.48 && std::abs(centsDiff(fr.mono.hz, fG3)) <= 45.0) ++g3Return;
            });
        }
        char buf[128];
        std::snprintf(buf, sizeof(buf), "g3Early=%d gs3Mid=%d g3Return=%d", g3Early, gs3Mid, g3Return);
        check(g3Early >= 6 && gs3Mid >= 8 && g3Return >= 6, "Continuous peg bend G3 -> G#3 -> G3 unblocked", buf);
    }

    std::printf("=== Suite 20 Summary: %d passed, %d failed ===\n", passed, failed);
    return (failed == 0) ? 0 : 1;
}
