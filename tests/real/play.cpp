// Offline frame capture for MODEL 110 v0.0.6. Input is headerless mono,
// native-endian IEEE float32, already at the requested sample rate.
// Each input file starts at sample zero with a new Tuner and gain state.
// No lead-in, normalization, resampling, channel conversion or flush padding.
// "direct" bypasses the audio callback. "mic" emulates built-in mono float
// pre-gain with fixed blocks of 256 samples (the actual Oboe callback size
// is device dependent, with a 512-sample scratch cap). No HAL processing,
// dual-channel selection, USB gain, device acoustics, queueing or UI polling.

#include "tuner.hpp"

#include <algorithm>
#include <array>
#include <charconv>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {
static_assert(sizeof(float) == 4 && std::numeric_limits<float>::is_iec559);

// Frozen verbatim from v0.0.6 android_jni_bridge.cpp. Keep per-block gain,
// hold and clipping behavior synchronized if changing the capture baseline.
inline float applySmoothPreGainBlock(float* monoBuf,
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
    // Distinguish quiet acoustic strings with high-crest impulsive ticks (fret/lever buzz slaps, nail clicks)
    // from loud handling slams so narrow spikes are soft-limited per sample instead of ducking gain for 0.5s.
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
            // Smooth rational soft-knee asymptoting to 0.88 FS on narrow buzz spikes without distorting sustained waves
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

void emit(const model110::Frame& frame, void*) {
    const bool tracked = frame.mono.detection == model110::Detection::tracked;
    if ((tracked && !(frame.mono.hz > 0.0)) ||
        !std::isfinite(frame.mono.hz) || !std::isfinite(frame.mono.targetHz) ||
        !std::isfinite(frame.clarity) || !std::isfinite(frame.rms))
        throw std::runtime_error("Invalid engine output");
    std::printf("%llu,%d,%.17g,%.17g,%.17g,%.17g\n",
                static_cast<unsigned long long>(frame.inputSamples), int(tracked),
                frame.mono.hz, frame.mono.targetHz, frame.clarity, frame.rms);
}

void play(const std::string& path, const model110::Config& config, bool mic) {
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("Cannot open " + path);
    model110::Tuner engine(config);
    constexpr float targetGain = 15.5f;
    float gain = targetGain;
    int hold = 0;
    std::array<float, 256> pcm;
    bool any = false;
    std::puts("sample,tracked,hz,target_hz,clarity,rms");
    while (input) {
        input.read(reinterpret_cast<char*>(pcm.data()), pcm.size() * sizeof(float));
        if (input.bad() || (input.fail() && !input.eof()))
            throw std::runtime_error("Read error in " + path);
        const auto bytes = static_cast<std::size_t>(input.gcount());
        if (bytes % sizeof(float)) throw std::runtime_error("Partial float in " + path);
        const auto n = bytes / sizeof(float);
        if (!n) break;
        any = true;
        if (mic) {
            float peak = 0.0f;
            for (std::size_t i = 0; i < n; ++i) {
                if (!std::isfinite(pcm[i])) pcm[i] = 0.0f;
                peak = std::max(peak, std::abs(pcm[i]));
            }
            gain = applySmoothPreGainBlock(pcm.data(), n, gain, targetGain, peak, hold);
        }
        engine.push(pcm.data(), n, emit, nullptr);
    }
    if (!any) throw std::runtime_error("Empty PCM file " + path);
}

}  // namespace

int main(int argc, char** argv) try {
    if (argc < 4 || argc > 5) {
        std::fputs("Usage: play <sr> <standard|strong> <audio.f32|-> [direct|mic]\n"
                   "For -, read one path per line. A blank line ends each CSV.\n", stderr);
        return 2;
    }
    const std::string_view rate = argv[1], suppression = argv[2];
    const std::string_view stage = argc == 5 ? argv[4] : "direct";
    if (stage != "direct" && stage != "mic")
        throw std::invalid_argument("Expected direct or mic");
    if (suppression != "standard" && suppression != "strong")
        throw std::invalid_argument("Expected standard or strong");
    const bool strong = suppression == "strong";
    model110::Config config;
    const auto end = rate.data() + rate.size();
    const auto parsed = std::from_chars(rate.data(), end, config.sampleRate);
    if (parsed.ec != std::errc{} || parsed.ptr != end ||
        config.sampleRate < 8000 || config.sampleRate > 192000)
        throw std::invalid_argument("Expected sample rate in 8000..192000 Hz");
    // Pro default Standard vs Basic default Strong, both automatic chromatic.
    config.mode = model110::Mode::mono;
    config.inputProfile = model110::InputProfile::mic;
    config.noiseSuppression = strong ? model110::NoiseSuppression::strong
                                     : model110::NoiseSuppression::standard;
    config.gateDbfs = strong ? -68.0 : -66.0;
    config.responseMode = model110::ResponseMode::standard;
    config.referenceHz = 440.0;
    config.stringCount = 0;
    config.lockedTargetHz = 0.0;
    config.monoSnapRangeCents = 0.0;

    if (std::string_view(argv[3]) == "-") {
        std::string path;
        while (std::getline(std::cin, path)) {
            if (!path.empty() && path.back() == '\r') path.pop_back();
            play(path, config, stage == "mic");
            std::putchar('\n');
            if (std::fflush(stdout) || std::ferror(stdout))
                throw std::runtime_error("Cannot write CSV");
        }
        if (std::cin.bad()) throw std::runtime_error("Cannot read path list");
    } else {
        play(argv[3], config, stage == "mic");
    }
    return std::fflush(stdout) || std::ferror(stdout) ? 1 : 0;
} catch (const std::exception& ex) {
    std::fprintf(stderr, "play: %s\n", ex.what());
    return 1;
}
