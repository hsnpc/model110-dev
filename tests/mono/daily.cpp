// Synthetic black-box MONO probes. Compile against the public host API only.
#include "tuner.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace model110;
using Audio = std::vector<float>;
constexpr double tau = 6.2831853071795864769;
constexpr int rate = 48000;
constexpr double gs5 = 830.609395;

enum class Profile { standard, strong, pickup };

double midiHz(int midi) { return 440.0 * std::exp2((midi - 69) / 12.0); }

double noise(std::uint32_t& seed) {
    seed = seed * 1664525u + 1013904223u;
    return static_cast<double>(seed >> 8) / 8388608.0 - 1.0;
}

// One fresh engine per case. inputSamples measures availability to a consumer.
// Reference motion for peg trials is a phase-continuous 150 ms ramp at t=1 s.
void emit(const char* group, const std::string& name, Profile profile, int sr,
          int pre, double baseHz, const Audio& pcm, double turn = 0.0) {
    Config c{};
    c.sampleRate = sr;
    const bool strong = profile == Profile::strong;
    c.gateDbfs = strong ? -68 : -66;
    c.inputProfile = profile == Profile::pickup ? InputProfile::pickup : InputProfile::mic;
    c.noiseSuppression = strong ? NoiseSuppression::strong : NoiseSuppression::standard;
    const char* mode = strong ? "strong" : profile == Profile::pickup ? "pickup" : "standard";
    Tuner tuner(c);
    int written = 0;
    std::uint64_t prev = 0;
    auto receive = [&](const Frame& f) {
        if (f.activeMode != Mode::mono || f.inputSamples <= prev || f.inputSamples > pcm.size())
            throw std::runtime_error("invalid MONO frame or sample clock");
        prev = f.inputSamples;
        if (f.inputSamples <= static_cast<std::uint64_t>(pre)) return;
        const double t = (static_cast<double>(f.inputSamples) - pre) / sr;
        const double shift = turn * std::clamp((t - 1.0) / .15, 0., 1.);
        const auto& h = f.harmonics[0];
        const bool tracked = f.mono.detection == Detection::tracked;
        const bool phase = h.detection == Detection::tracked && h.confidence >= .48;
        if ((tracked && (!(f.mono.hz > 0.) || !std::isfinite(f.mono.hz))) ||
            (phase && !std::isfinite(h.phaseRad)))
            throw std::runtime_error("invalid tracked frequency or phase");
        std::printf("%s,%s,%s,%d,%.0f,%.6f,%.6f,%.10f,%d,%.10f,%d,%.10f\n",
                    group, name.c_str(), mode, sr, c.gateDbfs, t * 1000, baseHz,
                    shift, tracked, f.mono.hz, phase, h.phaseRad);
        ++written;
    };
    for (std::size_t p = 0; p < pcm.size(); p += 512)
        tuner.push(pcm.data() + p, std::min<std::size_t>(512, pcm.size() - p), receive);
    if (!written) throw std::runtime_error("no frames after onset");
}

// Quiet damped treble after silence or low stationary background.
void treble(Profile profile, int sr, int midi, int preMs, bool room, bool addLow = false) {
    const double hz = midiHz(midi);
    const int pre = static_cast<int>(std::lround(.001 * preMs * sr));
    Audio x(pre + sr / 4);
    std::uint32_t seed = 42319;
    for (int i = 0; i < static_cast<int>(x.size()); ++i) {
        double v = room ? .0001 * noise(seed) : 0.;
        if (i >= pre) {
            const double t = static_cast<double>(i - pre) / sr, p = tau * hz * t;
            const double y = std::exp(-t / .15) * std::sin(p)
                + .14 * std::exp(-t / (.70 * .15)) * std::sin(2.003 * p + .2)
                + .04 * std::exp(-t / (.55 * .15)) * std::sin(3.012 * p + .3);
            const double low = addLow ? .1 * std::exp(-t / .15) * std::sin(tau * midiHz(80) * t + .1) : 0.;
            v += (addLow ? .02 : .002) * (1. - std::exp(-t / .0015)) * (y + low);
        }
        x[i] = static_cast<float>(v);
    }
    emit(addLow ? "parallel" : room ? "quiet_room" : "weak_start",
         "m" + std::to_string(midi) + "_pre" + std::to_string(preMs), profile, sr, pre, hz, x);
}

