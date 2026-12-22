// Host replay driver. The input helper and output callback are compiled from
// tests/real/play.cpp by run.py. This test never links into the mobile app.
int main() try {
    int profile, rate, mic;
    double first, next;
    std::size_t change;
    std::string path;
    while (std::cin >> profile >> rate >> mic >> first >> next >> change) {
        if (std::cin.get() != '\t' || !std::getline(std::cin, path))
            throw std::runtime_error("Malformed input");
        std::ifstream file(path, std::ios::binary);
        if (!file) throw std::runtime_error("Missing PCM");
        model110::Config cfg;
        cfg.inputProfile = profile == 3 ? model110::InputProfile::pickup : model110::InputProfile::mic;
        cfg.noiseSuppression = profile == 1 || profile == 2 ?
            model110::NoiseSuppression::strong : model110::NoiseSuppression::standard;
        cfg.sampleRate = rate;
        cfg.referenceHz = first;
        cfg.gateDbfs = profile == 2 ? -68.0 : -66.0;
        model110::Tuner engine(cfg);
        std::array<float, 256> block;
        std::size_t consumed = 0;
        float gain = 15.5f;
        int hold = 0;
        bool updated = false;
        std::puts("sample,tracked,hz,target_hz,clarity,rms");
        while (file) {
            file.read(reinterpret_cast<char*>(block.data()), block.size() * sizeof(float));
            if (file.bad() || (file.gcount() % sizeof(float)) != 0)
                throw std::runtime_error("PCM read failed");
            const auto n = static_cast<std::size_t>(file.gcount()) / sizeof(float);
            if (!n) break;
            if (consumed == change && next > 0.0) {
                cfg.referenceHz = next;
                engine.updateConfig(cfg);
                updated = true;
            }
            if (mic) {
                float peak = 0.f;
                for (std::size_t i = 0; i < n; ++i) peak = std::max(peak,std::abs(block[i]));
                gain = applySmoothPreGainBlock(block.data(), n, gain, 15.5f, peak, hold);
            }
            engine.push(block.data(), n, emit, nullptr);
            consumed += n;
        }
        if (!consumed || (next > 0.0 && !updated)) throw std::runtime_error("Incomplete input");
        std::putchar('\n');
    }
    return std::cin.eof() ? 0 : 1;
} catch (const std::exception& e) {
    std::fprintf(stderr,"%s\n",e.what());
    return 1;
}
