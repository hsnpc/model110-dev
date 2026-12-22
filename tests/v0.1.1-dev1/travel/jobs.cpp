// Include the frozen host driver in this test translation unit for its exact AGC and frame format.
#define main original_bank_main
#include "../../real/play.cpp"
#undef main

int main() try {
    using namespace model110;
    std::string file, mode, route;
    int rate;
    double reference, root;
    while (std::cin >> rate >> reference >> mode >> route >> root) {
        if (std::cin.get() != '\t' || !std::getline(std::cin, file)) return 2;
        Config c;
        c.sampleRate = rate;
        c.referenceHz = reference;
        c.gateDbfs = mode == "basic" ? -68.0 : -66.0;
        const bool external = route == "pickup";
        c.noiseSuppression = mode == "standard" || external
            ? NoiseSuppression::standard : NoiseSuppression::strong;
        c.inputProfile = external ? InputProfile::pickup : InputProfile::mic;
        if (route == "lock") c.lockedTargetHz = root;
        if (route == "preset") {
            c.stringCount = 3;
            c.targetsHz[0] = root * std::exp2(-4.0/12.0);
            c.targetsHz[1] = root;
            c.targetsHz[2] = root * std::exp2(4.0/12.0);
            c.monoSnapRangeCents = 180.;
        }
        play(file,c,!external);
        std::putchar('\n');
    }
    return std::cin.eof() ? 0 : 2;
} catch (const std::exception& e) {
    std::fprintf(stderr, "%s\n", e.what());
    return 1;
}