void boundary(Profile profile, int hz) {
    const int pre = rate / 5;
    Audio x(rate / 2);
    for (int i = pre; i < static_cast<int>(x.size()); ++i) {
        const double t = static_cast<double>(i - pre) / rate;
        x[i] = static_cast<float>(.06 * std::min(1., t / .002) * std::exp(-t / .16)
                                * std::sin(tau * hz * t));
    }
    emit("boundary", std::to_string(hz) + "Hz", profile, rate, pre, hz, x);
}

// Both directions matter. The first two signals have a known root. In the
// other two an additional series makes the reference an intended reading.
enum class Series { lower, upper, delayed, simultaneous };

void octaves(Profile profile, Series kind) {
    const int pre = rate / 5;
    Audio x(rate / 2);
    const bool lower = kind == Series::lower;
    const bool delayed = kind == Series::delayed;
    for (int i = pre; i < static_cast<int>(x.size()); ++i) {
        const double t = static_cast<double>(i - pre) / rate, w = tau * t * 2 * gs5;
        const double env = std::exp(-t / .16);
        double y = env * std::sin(w);
        if (lower) {
            // Strongest line is 2f. Actual fundamental is G#5.
            y += env * (.24 * std::sin(.5 * w + .3) + .10 * std::sin(1.5 * w + .6)
                     + .27 * std::sin(2 * w + .4) + .065 * std::sin(3 * w + .6)
                     + .025 * std::sin(4 * w + .8));
        } else {
            y += .27 * env * std::sin(w * 2.001 + .4)
               + .065 * std::exp(-t / .085) * std::sin(w * 3.015 + .6)
               + .025 * std::exp(-t / .065) * std::sin(w * 4.07 + .8);
            const double u = t - (delayed ? .08 : 0.);
            if (kind != Series::upper && u > 0.)
                y += std::min(1., u / .003) * std::exp(-u / .06)
                   * (.24 * std::sin(.5 * w + .3) + .08 * std::sin(1.501 * w + .6));
        }
        x[i] = static_cast<float>(y * .06 * std::min(1., t / .002));
    }
    const char* group = lower ? "lower_root" : kind == Series::upper ? "upper_root" : "mixed";
    const char* name = lower ? "Gs5" : delayed ? "Gs6_delayed" :
                       kind == Series::simultaneous ? "Gs6_simultaneous" : "Gs6";
    emit(group, name, profile, rate, pre, lower ? gs5 : 2 * gs5, x);
}

