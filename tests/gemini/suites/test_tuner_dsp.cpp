#include <cmath>
#include <cstdio>
#include <cstdlib>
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

struct PinkRumbleGen {
    std::mt19937 rng{12345};
    std::normal_distribution<double> norm{0.0, 1.0};
    double b0 = 0.0, b1 = 0.0, b2 = 0.0;
    double lp1 = 0.0, lp2 = 0.0;
    double phaseHum = 0.0;

    float next(double rumbleAmp = 0.0016, double humHz = 58.27, double humAmp = 0.0004, double whiteAmp = 0.00015) {
        const double w = norm(rng);
        const double alpha = 1.0 - std::exp(-2.0 * kPi * 42.0 / kSr);
        lp1 += alpha * (w - lp1);
        lp2 += alpha * (lp1 - lp2);
        b0 = 0.99765 * b0 + w * 0.0990460;
        b1 = 0.96300 * b1 + w * 0.2965164;
        b2 = 0.57000 * b2 + w * 1.0526913;
        const double pink = (b0 + b1 + b2 + w * 0.1848) * 0.08;

        phaseHum += 2.0 * kPi * humHz / kSr;
        if (phaseHum > 2.0 * kPi) phaseHum -= 2.0 * kPi;
        const double hum = std::sin(phaseHum) * humAmp;

        return static_cast<float>(lp2 * rumbleAmp * 3.2 + pink * whiteAmp + hum);
    }
};

void addPluckedString(std::vector<float>& buf,
                      std::size_t startSample,
                      std::size_t numSamples,
                      double f0,
                      double amp,
                      const std::vector<double>& harmWeights,
                      double baseDecaySec,
                      bool phoneMicRolloff = true,
                      double beatHz = 0.0,
                      double inharmB = 0.00004) {
    std::vector<double> phases(harmWeights.size(), 0.0);
    for (std::size_t n = 0; n < numSamples && (startSample + n) < buf.size(); ++n) {
        const double t = static_cast<double>(n) / kSr;
        const double envAttack = 1.0 - std::exp(-t / 0.0025);
        const double pitchStretch = 1.0 + 0.0020 * std::exp(-t / 0.085);
        double sample = 0.0;
        for (std::size_t h = 0; h < harmWeights.size(); ++h) {
            const double k = static_cast<double>(h + 1);
            const double w = harmWeights[h];
            if (w <= 0.0) continue;
            const double stiff = std::sqrt(1.0 + inharmB * k * k);
            const double fh = f0 * k * stiff * pitchStretch;
            if (fh >= kSr * 0.45) break;
            double micGain = 1.0;
            if (phoneMicRolloff) {
                const double r = fh / 95.0;
                micGain = (r * r) / (1.0 + r * r);
            }
            const double tauH = baseDecaySec / (1.0 + 0.28 * (k - 1.0));
            double envH = std::exp(-t / tauH);
            if (beatHz > 0.0 && h <= 2) {
                const double beat = 0.575 + 0.425 * std::cos(2.0 * kPi * beatHz * (1.0 + 0.3 * h) * t);
                envH *= beat;
            }
            phases[h] += 2.0 * kPi * fh / kSr;
            if (phases[h] > 2.0 * kPi) phases[h] -= 2.0 * kPi;
            sample += amp * envAttack * w * micGain * envH * std::sin(phases[h]);
        }
        buf[startSample + n] += static_cast<float>(sample);
    }
}

