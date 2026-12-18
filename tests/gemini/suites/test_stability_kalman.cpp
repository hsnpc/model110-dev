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

std::vector<float> synthRealisticAcousticMicNote(double baseF0,
                                                 double initialOffsetCents,
                                                 double pegTurnDeltaCents,
                                                 double pegStartSec,
                                                 double pegDurationSec,
                                                 double totalSec) {
    const std::size_t N = static_cast<std::size_t>(totalSec * kSr);
    std::vector<float> pcm(N, 0.0f);
    std::mt19937 rng(20261209);
    std::normal_distribution<double> norm(0.0, 1.0);

    const std::vector<double> weights = {0.55, 1.00, 0.78, 0.52, 0.34, 0.20};
    std::vector<double> phA(weights.size(), 0.0);
    std::vector<double> phB(weights.size(), 0.35);
    std::vector<double> phRefl(weights.size(), 1.1);
    double lp1 = 0.0, lp2 = 0.0;

    for (std::size_t n = 0; n < N; ++n) {
        const double t = static_cast<double>(n) / kSr;
        double curCents = initialOffsetCents;
        if (t >= pegStartSec) {
            const double u = std::clamp((t - pegStartSec) / std::max(0.001, pegDurationSec), 0.0, 1.0);
            const double s = u * u * (3.0 - 2.0 * u);
            curCents += pegTurnDeltaCents * s;
        }
        const double pluckStretchCents = 3.8 * std::exp(-t / 0.080);
        const double fInst = baseF0 * std::exp2((curCents + pluckStretchCents) / 1200.0);
        const double envAttack = 1.0 - std::exp(-t / 0.003);

        double sig = 0.0;
        for (std::size_t h = 0; h < weights.size(); ++h) {
            const double k = static_cast<double>(h + 1);
            const double stiff = std::sqrt(1.0 + 0.000045 * k * k);
            const double fA = fInst * k * stiff;
            const double fB = fA * std::exp2(2.6 / 1200.0);
            const double fRefl = fA * (1.0 + 0.0009 * std::sin(2.0 * kPi * 0.92 * t + h));

            const double r = fA / 95.0;
            const double micGain = (r * r) / (1.0 + r * r);
            const double tauH = 3.6 / (1.0 + 0.24 * (k - 1.0));
            const double env = std::exp(-t / tauH);

            phA[h] += 2.0 * kPi * fA / kSr;
            phB[h] += 2.0 * kPi * fB / kSr;
            phRefl[h] += 2.0 * kPi * fRefl / kSr;
            if (phA[h] > 2.0 * kPi) phA[h] -= 2.0 * kPi;
            if (phB[h] > 2.0 * kPi) phB[h] -= 2.0 * kPi;
            if (phRefl[h] > 2.0 * kPi) phRefl[h] -= 2.0 * kPi;

            const double wave = 0.74 * std::sin(phA[h]) +
                                0.34 * std::sin(phB[h]) +
                                0.16 * std::sin(phRefl[h]);
            sig += 0.075 * envAttack * weights[h] * micGain * env * wave;
        }

        const double w = norm(rng);
        const double alpha = 1.0 - std::exp(-2.0 * kPi * 45.0 / kSr);
        lp1 += alpha * (w - lp1);
        lp2 += alpha * (lp1 - lp2);
        const double noise = lp2 * 0.0022 + w * 0.00085;
        pcm[n] = static_cast<float>(sig + noise);
    }
    return pcm;
}

}  // namespace