// Frozen v0.0.5 test-side pre-gain model. Used for the impact tests only.
inline float applySmoothPreGainV005(float* monoBuf,
                                    std::size_t chunk,
                                    float currentGain,
                                    float targetGain,
                                    float blockPeak,
                                    int& holdSamples) noexcept {
    if (chunk == 0) return currentGain;
    double sqSum = 0.0;
    for (std::size_t i = 0; i < chunk; ++i) {
        const double v = static_cast<double>(monoBuf[i]);
        sqSum += v * v;
    }
    const float blockRms = static_cast<float>(std::sqrt(sqSum / static_cast<double>(chunk)));
    const bool impulsiveCrest = (blockPeak < 0.72f && blockRms > 1e-6f &&
                                 blockRms < 0.048f && blockPeak > blockRms * 4.5f);
    const float effBodyPeak = impulsiveCrest ? std::max(blockRms * 2.75f, blockPeak * 0.24f) : blockPeak;
    float nextGain = currentGain;
    if (blockPeak >= 0.985f) {
        nextGain = 1.0f;
        holdSamples = 10560;
    } else {
        const float maxSafe = (effBodyPeak > 1e-6f) ? (0.84f / effBodyPeak) : targetGain;
        if (currentGain > maxSafe) {
            nextGain = std::max(1.0f, maxSafe);
            holdSamples = impulsiveCrest ? 384 : 1280;
        } else if (holdSamples > 0) {
            holdSamples = std::max(0, holdSamples - static_cast<int>(chunk));
            nextGain = std::min(currentGain, maxSafe);
        } else {
            nextGain = std::min({targetGain, maxSafe, currentGain * 1.085f});
        }
    }
    const float invN = 1.0f / static_cast<float>(chunk);
    const float dG = (nextGain - currentGain) * invN;
    float g = currentGain;
    for (std::size_t i = 0; i < chunk; ++i) {
        g += dG;
        const float s = monoBuf[i];
        float y = s * g;
        const float ay = std::abs(y);
        if (impulsiveCrest && ay > 0.78f) {
            const float ex = ay - 0.78f;
            const float sat = 0.78f + (0.10f * ex) / (0.10f + ex);
            y = (y >= 0.0f) ? sat : -sat;
        } else if (blockPeak < 0.995f && ay > 0.88f && std::abs(s) > 1e-6f) {
            g = std::max(1.0f, 0.88f / std::abs(s));
            y = s * g;
        }
        monoBuf[i] = y;
    }
    return nextGain;
}

void runPreGainInPlace(std::vector<float>& pcm, float targetGain = 15.5f) {
    float g = targetGain;
    int hold = 0;
    for (std::size_t p = 0; p < pcm.size(); p += 256) {
        const std::size_t ch = std::min<std::size_t>(256, pcm.size() - p);
        float pk = 0.0f;
        for (std::size_t i = 0; i < ch; ++i) pk = std::max(pk, std::abs(pcm[p + i]));
        g = applySmoothPreGainV005(&pcm[p], ch, g, targetGain, pk, hold);
    }
}

// Variation on the supplied v0.0.5 piano suite's seventh scenario.
void knock(Profile profile, bool top, double secondary, double amp) {
    const int pre = rate / 2;
    const double f = top ? 3322.44 : 1661.22;
    Audio x(pre + rate * 4 / 5);
    std::uint32_t seed = 0x9E3779B9u;
    double lp = 0.;
    for (float& sample : x) {
        const double wn = noise(seed);
        lp = .992 * lp + .008 * wn;
        sample = static_cast<float>(.00012 * lp + .00004 * wn);
    }
    for (int i = pre; i < static_cast<int>(x.size()); ++i) {
        const double t = static_cast<double>(i - pre) / rate;
        const double beat = .68 + .32 * std::cos(tau * 4.5 * t);
        const double note = amp * beat * std::exp(-t / (top ? .11 : .16)) * std::sin(tau * f * t);
        const double hit = (secondary ? .024 : 0.) * std::exp(-t / .045)
                         * std::sin(tau * secondary * t + .3)
                         + .18 * std::exp(-t / .018) * std::sin(tau * 134. * t);
        x[i] += static_cast<float>(std::min(1., t / .002) * (note + hit));
    }
    runPreGainInPlace(x);
    const std::string name = std::string(top ? "Gs7" : "Gs6")
        + (secondary == 0 ? "_134" : secondary < 900 ? "_134_830" : "_134_932")
        + (amp == .0018 ? "_loud" : "_soft");
    emit(secondary ? "knock" : "thump", name, profile, rate, pre, f, x);
}