std::vector<Frame> runSignal(Config cfg, const std::vector<float>& pcm) {
    Tuner tuner(cfg);
    std::vector<Frame> frames;
    constexpr std::size_t kChunk = 512;
    for (std::size_t pos = 0; pos < pcm.size(); pos += kChunk) {
        const std::size_t cnt = std::min(kChunk, pcm.size() - pos);
        tuner.push(&pcm[pos], cnt, [&](const Frame& f) { frames.push_back(f); });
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

    // 1. Video Bug 0:26 (4D3 146.83 Hz plucked while 5A2 110.00 Hz still rings!)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::fast;
        cfg.gateDbfs = -58.0;

        std::vector<float> pcm(kSr * 5, 0.0f);
        PinkRumbleGen bg;
        for (float& s : pcm) s = bg.next(0.0009, 58.27, 0.0002, 0.0001);
        addPluckedString(pcm, static_cast<std::size_t>(0.2 * kSr), static_cast<std::size_t>(4.8 * kSr),
                         110.00, 0.055, {0.75, 1.00, 0.65, 0.40, 0.25, 0.15}, 2.8, true);
        addPluckedString(pcm, static_cast<std::size_t>(1.8 * kSr), static_cast<std::size_t>(3.2 * kSr),
                         146.83, 0.070, {0.90, 0.95, 0.55, 0.32, 0.18, 0.10}, 2.5, true);

        const auto frames = runSignal(cfg, pcm);
        int d3Frames = 0, d1Frames = 0;
        double lastHz = 0.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 2.05 && t <= 4.3 && f.mono.detection == Detection::tracked) {
                lastHz = f.mono.hz;
                if (std::abs(hzToCents(f.mono.hz, 146.83)) < 25.0) ++d3Frames;
                if (std::abs(hzToCents(f.mono.hz, 36.71)) < 40.0) ++d1Frames;
            }
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "D3=%d, D1_subharm=%d, sampleHz=%.2f", d3Frames, d1Frames, lastHz);
        check(d3Frames >= 75 && d1Frames == 0, "1. Unmuted 5A2 -> 4D3 (No D1 36.7Hz subharmonic lock)", buf);
    }

    // 2. Video Bug 0:34 (3G3 196.00 Hz plucked while 4D3 146.83 Hz still rings!)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::fast;
        cfg.gateDbfs = -58.0;

        std::vector<float> pcm(kSr * 5, 0.0f);
        PinkRumbleGen bg;
        for (float& s : pcm) s = bg.next(0.0009, 58.27, 0.0002, 0.0001);
        addPluckedString(pcm, static_cast<std::size_t>(0.2 * kSr), static_cast<std::size_t>(4.8 * kSr),
                         146.83, 0.062, {0.90, 0.95, 0.55, 0.32, 0.18, 0.10}, 2.8, true);
        addPluckedString(pcm, static_cast<std::size_t>(1.8 * kSr), static_cast<std::size_t>(3.2 * kSr),
                         196.00, 0.072, {1.00, 0.85, 0.50, 0.28, 0.15, 0.08}, 2.5, true);

        const auto frames = runSignal(cfg, pcm);
        int g3Frames = 0, g1Frames = 0;
        double lastHz = 0.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 2.05 && t <= 4.3 && f.mono.detection == Detection::tracked) {
                lastHz = f.mono.hz;
                if (std::abs(hzToCents(f.mono.hz, 196.00)) < 25.0) ++g3Frames;
                if (std::abs(hzToCents(f.mono.hz, 49.00)) < 40.0) ++g1Frames;
            }
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "G3=%d, G1_subharm=%d, sampleHz=%.2f", g3Frames, g1Frames, lastHz);
        check(g3Frames >= 75 && g1Frames == 0, "2. Unmuted 4D3 -> 3G3 (No G1 49.0Hz subharmonic lock)", buf);
    }

    // 3. Unmuted 2B3 -> 1E4 (4th) AND Violin G3 -> D4 (5th)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::standard;
        cfg.gateDbfs = -58.0;

        std::vector<float> pcm1(kSr * 4, 0.0f);
        addPluckedString(pcm1, static_cast<std::size_t>(0.1 * kSr), static_cast<std::size_t>(3.9 * kSr),
                         246.94, 0.055, {1.0, 0.7, 0.4, 0.2}, 2.4, true);
        addPluckedString(pcm1, static_cast<std::size_t>(1.4 * kSr), static_cast<std::size_t>(2.6 * kSr),
                         329.63, 0.070, {1.0, 0.75, 0.45, 0.25}, 2.4, true);
        const auto f1 = runSignal(cfg, pcm1);
        int e4Frames = 0, e2Frames = 0;
        for (const auto& f : f1) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 1.65 && t <= 3.5 && f.mono.detection == Detection::tracked) {
                if (std::abs(hzToCents(f.mono.hz, 329.63)) < 25.0) ++e4Frames;
                if (std::abs(hzToCents(f.mono.hz, 82.41)) < 40.0) ++e2Frames;
            }
        }

        std::vector<float> pcm2(kSr * 4, 0.0f);
        addPluckedString(pcm2, static_cast<std::size_t>(0.1 * kSr), static_cast<std::size_t>(3.9 * kSr),
                         196.00, 0.055, {1.0, 0.8, 0.5, 0.3}, 2.4, true);
        addPluckedString(pcm2, static_cast<std::size_t>(1.4 * kSr), static_cast<std::size_t>(2.6 * kSr),
                         293.66, 0.070, {1.0, 0.8, 0.5, 0.3}, 2.4, true);
        const auto f2 = runSignal(cfg, pcm2);
        int d4Frames = 0, g2Frames = 0;
        for (const auto& f : f2) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 1.65 && t <= 3.5 && f.mono.detection == Detection::tracked) {
                if (std::abs(hzToCents(f.mono.hz, 293.66)) < 25.0) ++d4Frames;
                if (std::abs(hzToCents(f.mono.hz, 98.00)) < 40.0) ++g2Frames;
            }
        }

        char buf[180];
        std::snprintf(buf, sizeof(buf), "E4=%d(E2=%d), ViolinD4=%d(G2=%d)", e4Frames, e2Frames, d4Frames, g2Frames);
        check(e4Frames >= 60 && e2Frames == 0 && d4Frames >= 60 && g2Frames == 0,
              "3. Unmuted B3->E4 (4th) & Violin G3->D4 (5th) dyad immunity", buf);
    }

    // 4. Video Bug 0:09-0:11, 0:17-0:20, 0:57 (6E2 decay tail + non-stationary 46Hz/35Hz/58.3Hz room rumble swells!)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::fast;
        cfg.gateDbfs = -58.0;

        std::vector<float> pcm(kSr * 8, 0.0f);
        PinkRumbleGen bg;
        for (std::size_t i = 0; i < pcm.size(); ++i) {
            const double t = static_cast<double>(i) / kSr;
            double s = bg.next(0.0010, 58.27, 0.0002, 0.00012);
            // At t=3.8..4.8s (during 6E2 dying tail): non-stationary 46.25 Hz (F#1) & 34.65 Hz (C#1) room rumble swell!
            if (t >= 3.8 && t <= 4.8) {
                const double w = std::sin(kPi * (t - 3.8) / 1.0);
                s += 0.0022 * w * std::sin(2.0 * kPi * 46.25 * t) + 0.0020 * w * std::sin(2.0 * kPi * 34.65 * t);
            }
            // At t=6.0..7.2s (post-decay idle silence, like 0:57 in video): non-stationary 58.6 Hz (Bb1 +10c) HVAC/hum swell!
            if (t >= 6.0 && t <= 7.2) {
                const double w = std::sin(kPi * (t - 6.0) / 1.2);
                s += 0.0024 * w * std::sin(2.0 * kPi * 58.60 * t);
            }
            pcm[i] = static_cast<float>(s);
        }

        addPluckedString(pcm, static_cast<std::size_t>(0.5 * kSr), static_cast<std::size_t>(3.8 * kSr),
                         82.41, 0.085, {0.45, 1.00, 0.85, 0.60, 0.40, 0.25, 0.15}, 1.05, true);

        const auto frames = runSignal(cfg, pcm);
        int e2Frames = 0, sub68FalseFrames = 0, postSilenceFalseFrames = 0;
        double worstE2Cents = 0.0;
        double sampleFalseHz = 0.0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (f.mono.detection == Detection::tracked) {
                if (std::abs(hzToCents(f.mono.hz, 82.41)) < 35.0) {
                    ++e2Frames;
                    const double c = hzToCents(f.mono.hz, 82.41);
                    if (std::abs(c) > std::abs(worstE2Cents) && t > 1.0) worstE2Cents = c;
                }
                if (f.mono.hz < 68.0) {
                    ++sub68FalseFrames;
                    sampleFalseHz = f.mono.hz;
                }
                if (t >= 5.5) {
                    ++postSilenceFalseFrames;
                    sampleFalseHz = f.mono.hz;
                }
            }
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "E2=%d, sub68_false=%d, idle_false=%d (sample=%.2fHz), worstCents=%.1f",
                      e2Frames, sub68FalseFrames, postSilenceFalseFrames, sampleFalseHz, worstE2Cents);
        check(e2Frames >= 55 && sub68FalseFrames == 0 && postSilenceFalseFrames == 0 && worstE2Cents > -9.5,
              "4. 6E2 decay tail & idle 58.6Hz/46Hz/35Hz room rumble swells (No F#1/C#1/Bb1)", buf);
    }

    // 5. Video Bug 1:04 & 1:09-1:14 (POLY 6-string Guitar idle 5A ghost & chord decay sustain)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::poly;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::fast;
        cfg.gateDbfs = -58.0;
        cfg.stringCount = 6;
        cfg.targetsHz = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};

        std::vector<float> pcm(kSr * 7, 0.0f);
        PinkRumbleGen bg;
        for (std::size_t i = 0; i < pcm.size(); ++i) {
            const double t = static_cast<double>(i) / kSr;
            // Realistic brief (~70 ms) room/guitar-body sympathetic bump near 110 Hz during pre-strum silence (1:04)!
            double bump110 = 0.0;
            if (t >= 0.90 && t <= 0.975) {
                const double w = std::sin(kPi * (t - 0.90) / 0.075);
                bump110 = 0.0017 * w * std::sin(2.0 * kPi * 109.2 * t);
            }
            pcm[i] = static_cast<float>(bg.next(0.0011, 60.0, 0.0003, 0.00018) + bump110);
        }

        const std::size_t strumStart = static_cast<std::size_t>(2.5 * kSr);
        const std::size_t strumLen = static_cast<std::size_t>(4.4 * kSr);
        addPluckedString(pcm, strumStart,        strumLen, 82.4069,  0.045, {0.50, 1.0, 0.75, 0.55, 0.35, 0.20}, 3.2, true, 0.8);
        addPluckedString(pcm, strumStart + 600,  strumLen, 110.0000, 0.048, {0.75, 1.0, 0.65, 0.45, 0.25, 0.15}, 3.0, true, 0.9);
        addPluckedString(pcm, strumStart + 1200, strumLen, 146.8324, 0.046, {0.95, 0.9, 0.55, 0.30, 0.18},       2.5, true, 1.2);
        addPluckedString(pcm, strumStart + 1800, strumLen, 195.9977, 0.044, {1.00, 0.8, 0.45, 0.25, 0.12},       2.3, true, 1.4);
        addPluckedString(pcm, strumStart + 2400, strumLen, 246.9417, 0.040, {1.00, 0.7, 0.38, 0.18},             2.0, true, 1.6);
        addPluckedString(pcm, strumStart + 3000, strumLen, 329.6276, 0.038, {1.00, 0.65, 0.32, 0.15},            1.9, true, 1.7);

        const auto frames = runSignal(cfg, pcm);
        int idleGhostFrames = 0;
        int allSixSustainFrames = 0;
        int sustainWindowFrames = 0;
        int flickerDrops[6] = {0, 0, 0, 0, 0, 0};
        bool wasOn[6] = {false, false, false, false, false, false};

        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t < 2.40) {
                for (std::size_t s = 0; s < 6; ++s) {
                    if (f.strings[s].detection == Detection::tracked) ++idleGhostFrames;
                }
            } else if (t >= 2.85 && t <= 4.60) {
                ++sustainWindowFrames;
                int trackedCnt = 0;
                for (std::size_t s = 0; s < 6; ++s) {
                    const bool on = (f.strings[s].detection == Detection::tracked);
                    if (on) ++trackedCnt;
                    if (wasOn[s] && !on) ++flickerDrops[s];
                    wasOn[s] = on;
                }
                if (trackedCnt == 6) ++allSixSustainFrames;
            }
        }
        const int totalFlickerDrops = flickerDrops[0] + flickerDrops[1] + flickerDrops[2] +
                                      flickerDrops[3] + flickerDrops[4] + flickerDrops[5];
        char buf[200];
        std::snprintf(buf, sizeof(buf), "idleGhosts=%d, all6Frames=%d/%d, drops=[%d,%d,%d,%d,%d,%d]",
                      idleGhostFrames, allSixSustainFrames, sustainWindowFrames,
                      flickerDrops[0], flickerDrops[1], flickerDrops[2],
                      flickerDrops[3], flickerDrops[4], flickerDrops[5]);
        check(idleGhostFrames == 0 && allSixSustainFrames >= static_cast<int>(sustainWindowFrames * 0.82) && totalFlickerDrops <= 1,
              "5. POLY 6-string idle 5A ghost immunity & anti-flicker chord sustain", buf);
    }

    // 6. Regression — Real 4/5-String Bass Missing-1f on Phone MIC (B0, D1, E1, G1, A1)
    {
        const double bassTargets[] = {30.8677, 36.7081, 41.2034, 48.9994, 55.0000};
        bool allBassOk = true;
        std::string detail;
        for (double target : bassTargets) {
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.responseMode = ResponseMode::standard;
            cfg.gateDbfs = -58.0;

            std::vector<float> pcm(kSr * 3, 0.0f);
            addPluckedString(pcm, static_cast<std::size_t>(0.15 * kSr), static_cast<std::size_t>(2.8 * kSr),
                             target, 0.095, {0.08, 0.85, 1.00, 0.90, 0.72, 0.55, 0.38, 0.25}, 2.6, true, 0.0, 0.00003);
            const auto frames = runSignal(cfg, pcm);
            int good = 0, wrong = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= 0.55 && t <= 2.4 && f.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(f.mono.hz, target)) < 18.0) ++good;
                    else ++wrong;
                }
            }
            char item[64];
            std::snprintf(item, sizeof(item), "%.1fHz(%d/%d) ", target, good, wrong);
            detail += item;
            if (good < 45 || wrong > 3) allBassOk = false;
        }
        check(allBassOk, "6. Regression: 5-String Bass B0/D1/E1/G1/A1 missing-1f on Phone MIC", detail.c_str());
    }

    // 7. Regression — Pure Sine Calibrator (440 Hz, 55 Hz MIC high-SNR, 41.2 Hz Pickup), High C7 (2093 Hz), Weak-1f 6E2
    {
        bool okAll = true;
        std::string detail;
        for (double sineHz : {440.0, 55.0, 2093.0}) {
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.responseMode = ResponseMode::standard;
            cfg.gateDbfs = -58.0;

            std::vector<float> pcm(kSr * 2, 0.0f);
            for (std::size_t i = 0; i < pcm.size(); ++i) {
                pcm[i] = static_cast<float>(0.05 * std::sin(2.0 * kPi * sineHz * static_cast<double>(i) / kSr));
            }
            const auto frames = runSignal(cfg, pcm);
            int good = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= 0.45 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.hz, sineHz)) < 1.5) {
                    ++good;
                }
            }
            char item[64];
            std::snprintf(item, sizeof(item), "sine%.0f(%d) ", sineHz, good);
            detail += item;
            if (good < 40) okAll = false;
        }

        // Piezo pickup 41.2 Hz pure low E1
        {
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::pickup;
            cfg.responseMode = ResponseMode::standard;
            cfg.gateDbfs = -58.0;
            std::vector<float> pcm(kSr * 2, 0.0f);
            for (std::size_t i = 0; i < pcm.size(); ++i) {
                pcm[i] = static_cast<float>(0.04 * std::sin(2.0 * kPi * 41.2034 * static_cast<double>(i) / kSr));
            }
            const auto frames = runSignal(cfg, pcm);
            int good = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= 0.45 && f.mono.detection == Detection::tracked &&
                    std::abs(hzToCents(f.mono.hz, 41.2034)) < 1.5) {
                    ++good;
                }
            }
            char item[64];
            std::snprintf(item, sizeof(item), "piezo41Hz(%d) ", good);
            detail += item;
            if (good < 40) okAll = false;
        }

        // Unplugged electric 6E2 (weak 1f, huge 2f/3f/4f where 4f == 329.63 Hz 1E4!)
        {
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::mic;
            cfg.responseMode = ResponseMode::standard;
            cfg.gateDbfs = -58.0;
            std::vector<float> pcm(kSr * 3, 0.0f);
            addPluckedString(pcm, static_cast<std::size_t>(0.15 * kSr), static_cast<std::size_t>(2.8 * kSr),
                             82.4069, 0.08, {0.10, 0.90, 0.85, 1.00, 0.60, 0.40}, 2.4, true);
            const auto frames = runSignal(cfg, pcm);
            int good = 0, octErr = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= 0.5 && t <= 2.3 && f.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(f.mono.hz, 82.4069)) < 15.0) ++good;
                    else ++octErr;
                }
            }
            char item[64];
            std::snprintf(item, sizeof(item), "weak6E2(%d/%d)", good, octErr);
            detail += item;
            if (good < 50 || octErr > 2) okAll = false;
        }
        check(okAll, "7. Regression: Pure sine (440/55/2093Hz), Piezo 41Hz, & weak-1f 6E2", detail.c_str());
    }

    std::printf("\nTotal failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
