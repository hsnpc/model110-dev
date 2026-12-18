#include "tuner.hpp"
#include <cmath>
#include <cstdio>
#include <vector>

// Automatic chromatic MONO. A4 to C7, G#7 or C8 with no intervening silence.
// A strong new attack must not publish the stale pitch for an extra hop.
int main() {
    int failed = 0;
    std::puts("sr,strong,fromHz,toHz,relativeAmp,previousFrames,firstMs,oldFrames,otherFrames,correctFrames");
    for (int sr : {48000,44100}) for (int strong : {0,1})
    for (double high : {2093.0045,3322.4376,4186.009})
    for (double ratio : {1.,4.,10.}) {
        model110::Config c;
        c.sampleRate=sr;
        c.noiseSuppression=strong?model110::NoiseSuppression::strong:model110::NoiseSuppression::standard;
        c.gateDbfs=strong?-68:-66;
        model110::Tuner engine(c);
        std::vector<float> pcm(sr*13/10);
        for (int i=sr*2/5;i<int(pcm.size());++i) {
            const double t=double(i-sr)/sr;
            pcm[i]=t < 0 ? .02*std::sin(6.28318530718*440*t) :
                          .02*ratio*std::sin(6.28318530718*high*t);
        }
        bool fellBack=false;
        int old=0,right=0,other=0,before=0;
        double first=-1;
        engine.push(pcm.data(),pcm.size(),[&](const model110::Frame& f) {
            const double dt=1000.*(double(f.inputSamples)-sr)/sr;
            if(f.mono.detection!=model110::Detection::tracked) return;
            const double hz=f.mono.hz;
            if(dt<0) { if(dt>=-150 && std::abs(hz-440)<2) ++before; return; }
            if(std::abs(1200*std::log2(hz/high))<=35) {
                if(first<0) first=dt;
                ++right;
            } else if(std::abs(hz-440)<10) { ++old; fellBack |= right > 0; }
            else ++other;
        });
        if (before < 4 || first < 0 || first > 85.0 || other > 0 || right < 9 || fellBack) ++failed;
        std::printf("%d,%d,440,%.3f,%.1f,%d,%.3f,%d,%d,%d\n",sr,strong,high,ratio,before,first,old,other,right);
    }
    if (failed) std::fprintf(stderr, "%d treble transitions failed\n", failed);
    return failed ? 1 : 0;
}
