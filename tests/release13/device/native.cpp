// check.py prepends the app's actual native JSON serializer.
#include "device_trace.hpp"
#include <cassert>
#include <iostream>

int main() {
    Frame f{};
    f.sequence = 9;
    f.inputSamples = 4576;
    f.centerSample = 2048;
    f.rmsDbfs = -30;
    f.peakDbfs = -20;
    f.clarity = 0.95;
    f.mono = {Detection::tracked, 261.6256, 260.24, -9.19};
    f.harmonics[0].hz = 260.24;
    f.harmonics[0].confidence = 0.78;
    f.harmonics[0].detection = Detection::tracked;
    StackJsonWriter writer{};
    serializeFrameJson(f, writer);
    assert(!std::strstr(writer.buf, "traceSession"));
    std::cout << writer.buf << '\n';
#ifdef MODEL110_DEVICE_TRACE
    namespace trace = model110::device_trace;
    using trace::Command;
    assert(!trace::poll(f));
    assert(trace::control(Command::start) == "MODEL110 started\n");
    trace::route(13, 48000);
    trace::batchGain(2.5f);
    trace::frame(f, true, 1456, 23);
    serializeFrameJson(f, writer);
    assert(std::strstr(writer.buf, "traceSession"));
    std::cout << writer.buf << '\n';
    trace::web(1, 9, 0, 1800, true, 260.24, 261.6256, -9.19, -9.19, -9.19);
    trace::web(1, 9, 4, 1803, true, 260.24, 261.6256, -9.19, -9.19, -9.19, 9, 1, -2.02);
    f.sequence++;
    f.mono = {};
    trace::frame(f, false, 312, 23);
    std::cout << trace::control(Command::dump);
    assert(!trace::poll(f));
    trace::control(Command::start);
    trace::web(1, 99999, 4, 999, true, 400, 400, 0, 0, 0); // Stale token
    f.activeMode = Mode::poly;
    assert(!trace::poll(f));
    f.activeMode = Mode::mono;
    for (unsigned i = 1; i <= 4100; ++i) {
        f.sequence = i;
        assert(trace::poll(f) == 2);
    }
    std::cout << trace::control(Command::dump);
    trace::control(Command::start);
    assert(trace::poll(f));
    trace::control(Command::clear);
    assert(!trace::poll(f));
    assert(trace::control(Command::dump).find("total=0 overwritten=0") != std::string::npos);
#endif
}
