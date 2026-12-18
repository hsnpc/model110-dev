// Link the very same object separately against the old and new DSP archives.
// The stream format is textual and lossless. Never compare struct padding.
#include "tuner.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <limits>
#include <stdexcept>
#include <utility>
#include <vector>

namespace {
using namespace model110;
using Samples = std::vector<float>;
constexpr double tau = 6.283185307179586476925286766559;
static_assert(harmonicCount == 4 && maxPolyStrings == 8, "Update the trace schema");
static_assert(std::numeric_limits<double>::is_iec559 && sizeof(double) == 8, "Expected binary64");

void header() {
    std::printf("rate\tstream\tsegment\tsequence\tinputSamples\tcenterSample\twindowSamples"
                "\trms\trmsDbfs\tpeakDbfs\tclarity\tclipped\tmuted\tmode\tactiveMode\tmatchedString"
                "\tstringCount\tmono.detection\tmono.targetHz\tmono.hz\tmono.cents");
    for (std::size_t k = 0; k < harmonicCount; ++k)
        for (const char* key : {"detection", "order", "targetHz", "hz", "cents", "amplitude", "confidence", "phaseRad"})
            std::printf("\tharmonics[%zu].%s", k, key);
    for (std::size_t k = 0; k < maxPolyStrings; ++k)
        for (const char* key : {"detection", "targetHz", "hz", "cents"})
            std::printf("\tstrings[%zu].%s", k, key);
    std::putchar('\n');
}

void real(double x) {
    if (!std::isfinite(x)) throw std::runtime_error("nonfinite public frame value");
    std::printf("\t%a", x);
}

void pitch(const Pitch& p) {
    std::printf("\t%d", static_cast<int>(p.detection));
    real(p.targetHz);
    real(p.hz);
    real(p.cents);
}

struct Trace {
    int rate;
    const char* stream;
    const char* segment = "";

    void frame(const Frame& f) const {
        std::printf("%d\t%s\t%s\t%llu\t%llu\t%llu\t%zu", rate, stream, segment,
                    static_cast<unsigned long long>(f.sequence),
                    static_cast<unsigned long long>(f.inputSamples),
                    static_cast<unsigned long long>(f.centerSample), f.windowSamples);
        real(f.rms);
        real(f.rmsDbfs);
        real(f.peakDbfs);
        real(f.clarity);
        std::printf("\t%d\t%d\t%d\t%d\t%d\t%zu", int(f.clipped), int(f.muted), int(f.mode),
                    int(f.activeMode), f.matchedString, f.stringCount);
        pitch(f.mono);
        for (const auto& h : f.harmonics) {
            std::printf("\t%d\t%u", static_cast<int>(h.detection), h.order);
            real(h.targetHz);
            real(h.hz);
            real(h.cents);
            real(h.amplitude);
            real(h.confidence);
            real(h.phaseRad);
        }
        for (const auto& p : f.strings) pitch(p);
        std::putchar('\n');
    }

    static void emit(const Frame& f, void* data) {
        static_cast<Trace*>(data)->frame(f);
    }
};

double freq(int midi, double a4 = 440.0) {
    return a4 * std::exp2((midi - 69) / 12.0);
}

// Build all inputs before pushing them. Randomness must not depend on chunk sizes.
struct Audio {
    int rate;
    std::uint32_t state;

    double noise() {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        return static_cast<double>(state) / 2147483648.0 - 1.0;
    }

    Samples silence(int ms) const {
        return Samples(static_cast<std::size_t>(rate * ms / 1000), 0.0f);
    }

    // Exponentially decaying partials. Optional correlated AM, continuous tuning ramp,
    // string stiffness and key noise mixed with a lower octave at the attack.
    Samples note(int ms, double hz, int first = 1, int last = 6, double gain = 0.11,
                 double beat = 0.0, double turn = 0.0, double stiffness = 0.0, bool hammer = false) {
        Samples y = silence(ms);
        double phase = 0.0;
        for (std::size_t i = 0; i < y.size(); ++i) {
            const double t = static_cast<double>(i) / rate;
            const double shift = turn * std::clamp((t - 1.0) / 0.15, 0.0, 1.0);
            phase += tau * hz * std::exp2(shift / 1200.0) / rate;
            double sum = 0.0;
            for (int k = first; k <= last; ++k) {
                const double factor = k * std::sqrt(1.0 + stiffness * (k * k - 1));
                if (hz * factor >= 0.47 * rate) break;
                const double envelope = std::exp(-t * (1.15 + 0.14 * k))
                                      * (1.0 + beat * std::cos(tau * 0.94 * t + 0.02 * k));
                sum += (gain / std::pow(k, 0.85)) * envelope * std::sin(phase * factor + 0.41 * k);
            }
            sum *= std::min(1.0, t / 0.006);
            if (hammer) {
                sum += 0.19 * std::exp(-65 * t) * noise();
                sum += 0.023 * std::exp(-23 * t) * std::sin(0.5 * phase);
                sum += 0.031 * std::exp(-46 * t) * std::sin(tau * 980.0 * t);
            }
            y[i] = static_cast<float>(sum);
        }
        return y;
    }

