#ifndef MODEL110_FIXTURE_SUPPORT_HPP
#define MODEL110_FIXTURE_SUPPORT_HPP

#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>

namespace model110_test {

inline bool fixturesDisabled() noexcept {
    const char* v = std::getenv("MODEL110_NO_FIXTURES");
    return v && v[0] == '1';
}

inline bool fixturesRequired() noexcept {
    const char* v = std::getenv("MODEL110_REQUIRE_FIXTURES");
    return v && v[0] == '1';
}

// Optional harp reproductions have no entries in the 11-file media manifest.
inline void missingFixture(const char* name, int& failures, bool extra = false) {
    const bool required = !extra && fixturesRequired();
    if (required) ++failures;
    const char* why = fixturesDisabled() ? "disabled" : "absent or unreadable";
    std::printf("[%s] [FIELD] %s (%s)\n", required ? "FAIL" : "SKIP", name, why);
}

inline std::string resolveFixturePath(const char* baseName) {
    if (fixturesDisabled()) return {};
    const char* dir = std::getenv("MODEL110_FIXTURES_DIR");
    const std::string full = std::string(dir && *dir ? dir : "fixtures") + "/" + baseName;
    std::ifstream f(full, std::ios::binary | std::ios::ate);
    if (!f.good()) return {};
    const std::streamoff size = f.tellg();
    if (size < static_cast<std::streamoff>(sizeof(float) * 4096) || size % sizeof(float)) return {};
    return full;
}

inline bool loadFixtureF32(const char* baseName, std::vector<float>& out,
                           std::size_t minSamples = 48000) {
    const std::string path = resolveFixturePath(baseName);
    if (path.empty()) return false;
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in.good()) return false;
    const std::size_t bytes = static_cast<std::size_t>(in.tellg());
    if (bytes < sizeof(float) * minSamples) return false;
    out.resize(bytes / sizeof(float));
    in.seekg(0);
    in.read(reinterpret_cast<char*>(out.data()),
            static_cast<std::streamsize>(out.size() * sizeof(float)));
    return in.good();
}

}  // namespace model110_test

#endif
