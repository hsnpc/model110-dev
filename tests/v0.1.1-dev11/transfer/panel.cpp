// Probe a fresh MONO tuner and capture every independent strobe channel.
#define main prior_play_main
#include "../../real/play.cpp"
#undef main

static void output(const model110::Frame& f, void*) {
    using model110::Detection;
    std::printf("%llu,%d,%.17g,%.17g,%.17g,%.17g",
        static_cast<unsigned long long>(f.inputSamples), int(f.mono.detection == Detection::tracked),
        f.mono.hz, f.mono.targetHz, f.clarity, f.rms);
    for (const auto& h : f.harmonics)
        std::printf(",%d,%.17g,%.17g,%.17g,%.17g,%.17g",
                    int(h.detection == Detection::tracked), h.hz, h.cents,
                    h.amplitude, h.confidence, h.phaseRad);
    std::putchar('\n');
}

int main() try {
    using namespace model110;
    int rate;
    double reference;
    std::string profile, route, file;
    while (std::cin >> rate >> reference >> profile >> route) {
        if (std::cin.get() != '\t' || !std::getline(std::cin,file)) return 2;
        if (profile != "standard" && profile != "prostrong" && profile != "basic") return 2;
        if (route != "mic" && route != "direct" && route != "pickup") return 2;
        Config cfg;
        cfg.sampleRate = rate;
        cfg.referenceHz = reference;
        cfg.gateDbfs = profile == "basic" ? -68.0 : -66.0;
        cfg.noiseSuppression = profile == "standard" ? NoiseSuppression::standard : NoiseSuppression::strong;
        cfg.inputProfile = route == "pickup" ? InputProfile::pickup : InputProfile::mic;
        Tuner tuner(cfg);
        std::ifstream input(file,std::ios::binary);
        if (!input) return 2;
        std::array<float,256> buf;
        int hold = 0;
        float gain = 15.5f;
        while (input) {
            input.read(reinterpret_cast<char*>(buf.data()),sizeof(buf));
            const auto bytes = static_cast<std::size_t>(input.gcount());
            if (input.bad() || bytes % sizeof(float)) return 2;
            const auto n = bytes / sizeof(float);
            if (!n) break;
            if (route == "mic") {
                float peak = 0.0f;
                for (std::size_t j = 0; j < n; ++j) peak = std::max(peak, std::abs(buf[j]));
                gain = applySmoothPreGainBlock(buf.data(),n,gain,15.5f,peak,hold);
            }
            tuner.push(buf.data(),n,output,nullptr);
        }
        std::putchar('\n');
    }
    return std::cin.eof() && !std::fflush(stdout) && !std::ferror(stdout) ? 0 : 2;
} catch (const std::exception& e) {
    std::fprintf(stderr,"%s\n",e.what());
    return 1;
}
