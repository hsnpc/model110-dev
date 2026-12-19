"""Compile the field driver against a fresh tests/range/native.py build."""

import argparse
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(app, archive, output):
    code = (HERE.parents[1] / "real/play.cpp").read_text()
    # Keep the gain emulation verbatim. Extend only the command line and driver output.
    before, after = code.index("int main("), code.index("    const auto end = rate")
    code = code[:before] + r'''int main(int argc, char** argv) try {
    if (argc != 4) return 2;
    const std::string_view rate = argv[1], mode = argv[2];
    if (mode != "standard" && mode != "basic" && mode != "prostrong" && mode != "control")
        throw std::invalid_argument("Unknown profile");
    const bool strong = mode == "basic" || mode == "prostrong";
    const bool mic = true;
    model110::Config config;
''' + code[after:]
    code = code.replace("    // Pro default Standard vs Basic default Strong, both automatic chromatic.\n", "")
    code = code.replace("strong ? -68.0 : -66.0", '(mode == "basic" || mode == "control") ? -68.0 : -66.0')
    emit = code.index("    std::printf")
    code = code[:emit] + r'''    std::printf("%llu,%d,%.17g,%.17g,%.17g,%.17g",
                static_cast<unsigned long long>(frame.inputSamples), int(tracked),
                frame.mono.hz, frame.mono.targetHz, frame.clarity, frame.rms);
    for (const auto& h : frame.harmonics) {
        const double hz = h.detection == model110::Detection::tracked ? h.hz : 0.0;
        std::printf(",%.17g", hz);
    }
    std::putchar('\n');
''' + code[code.index("}\n\nvoid play", emit):]
    code = code.replace("target_hz,clarity,rms", "target_hz,clarity,rms,h1,h2,h3,h4")
    code = code[:code.index("    if (std::string_view(argv[3])")] + """    play(argv[3], config, mic);
""" + code[code.index("    return std::fflush(stdout)"):]
    output.parent.mkdir(parents=True, exist_ok=True)
    src = output.with_suffix(".cpp")
    src.write_text(code)
    subprocess.run([os.getenv("CXX", "g++"), "-O3", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I", app / "app/src/main/cpp", src, archive, "-pthread", "-o", output], check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app", type=Path, required=True)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    build(a.app, a.archive, a.output)
