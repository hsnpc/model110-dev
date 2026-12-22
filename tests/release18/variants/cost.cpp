// Measure the thread CPU time of the analysis worker on identical decoded audio.
#include "tuner.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <ctime>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

namespace {
struct Report {
    std::size_t count{};
    double sum{};
};

void emit(const model110::Frame& frame, void* ptr) {
    auto& report = *static_cast<Report*>(ptr);
    ++report.count;
    report.sum += frame.mono.hz;
}

double micros() {
    timespec value{};
    if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &value)) throw std::runtime_error("clock");
    return value.tv_sec*1e6 + value.tv_nsec*1e-3;
}
}

int main() {
    std::string file;
    while (std::getline(std::cin, file)) {
        std::ifstream in(file, std::ios::binary | std::ios::ate);
        if (!in || in.tellg()<=0) return 1;
        std::vector<float> data(std::size_t(in.tellg()) / sizeof(float));
        in.seekg(0);
        in.read(reinterpret_cast<char*>(data.data()), data.size() * sizeof(float));
        if (!in) return 2;
        model110::Config config;
        model110::Tuner engine(config);
        std::vector<double> costs;
        costs.reserve(data.size()/256+1);
        Report result{};
        double total = 0;
        for (std::size_t i=0; i<data.size(); i+=256) {
            const std::size_t count = std::min<std::size_t>(256, data.size()-i);
            const double start = micros();
            engine.push(data.data()+i,count,emit,&result);
            const double delta = micros() - start;
            total += delta;
            costs.push_back(delta);
        }
        if (!result.count || !std::isfinite(result.sum)) return 3;
        std::sort(costs.begin(),costs.end());
        std::printf("%zu,%zu,%.5f,%.4f,%.4f,%.5f\n", data.size(), result.count,
                    total, costs[costs.size()*99/100], costs.back(), result.sum);
    }
}
