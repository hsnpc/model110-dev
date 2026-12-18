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

double hzToCents(double hz, double ref) { return 1200.0 * std::log2(hz / ref); }

void addPluckedString(std::vector<float>& buf,
                      std::size_t startSample,
                      std::size_t numSamples,
                      double f0,
                      double amp,
                      const std::vector<double>& harmWeights,
                      double baseDecaySec,
                      bool phoneMicRolloff = true) {
    std::vector<double> phases(harmWeights.size(), 0.0);
    for (std::size_t n = 0; n < numSamples && (startSample + n) < buf.size(); ++n) {
        const double t = static_cast<double>(n) / kSr;
        const double envAttack = 1.0 - std::exp(-t / 0.0025);
        const double pitchStretch = 1.0 + 0.0018 * std::exp(-t / 0.085);
        double sample = 0.0;
        for (std::size_t h = 0; h < harmWeights.size(); ++h) {
            const double k = static_cast<double>(h + 1);
            const double w = harmWeights[h];
            if (w <= 0.0) continue;
            const double stiff = std::sqrt(1.0 + 0.00004 * k * k);
            const double fh = f0 * k * stiff * pitchStretch;
            if (fh >= kSr * 0.45) break;
            double micGain = 1.0;
            if (phoneMicRolloff) {
                const double r = fh / 95.0;
                micGain = (r * r) / (1.0 + r * r);
            }
            const double tauH = baseDecaySec / (1.0 + 0.28 * (k - 1.0));
            const double envH = std::exp(-t / tauH);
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

    // Torture A: Reverse-order unmuted sequential tuning (3G3 -> 4D3, and 4D3 -> 5A2, and 5A2 -> 6E2!)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::standard;
        cfg.gateDbfs = -58.0;

        // Pluck 4D3 (146.83) at t=0.2s, then pluck 5A2 (110.00) at t=1.8s while 4D3 still rings!
        std::vector<float> pcm(kSr * 5, 0.0f);
        addPluckedString(pcm, static_cast<std::size_t>(0.2 * kSr), static_cast<std::size_t>(4.8 * kSr),
                         146.83, 0.060, {0.90, 0.95, 0.55, 0.32, 0.18}, 2.6, true);
        addPluckedString(pcm, static_cast<std::size_t>(1.8 * kSr), static_cast<std::size_t>(3.2 * kSr),
                         110.00, 0.072, {0.70, 1.00, 0.65, 0.40, 0.25, 0.15}, 2.6, true);

        const auto frames = runSignal(cfg, pcm);
        int a2Frames = 0, d1Frames = 0, stuckD3Frames = 0;
        for (const auto& f : frames) {
            const double t = static_cast<double>(f.inputSamples) / kSr;
            if (t >= 2.10 && t <= 4.2 && f.mono.detection == Detection::tracked) {
                if (std::abs(hzToCents(f.mono.hz, 110.00)) < 25.0) ++a2Frames;
                if (std::abs(hzToCents(f.mono.hz, 36.71)) < 40.0) ++d1Frames;
                if (std::abs(hzToCents(f.mono.hz, 146.83)) < 25.0) ++stuckD3Frames;
            }
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "A2=%d, D1_subharm=%d, stuckD3=%d", a2Frames, d1Frames, stuckD3Frames);
        check(a2Frames >= 70 && d1Frames == 0, "A. Reverse unmuted 4D3 -> 5A2 switch", buf);
    }

    // Torture B: POLY Single-String Pluck Isolation (plucking ONLY 6E2 or ONLY 5A2 must NOT light 2B3 / 1E4!)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::poly;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::fast;
        cfg.gateDbfs = -58.0;
        cfg.stringCount = 6;
        cfg.targetsHz = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};

        std::vector<float> pcm(kSr * 3, 0.0f);
        addPluckedString(pcm, static_cast<std::size_t>(0.2 * kSr), static_cast<std::size_t>(2.6 * kSr),
                         82.4069, 0.075, {0.60, 1.00, 0.80, 0.60, 0.35, 0.20, 0.12, 0.08}, 2.5, true);
        const auto frames = runSignal(cfg, pcm);
        int e2Lit = 0, falseOtherLit = 0;
        for (const auto& f : frames) {
            if (f.strings[0].detection == Detection::tracked) ++e2Lit;
            for (std::size_t s = 1; s < 6; ++s) {
                if (f.strings[s].detection == Detection::tracked) ++falseOtherLit;
            }
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "6E_lit=%d, false_other_strings=%d", e2Lit, falseOtherLit);
        check(e2Lit >= 60 && falseOtherLit == 0, "B. POLY single-string 6E2 pluck harmonic isolation", buf);
    }

    // Torture C: Video 0:17 exact scenario (6E2 decaying while subtle 41.2 Hz E1 room mode exists)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::fast;
        cfg.gateDbfs = -58.0;

        std::vector<float> pcm(kSr * 6, 0.0f);
        for (std::size_t i = 0; i < pcm.size(); ++i) {
            const double t = static_cast<double>(i) / kSr;
            // Subtle 41.4 Hz low-frequency room swell right as 6E2 decays (t=2.8..4.5s)
            const double w = (t >= 2.8 && t <= 4.5) ? std::sin(kPi * (t - 2.8) / 1.7) : 0.0;
            pcm[i] = static_cast<float>(0.0020 * w * std::sin(2.0 * kPi * 41.4 * t));
        }
        addPluckedString(pcm, static_cast<std::size_t>(0.3 * kSr), static_cast<std::size_t>(4.0 * kSr),
                         82.4069, 0.080, {0.45, 1.00, 0.75, 0.50, 0.30}, 1.00, true);

        const auto frames = runSignal(cfg, pcm);
        int e2Frames = 0, e1SubOctFrames = 0;
        for (const auto& f : frames) {
            if (f.mono.detection == Detection::tracked) {
                if (std::abs(hzToCents(f.mono.hz, 82.41)) < 35.0) ++e2Frames;
                if (f.mono.hz < 65.0) ++e1SubOctFrames;
            }
        }
        char buf[160];
        std::snprintf(buf, sizeof(buf), "E2=%d, E1_suboctave_drop=%d", e2Frames, e1SubOctFrames);
        check(e2Frames >= 55 && e1SubOctFrames == 0, "C. 6E2 decay over 41.4 Hz room swell (No E1 drop)", buf);
    }

    // Torture D: Full 6-string sequential unmuted tuning walk (6E -> 5A -> 4D -> 3G -> 2B -> 1E, 1.4s per string!)
    {
        Config cfg;
        cfg.sampleRate = kSr;
        cfg.mode = Mode::mono;
        cfg.inputProfile = InputProfile::mic;
        cfg.responseMode = ResponseMode::stable;  // Even in deep-stabilized mode!
        cfg.gateDbfs = -58.0;

        const double gtr[6] = {82.4069, 110.0000, 146.8324, 195.9977, 246.9417, 329.6276};
        std::vector<float> pcm(kSr * 10, 0.0f);
        for (int s = 0; s < 6; ++s) {
            const std::size_t t0 = static_cast<std::size_t>((0.3 + s * 1.45) * kSr);
            addPluckedString(pcm, t0, static_cast<std::size_t>(3.5 * kSr),
                             gtr[s], 0.072, {0.65 + 0.07 * s, 1.00, 0.70, 0.45, 0.25, 0.12}, 2.4, true);
        }
        const auto frames = runSignal(cfg, pcm);
        bool allStringsLocked = true;
        int totalSubOctaveErrors = 0;
        std::string summary;
        for (int s = 0; s < 6; ++s) {
            const double checkStart = 0.3 + s * 1.45 + 0.32;
            const double checkEnd = 0.3 + (s + 1) * 1.45 - 0.10;
            int locked = 0;
            for (const auto& f : frames) {
                const double t = static_cast<double>(f.inputSamples) / kSr;
                if (t >= checkStart && t <= checkEnd && f.mono.detection == Detection::tracked) {
                    if (std::abs(hzToCents(f.mono.hz, gtr[s])) < 20.0) ++locked;
                    if (f.mono.hz < 70.0) ++totalSubOctaveErrors;
                }
            }
            char item[40];
            std::snprintf(item, sizeof(item), "S%d(%d) ", 6 - s, locked);
            summary += item;
            if (locked < 30) allStringsLocked = false;
        }
        char buf[200];
        std::snprintf(buf, sizeof(buf), "%ssub70_err=%d", summary.c_str(), totalSubOctaveErrors);
        check(allStringsLocked && totalSubOctaveErrors == 0,
              "D. Full 6-string unmuted Chromatic walk (6E->1E in Stable mode)", buf);
    }

    std::printf("\nTorture failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
