// Linux host only. Pre-gained PCM is prepared outside the timed region.
// Count ordinary C++ allocations only while the callback API is running.
#include "tuner.hpp"
#include "mono/mono_engine.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <new>
#include <vector>

static bool counting = false;
static std::size_t calls = 0;
void* operator new(std::size_t n) {
    if (counting) ++calls;
    if (auto* p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t) noexcept { std::free(p); }

static double now(clockid_t clock) {
    timespec value{};
    clock_gettime(clock, &value);
    return value.tv_sec * 1000.0 + value.tv_nsec * 0.000001;
}

static void consume(const model110::Frame& frame, void* data) {
    if (!std::isfinite(frame.mono.hz)) std::abort();
    ++*static_cast<int*>(data);
}

int main(int argc, char** argv) {
    if (argc != 3) return 1;
    model110::Config cfg{};
    if (std::atoi(argv[1])) {
        cfg.noiseSuppression = model110::NoiseSuppression::strong;
        cfg.gateDbfs = -68.0;
    }
    std::ifstream file(argv[2], std::ios::binary | std::ios::ate);
    if (!file || file.tellg() < 4 * 48000) return 2;
    std::vector<float> samples(static_cast<std::size_t>(file.tellg()) / sizeof(float));
    file.seekg(0);
    file.read(reinterpret_cast<char*>(samples.data()), samples.size() * sizeof(float));
    if (!file) return 3;
    model110::Tuner tuner(cfg);
    constexpr std::size_t hop = 1144;
    std::printf("hop,thread_ms,wall_ms,allocations,mono_bytes\n");
    int frames = 0;
    for (std::size_t i = 0; i + hop <= samples.size(); i += hop) {
        calls = 0;
        const auto start = now(CLOCK_MONOTONIC);
        const auto cpu = now(CLOCK_THREAD_CPUTIME_ID);
        counting = true;
        tuner.push(samples.data() + i, hop, consume, &frames);
        counting = false;
        const auto ms = now(CLOCK_THREAD_CPUTIME_ID) - cpu;
        const auto wall = now(CLOCK_MONOTONIC) - start;
        if (frames != static_cast<int>(i / hop) + 1) return 4;
        std::printf("%d,%.6f,%.6f,%zu,%zu\n", frames, ms, wall, calls, sizeof(model110::detail::MonoEngine));
    }
}
