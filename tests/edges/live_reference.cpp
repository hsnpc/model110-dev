// Retune the live reference while the original edge tone is still ringing.
#include "tuner.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

using namespace model110;

int main() {
    int bad = 0;
    std::puts("rate,mode,key,from_hz,to_hz,before_ok,during_tracked,during_outside_grid,after_ok,after_wrong,status");
    for (int sr : {44100, 48000}) for (bool strong : {false,true}) for (bool low : {true,false}) {
        Config c;
        c.sampleRate = sr;
        c.referenceHz = low ? 390.0 : 490.0;
        c.noiseSuppression = strong ? NoiseSuppression::strong : NoiseSuppression::standard;
        c.gateDbfs = strong ? -68.0 : -66.0;
        const double start = c.referenceHz, moved = low ? 490.0 : 390.0;
        const double freq = start * std::exp2((low ? -57.0 : 39.0)/12.0);
        Tuner tuner(c);
        int prior = 0, mid = 0, outside = 0, back = 0, wrong = 0;
        int n = -sr/4;
        for (int stage : {0,1,2}) {
            c.referenceHz = stage == 1 ? moved : start;
            if (stage) tuner.updateConfig(c);
            const double lo = c.referenceHz * std::exp2(-57.0/12.0);
            const double hi = c.referenceHz * std::exp2(39.0/12.0);
            const double margin = std::exp2(56.0/1200.0);
            std::vector<float> pcm(stage==0 ? sr*5/4 : stage==1 ? sr/2 : sr);
            for (float& x : pcm) {
                const double t = double(n++)/sr;
                if (t < 0.0) continue;
                double y = 0.0;
                for (int k=1; k<=(low ? 14 : 1); ++k)
                    y += .08 * std::sin(6.283185307179586*k*t*freq+.15*k*k)/std::sqrt(double(k));
                x = static_cast<float>(y*(1.0-std::exp(-t/.004)));
            }
            for (std::size_t p=0; p<pcm.size(); p+=256) {
                tuner.push(pcm.data()+p, std::min<std::size_t>(256,pcm.size()-p), [&](const Frame& f) {
                    if (f.mono.detection != Detection::tracked) return;
                    const double h=f.mono.hz, target=f.mono.targetHz;
                    const bool ok = h>0 && std::abs(1200*std::log2(h/freq))<50;
                    if (stage==0) prior+=ok;
                    if (stage==1) {
                        ++mid;
                        if (!(h>=lo/margin && h<=hi*margin && target>=lo-1e-6 && target<=hi+1e-6)) ++outside;
                    }
                    if (stage==2) {back+=ok; wrong+=!ok;}
                });
            }
        }
        const bool valid=prior>=3 && !outside;
        bad+=!valid;
        std::printf("%d,%s,%s,%.0f,%.0f,%d,%d,%d,%d,%d,%s\n",sr,strong?"strong":"standard",
            low?"C0":"C8",start,moved,prior,mid,outside,back,wrong,valid?"PASS":"FAIL");
    }
    return bad ? 1 : 0;
}
