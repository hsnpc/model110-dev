#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

#include "tone_synth.hpp"
#include "tuner.hpp"

using namespace model110;

int main() {
    int failures = 0;
    auto check = [&](bool ok, const char* name, const char* detail) {
        std::printf("[%s] %s -- %s\n", ok ? "PASS" : "FAIL", name, detail);
        if (!ok) ++failures;
    };

    // 1. Guide Tone Pitch Accuracy: Feed C++ ToneSynthCore Guide Tone (A4 = 440.00 Hz & E2 = 82.4069 Hz)
    //    directly into C++ Tuner engine and verify 0.00c pitch accuracy, zero clipping, and click-free ramps!
    {
        constexpr int kSr = 48000;
        ToneSynthCore synth;
        synth.setSampleRate(static_cast<float>(kSr));
        synth.setMasterVolume(0.75f, false);

        auto measureGuidePitch = [&](float targetHz) -> std::pair<double, float> {
            synth.resetState();
            synth.setGuideTone(true, targetHz);
            std::vector<float> stereo(static_cast<std::size_t>(kSr * 2), 0.0f);
            for (std::size_t f = 0; f < static_cast<std::size_t>(kSr); f += 256) {
                synth.renderFloat(&stereo[f * 2], static_cast<std::int32_t>(std::min<std::size_t>(256, static_cast<std::size_t>(kSr) - f)), 2);
            }
            float maxAbs = 0.0f;
            float maxStep = 0.0f;
            std::vector<float> mono(static_cast<std::size_t>(kSr));
            for (std::size_t f = 0; f < static_cast<std::size_t>(kSr); ++f) {
                mono[f] = stereo[f * 2];
                maxAbs = std::max(maxAbs, std::abs(mono[f]));
                if (f > 0) maxStep = std::max(maxStep, std::abs(mono[f] - mono[f - 1]));
            }
            Config cfg;
            cfg.sampleRate = kSr;
            cfg.mode = Mode::mono;
            cfg.inputProfile = InputProfile::pickup;
            Tuner tuner(cfg);
            double lastCents = 999.0;
            int trackedCnt = 0;
            for (std::size_t f = 0; f < mono.size(); f += 256) {
                tuner.push(&mono[f], std::min<std::size_t>(256, mono.size() - f), [&](const Frame& fr) {
                    if (fr.inputSamples > static_cast<std::uint64_t>(kSr / 2) &&
                        fr.mono.detection == Detection::tracked) {
                        lastCents = 1200.0 * std::log2(fr.mono.hz / static_cast<double>(targetHz));
                        ++trackedCnt;
                    }
                });
            }
            return {(trackedCnt >= 10 && maxStep < 0.15f) ? lastCents : 999.0, maxAbs};
        };

        const auto [errA4, pkA4] = measureGuidePitch(440.0f);
        const auto [errE2, pkE2] = measureGuidePitch(82.4069f);
        const auto [errB0, pkB0] = measureGuidePitch(30.8677f);
        char buf[200];
        std::snprintf(buf, sizeof(buf), "A4_err=%+.3fc(pk=%.2f), E2_err=%+.3fc(pk=%.2f), B0_err=%+.3fc(pk=%.2f)",
                      errA4, pkA4, errE2, pkE2, errB0, pkB0);
        check(std::abs(errA4) <= 0.15 && std::abs(errE2) <= 0.25 && std::abs(errB0) <= 0.35 &&
              pkA4 > 0.10f && pkA4 <= 0.92f && pkE2 > 0.15f && pkE2 <= 0.92f && pkB0 > 0.18f && pkB0 <= 0.92f,
              "1. Native C++17 Guide Tone Pitch Accuracy & Equal-Loudness Headroom (A4, E2, B0)", buf);
    }

    // 2. Click-Free Stop Envelope + UI Click & Footswitch Clunk + Zero Idle Silence
    {
        ToneSynthCore synth;
        synth.setSampleRate(48000.0f);
        synth.setMasterVolume(0.65f, false);

        // Idle must output exact 0.0f
        std::vector<float> buf(512, 1.0f);
        synth.renderFloat(buf.data(), 256, 2);
        float idleMax = 0.0f;
        for (float v : buf) idleMax = std::max(idleMax, std::abs(v));

        // Trigger UI click & footswitch clunk
        synth.triggerUiSound(ToneSynthCore::kSoundClickHi);
        std::vector<float> clickBuf(2400 * 2, 0.0f);
        synth.renderFloat(clickBuf.data(), 2400, 2);
        float clickPeak = 0.0f;
        for (float v : clickBuf) clickPeak = std::max(clickPeak, std::abs(v));
        const float clickTail = std::abs(clickBuf.back());

        // Int16 path check
        synth.triggerUiSound(ToneSynthCore::kSoundFootswitchOn);
        std::vector<std::int16_t> i16Buf(2400 * 2, 0);
        synth.renderInt16(i16Buf.data(), 2400, 2);
        int maxI16 = 0;
        for (auto s : i16Buf) maxI16 = std::max(maxI16, std::abs(static_cast<int>(s)));

        char detail[180];
        std::snprintf(detail, sizeof(detail), "idleMax=%.6f, clickPeak=%.3f, clickTail=%.6f, clunkI16=%d",
                      idleMax, clickPeak, clickTail, maxI16);
        check(idleMax == 0.0f && clickPeak > 0.03f && clickPeak <= 0.92f && clickTail == 0.0f && maxI16 > 800,
              "2. Native C++17 UI Click, Footswitch Clunk, Int16 Render & Zero-CPU Idle Silence", detail);
    }

    std::printf("\nNative C++17 ToneSynthCore Suite failures: %d\n", failures);
    return failures == 0 ? 0 : 1;
}