    void overlay(Samples& dst, const Samples& src, int delayMs) const {
        const auto offset = static_cast<std::size_t>(rate * delayMs / 1000);
        for (std::size_t i = 0; i < src.size() && i + offset < dst.size(); ++i)
            dst[i + offset] += src[i];
    }

    Samples chord(const Config& c) {
        auto out = silence(1270);
        for (std::size_t k = 0; k < c.stringCount; ++k) {
            const double hz = c.targetsHz[k] * std::exp2((static_cast<int>(k) - 3) / 650.0);
            overlay(out, note(1240, hz, 1, 9, 0.042, 0.0, 0.0, 0.00012), int(k) * 33);
        }
        return out;
    }
};

struct Run {
    Tuner tuner;
    Trace trace;
    std::size_t cursor = 0;

    Run(const Config& cfg, const char* name) : tuner(cfg), trace{cfg.sampleRate, name} {}

    void feed(const char* name, const Samples& x, bool single = false) {
        trace.segment = name;
        trace.rate = tuner.config().sampleRate;
        if (single) {
            tuner.push(x.data(), x.size(), [this](const Frame& f) { trace.frame(f); });
            return;
        }
        static constexpr std::array<std::size_t, 12> chunks{1, 63, 193, 480, 7, 1009, 4097, 192, 2048, 111, 287, 17};
        for (std::size_t pos = 0; pos < x.size();) {
            const auto count = std::min(chunks[cursor++ % chunks.size()], x.size() - pos);
            if (cursor % 2)
                tuner.push(x.data() + pos, count, &Trace::emit, &trace);
            else
                tuner.push(x.data() + pos, count, [this](const Frame& f) { trace.frame(f); });
            pos += count;
        }
    }
};

void monoCases(int rate) {
    Config c;
    c.sampleRate = rate;
    Audio a{rate, 0x3569ad35u};
    auto mixture = a.silence(2337);
    a.overlay(mixture, a.note(1150, freq(40), 2, 17, 0.08, 0.1, 0.0, 0.00014), 280);
    a.overlay(mixture, a.note(790, freq(92), 1, 5, 0.075, 0.0, 0.0, 0.0012, true), 1053);
    a.overlay(mixture, a.note(450, freq(104), 1, 5, 0.049, 0.0, 0.0, 0.0015, true), 1557);
    for (float& x : mixture) x += static_cast<float>(0.000035 * a.noise());
    Run(c, "once").feed("seeded", mixture, true);
    Run(c, "chunks").feed("seeded", mixture);

    for (bool strong : {false, true}) {
        c.noiseSuppression = strong ? NoiseSuppression::strong : NoiseSuppression::standard;
        c.gateDbfs = strong ? -68.0 : -66.0;
        // Use identical noisy attacks for the two configurations.
        a.state = 0x2f93cc5bu;
        Run r(c, strong ? "strong" : "standard");
        r.feed("silence", a.silence(800));
        r.feed("A2.null", a.note(2200, 110.0, 1, 2, 0.12, 0.95));
        r.tuner.reset();
        r.feed("reset", a.silence(800));
        r.feed("A2.peg", a.note(2200, 110.0, 1, 7, 0.12, 0.95, -3.0));
        r.feed("release", a.silence(315));
        for (const auto& key : {std::pair<int, const char*>{84, "C6"}, {92, "Gs6"}, {96, "C7"},
                                {104, "Gs7"}, {108, "C8"}}) {
            r.feed(key.second, a.note(440, freq(key.first), 1, 5, 0.07, 0.0, 0.0, 0.0016, true));
            r.feed("gap", a.silence(90));
        }
        r.feed("weak", a.note(300, freq(92), 1, 3, 0.0011));
        r.feed("release", a.silence(380));
        r.feed("C0.missing", a.note(1325, freq(12), 5, 13, 0.09));
        r.feed("release", a.silence(355));
        r.feed("E1", a.note(680, freq(28), 1, 2));
        r.feed("release", a.silence(355));
        r.feed("C2", a.note(740, freq(36), 1, 2));
    }
}

void switchCases(int rate) {
    Audio a{rate, 0x7526fd3au};
    Config c;
    c.sampleRate = rate;
    c.inputProfile = InputProfile::pickup;
    c.responseMode = ResponseMode::fast;
    Run r(c, "switch");
    r.feed("quiet", a.silence(475));
    r.feed("C0.pickup", a.note(1200, freq(12), 5, 10, 0.11));
    r.feed("gap", a.silence(375));
    r.feed("A4.phase", a.note(1150, 440.0, 1, 1));
    c.referenceHz = 442.0;
    c.gateDbfs = -73.0;
    c.lockedTargetHz = 442.0;
    r.tuner.updateConfig(c);
    r.feed("A4.lock", a.note(565, 440.0, 1, 2));
    c.lockedTargetHz = 0;
    c.referenceHz = 440.0;
    c.responseMode = ResponseMode::stable;
    c.monoSnapRangeCents = 145.0;
    c.stringCount = maxMonoStrings;
    for (std::size_t k = 0; k < c.stringCount; ++k) c.targetsHz[k] = freq(36 + int(k));
    r.tuner.updateConfig(c);
    r.feed("preset49", a.note(600, freq(74)));
    c.targetsHz = {freq(40), freq(45), freq(50), freq(55), freq(59), freq(64)};
    c.stringCount = 6;
    c.mode = Mode::poly;
    r.tuner.updateConfig(c);
    const auto strum = a.chord(c);
    r.feed("poly6", strum);
    r.tuner.setMuted(true);
    r.feed("poly.mute", a.note(225, freq(40)));
    r.tuner.setMuted(false);
    c.targetsHz[5] = freq(63);
    c.targetsHz[6] = freq(30);
    c.targetsHz[7] = freq(35);
    c.stringCount = 8;
    c.inputProfile = InputProfile::mic;
    c.noiseSuppression = NoiseSuppression::strong;
    r.tuner.updateConfig(c);
    r.feed("poly8", a.chord(c));
    c.mode = Mode::mono;
    c.noiseSuppression = NoiseSuppression::standard;
    r.tuner.updateConfig(c);
    r.feed("mono8", a.note(552, freq(45)));
    r.tuner.setMuted(true);
    r.feed("mono.mute", a.note(285, freq(50)));
    r.tuner.setMuted(false);
    r.feed("mono.resume", a.note(500, freq(50)));
    c = Config{};
    c.sampleRate = rate == 48000 ? 44100 : 48000;
    r.tuner.updateConfig(c);
    a.rate = c.sampleRate;
    auto burst = a.silence(360);
    burst[0] = std::numeric_limits<float>::quiet_NaN();
    burst[1] = std::numeric_limits<float>::infinity();
    burst[2] = -1.3f;
    burst[3] = 1.2f;
    for (std::size_t i = 4; i < 200; ++i) burst[i] = static_cast<float>(0.8 * a.noise());
    r.feed("rate.clip", burst);
    r.feed("rate.tone", a.note(810, freq(88), 1, 5));
}

void bridgeCase(int rate) {
    // Deterministic writer / worker / reader interleaving, including unread batches.
    Config cfg;
    cfg.sampleRate = rate;
    RealtimeTuner t(cfg);
    Audio a{rate, 0x1f6d79bdu};
    Trace tr{rate, "bridge"};
    auto x = a.silence(2367);
    a.overlay(x, a.note(265, freq(108), 1, 4, 0.06, 0, 0, 0.002, true), 430);
    a.overlay(x, a.note(985, freq(45)), 974);
    std::size_t pos = 0;
    std::uint64_t seen = 0;
    for (int batch = 0; pos < x.size(); ++batch) {
        if (batch == 23) {
            cfg.noiseSuppression = NoiseSuppression::strong;
            cfg.gateDbfs = -68.0;
            t.updateConfig(cfg);
        }
        if (batch == 46 || batch == 49) t.setMuted(batch == 46);
        const bool integer = pos >= static_cast<std::size_t>(rate);
        const std::size_t n = std::min<std::size_t>(x.size() - pos, batch % 4 == 0 ? 3456 : 510);
        std::size_t written;
        if (integer) {
            std::vector<std::int16_t> buf(2 * n, -2715);
            for (std::size_t i = 0; i < n; ++i)
                buf[2*i] = static_cast<std::int16_t>(std::lround(x[pos+i] * 32767.0));
            written = t.writeAudioInt16(buf.data(), n, 2, 1);
        } else {
            Samples buf(2 * n, 0.37f);
            for (std::size_t i = 0; i < n; ++i) buf[2*i+1] = x[pos+i];
            written = t.writeAudioFloat(buf.data(), n, 2, 2);
        }
        if (written != n || t.processAvailable(4096) != n || t.droppedSamples() || t.queuedSamples())
            throw std::runtime_error("unexpected bridge queue state");
        pos += n;
        Frame frame;
        if (t.readLatestFrame(frame) && frame.sequence != seen) {
            tr.segment = integer ? "int16" : "float";
            tr.frame(frame);
            seen = frame.sequence;
        }
    }
    t.requestReset();
    t.processAvailable();
    Frame after;
    if (t.readLatestFrame(after)) throw std::runtime_error("bridge reset published stale data");
}
}  // namespace

int main() {
    header();
    for (int rate : {44100, 48000}) {
        monoCases(rate);
        switchCases(rate);
        bridgeCase(rate);
    }
    return std::ferror(stdout) ? 1 : 0;
}
