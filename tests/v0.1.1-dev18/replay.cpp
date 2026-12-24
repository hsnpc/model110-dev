#include "tuner.hpp"
#include <cstdio>
#include <cstdlib>
#include <cmath>
using namespace model110;
int main(int argc,char **argv) {
 Config c;
 if(argc>1)c.gateDbfs=atof(argv[1]);
 if(argc>2 && atoi(argv[2])) c.noiseSuppression=NoiseSuppression::strong;
 double gain=argc>3?pow(10.,atof(argv[3])/20.):1;
 int pad=argc>4?atoi(argv[4]):0;
 if (pad < 0 || pad > 2048) return 2;
 Tuner t(c);
 float buf[2048]={};
 auto f=[&](const Frame& v){
 auto &m=v.mono;
 int midi=m.targetHz>0?int(lround(69+12*log2(m.targetHz/440))):-1;
 printf("%.6f,%d,%d,%.9f,%.9f,%.7f,%.6f\n",(double(v.inputSamples)-pad)/48000+.0426667,int(m.detection),midi,m.hz,m.cents,v.clarity,v.rmsDbfs);
 };
 if(pad)t.push(buf,pad,f);
 size_t n;
 while((n=fread(buf,4,2048,stdin))){
 for(size_t i=0;i<n;i++)buf[i]*=gain;
 t.push(buf,n,f);
 }
}