// A2 amplitude modulation simulates deep valleys without changing pitch.
// A distinct two-string trial has actual phase reversals at the beat minima.
void sustained(const char* group, const char* name, Profile profile, int midi,
               int first, int last, bool am = false, int turn = 0, bool pair = false,
               int sr = rate, double detune = 0.) {
    const int pre = sr * 4 / 5;
    const int count = sr * (am || pair ? 22 : 14) / 10;
    Audio x(pre + count);
    const double f0 = midiHz(midi) * std::exp2(detune / 1200.);
    double phase = 0.;
    for (int i = 0; i < count; ++i) {
        const double t = static_cast<double>(i) / sr;
        const double shift = turn * std::clamp((t - 1.) / .15, 0., 1.);
        phase += tau * f0 * std::exp2(shift / 1200.) / sr;
        double y = 0.;
        for (int k = first; k <= last; ++k) {
            double a = .12 / std::pow(k, .85);
            if (am) a *= std::exp(-t * (1.15 + .14 * k))
                       * (1. + .95 * std::cos(tau * .94 * t + .02 * k));
            if (pair) {
                const double p = k * phase + .41 * k;
                const double d = tau * .47 * k * t;
                y += .5 * a * (std::sin(p - d) + std::sin(p + d));
            } else y += a * std::sin(k * phase + .41 * k);
        }
        x[pre + i] = static_cast<float>(y * std::min(1., t / .006));
    }
    emit(group, name, profile, sr, pre, f0, x, turn);
}

void matrix(Profile p) {
    for (int sr : {44100, 48000}) {
        for (int preMs : {500, 511})
            for (int midi = 84; midi <= 108; ++midi) treble(p, sr, midi, preMs, false);
        for (int midi : {84, 92, 104}) treble(p, sr, midi, 500, true);
        for (int midi : {92, 104}) treble(p, sr, midi, 500, false, true);
        sustained("phase", "A4", p, 69, 1, 1, false, 0, false, sr);
        for (int shift : {-3, 3})
            sustained("phase_motion", shift > 0 ? "A4_plus3" : "A4_minus3",
                      p, 69, 1, 1, false, 0, false, sr, shift);
    }
    for (int hz : {1149, 1150, 1151, 1152, 1155, 1157, 1159, 1160, 1161}) boundary(p, hz);
    for (auto kind : {Series::lower, Series::upper, Series::delayed, Series::simultaneous})
        octaves(p, kind);
    for (bool top : {false, true})
        for (double secondary : {0., 830.61, 932.33})
            for (double amp : {.0018, .00070}) knock(p, top, secondary, amp);

    sustained("hold", "A2_h1-7", p, 45, 1, 7, true);
    sustained("turn", "A2_h1-7_down3", p, 45, 1, 7, true, -3);
    sustained("sparse_hold", "A2_h1-2", p, 45, 1, 2, true);
    sustained("sparse_turn", "A2_h1-2_down3", p, 45, 1, 2, true, -3);
    sustained("sparse_turn", "A3_h1-2_up3", p, 57, 1, 2, true, 3);
    sustained("two_strings", "A2_pm0.47Hz", p, 45, 1, 2, false, 0, true);
}

void bass(Profile p) {
    sustained("subbass", "C0_h5-10", p, 12, 5, 10);
    sustained("sparse_bass", "E1_h1", p, 28, 1, 1);
    sustained("sparse_bass", "E1_h1-2", p, 28, 1, 2);
    sustained("sparse_bass", "E1_h2-3", p, 28, 2, 3);
    sustained("bass_control", "C2_h1", p, 36, 1, 1);
    sustained("sparse_bass", "C2_h1-2", p, 36, 1, 2);
    sustained("bass_control", "C2_h2-3", p, 36, 2, 3);
}
}  // namespace

int main() {
    std::puts("group,case,mode,sr,gate_dbfs,ms,base_hz,offset_c,tracked,hz,phase_ok,phase_rad");
    matrix(Profile::standard);
    matrix(Profile::strong);
    for (auto p : {Profile::standard, Profile::strong, Profile::pickup}) bass(p);
}
