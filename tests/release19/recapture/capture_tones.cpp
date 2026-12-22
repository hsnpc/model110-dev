#include <cstdio>
#include <cstdlib>
#include <cstdarg>
#include <cstring>
#include <cmath>
#include <algorithm>
#include <vector>
#include "tuner.hpp"
using namespace model110;
#include "serialize.hpp"

int main(int argc, char** argv) {
    if (argc!=2) return 1;
    int example=std::atoi(argv[1]);
    Config config;
    std::vector<int> preset;
    int midi=69;
    double cents=0;
    switch (example) {
      case 0: config.noiseSuppression=NoiseSuppression::strong; config.gateDbfs=-68; break;
      case 1: preset={40,45,50,55,59,64};midi=50;cents=-2.6;break;
      case 2: preset={55,62,69,76};midi=69;cents=1.7;break;
      case 3: preset={40,45,50,55,59,64};midi=55;cents=0.1;config.noiseSuppression=NoiseSuppression::strong;config.gateDbfs=-68;break;
      case 4: midi=65;cents=3.3;break;
      default: return 1;
    }
    for (int p:preset) config.targetsHz[config.stringCount++]=std::round(440*std::exp2((p-69)/12.0)*1e5)/1e5;
    if (!preset.empty()) config.monoSnapRangeCents=preset.size()==4?220:180;
    Tuner engine(config);
    std::vector<float> pcm(96000);
    double f=440*std::exp2((midi-69+cents/100)/12.0);
    for (size_t i=0;i<pcm.size();i++) {
        double p=6.283185307179586*f*i/48000.0;
        pcm[i]=0.17*std::min(1.0,i/225.0)*(std::sin(p)+0.58*std::sin(2*p)+0.35*std::sin(3*p)+0.22*std::sin(4*p));
    }
    engine.push(pcm.data(),pcm.size(),[](const Frame& f){
        StackJsonWriter w;
        serializeFrameJson(f,w);
        std::puts(w.buf);
    });
}
