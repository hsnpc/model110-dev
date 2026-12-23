// Capture three independent input routes on identical host callback blocks.
#define main recorded_play_main
#include "../../real/play.cpp"
#undef main

int main() try {
    using namespace model110;
    std::string file, profile, route;
    int rate;
    double reference;
    while (std::cin >> rate >> reference >> profile >> route) {
        if (std::cin.get() != '\t' || !std::getline(std::cin, file)) return 2;
        if (profile != "standard" && profile != "prostrong" && profile != "basic") return 2;
        if (route != "mic" && route != "direct" && route != "pickup") return 2;
        Config c;
        c.sampleRate = rate;
        c.referenceHz = reference;
        c.gateDbfs = profile == "basic" ? -68.0 : -66.0;
        c.noiseSuppression = profile == "standard" ? NoiseSuppression::standard : NoiseSuppression::strong;
        c.inputProfile = route == "pickup" ? InputProfile::pickup : InputProfile::mic;
        play(file, c, route == "mic");
        std::putchar('\n');
    }
    return std::cin.eof() && !std::fflush(stdout) && !std::ferror(stdout) ? 0 : 2;
} catch (const std::exception& e) {
    std::fprintf(stderr, "%s\n", e.what());
    return 1;
}