int main() {
    Config cfg;
    cfg.sampleRate = kSr;
    cfg.mode = Mode::mono;
    cfg.inputProfile = InputProfile::mic;
    cfg.gateDbfs = -58.0;

    // 1. Stationary sustain stability test on 6E2 (82.4069 Hz, dual-polarization beating + room multipath + mic noise)
    const auto pcmHold = synthRealisticAcousticMicNote(82.4069, +1.0, 0.0, 99.0, 0.5, 4.5);
    Tuner tunerHold(cfg);
    std::vector<double> holdCents;
    tunerHold.push(pcmHold.data(), pcmHold.size(), [&](const Frame& f) {
        const double t = static_cast<double>(f.inputSamples) / kSr;
        if (t >= 0.65 && t <= 3.80 && f.mono.detection == Detection::tracked) {
            holdCents.push_back(f.mono.cents);
        }
    });

    double meanC = 0.0, minC = 1e9, maxC = -1e9;
    for (double c : holdCents) {
        meanC += c;
        minC = std::min(minC, c);
        maxC = std::max(maxC, c);
    }
    meanC /= std::max<std::size_t>(1, holdCents.size());
    double varC = 0.0;
    for (double c : holdCents) varC += (c - meanC) * (c - meanC);
    const double stdC = std::sqrt(varC / std::max<std::size_t>(1, holdCents.size()));
    const double p2pC = maxC - minC;

    // 2. Coarse peg-turn responsiveness test (-12.0c -> 0.0c over 400ms)
    const auto pcmPeg = synthRealisticAcousticMicNote(110.0000, -12.0, +12.0, 1.50, 0.40, 3.2);
    Tuner tunerPeg(cfg);
    double reach90Sec = -1.0;
    tunerPeg.push(pcmPeg.data(), pcmPeg.size(), [&](const Frame& f) {
        const double t = static_cast<double>(f.inputSamples) / kSr;
        if (t >= 1.50 && f.mono.detection == Detection::tracked) {
            if (reach90Sec < 0.0 && f.mono.cents >= -1.2) {
                reach90Sec = t - 1.90;
            }
        }
    });

    // 3. Fine peg-turn precision test (-3.2c -> 0.0c gentle micro-adjustment over 350ms: must NOT get stuck in a deadband!)
    const auto pcmFine = synthRealisticAcousticMicNote(146.8324, -3.2, +3.2, 1.40, 0.35, 3.2);
    Tuner tunerFine(cfg);
    double preSum = 0.0, postSum = 0.0;
    int preCnt = 0, postCnt = 0;
    tunerFine.push(pcmFine.data(), pcmFine.size(), [&](const Frame& f) {
        const double t = static_cast<double>(f.inputSamples) / kSr;
        if (f.mono.detection == Detection::tracked) {
            if (t >= 0.75 && t <= 1.38) { preSum += f.mono.cents; ++preCnt; }
            if (t >= 1.95 && t <= 3.10) { postSum += f.mono.cents; ++postCnt; }
        }
    });
    const double preTurnC = (preCnt > 0) ? (preSum / preCnt) : 0.0;
    const double postTurnC = (postCnt > 0) ? (postSum / postCnt) : -99.0;
    const double fineShift = postTurnC - preTurnC;

    std::printf("1. Hold stability : frames=%zu | mean=%.2fc | std=%.3fc | p2p=%.2fc [%.2f .. %.2f]\n",
                holdCents.size(), meanC, stdC, p2pC, minC, maxC);
    std::printf("2. 12c Peg-turn   : 90%% settle lag = %.0f ms\n", reach90Sec * 1000.0);
    std::printf("3. 3.2c Fine-turn : pre=%.2fc -> post=%.2fc (measured shift = +%.2fc)\n",
                preTurnC, postTurnC, fineShift);

    const bool okHold = (holdCents.size() >= 100 && stdC <= 0.18 && p2pC <= 0.85);
    const bool okPeg  = (reach90Sec >= -0.10 && reach90Sec <= 0.15);
    const bool okFine = (fineShift >= 2.45 && fineShift <= 3.85);
    const bool pass = okHold && okPeg && okFine;
    std::printf("[%s] Unified Adaptive Stability & Peg-Turn Suite (hold=%d, peg=%d, fine=%d)\n",
                pass ? "PASS" : "FAIL", okHold, okPeg, okFine);
    return pass ? 0 : 1;
}
