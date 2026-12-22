// Reuse the historical host callback, gain model and native frame format.
#define main recorded_play_main
#include "../../real/play.cpp"
#undef main

int main() try {
    using namespace model110;
    std::string file, profile, stage;
    int rate;
    double reference;
    while (std::cin >> rate >> reference >> profile >> stage) {
        if (std::cin.get() != '\t' || !std::getline(std::cin, file)) return 2;
        if (profile != "standard" && profile != "prostrong" && profile != "basic") return 2;
        if (stage != "mic" && stage != "direct") return 2;
        Config c;
        c.sampleRate = rate;
        c.referenceHz = reference;
        c.gateDbfs = profile == "basic" ? -68.0 : -66.0;
        c.noiseSuppression = profile == "standard"
            ? NoiseSuppression::standard : NoiseSuppression::strong;
        play(file, c, stage == "mic");
        std::putchar('\n');
    }
    return std::cin.eof() && !std::fflush(stdout) && !std::ferror(stdout) ? 0 : 2;
} catch (const std::exception& e) {
    std::fprintf(stderr, "%s\n", e.what());
    return 1;
}
