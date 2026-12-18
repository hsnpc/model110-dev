// Deterministic, host-only MONO edge probes. No Android project files are edited.
#include "tuner.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <ctime>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace model110;
constexpr double tau=6.2831853071795864769;
using Audio=std::vector<float>;

double randomSigned(std::uint32_t& seed) {
    seed=seed*1664525u+1013904223u;
    return static_cast<double>(seed>>8)/8388608.-1.;
}

Audio generate(int sr, int pre, double duration, double hz, const std::string& shape, int seed) {
    Audio pcm(pre+std::lround(sr*duration));
    std::uint32_t state=412431u+seed;
    double walk=0;
    for (int n=pre; n<static_cast<int>(pcm.size()); ++n) {
        const double t=(n-pre)/double(sr), p=hz*tau*t;
        const double rise=1.-std::exp(-t/.004);
        double y=0;
        if (shape=="sine") {
            y=.09*std::sin(p);
        } else if (shape=="series" || shape=="absent") {
            const bool absent=shape=="absent";
            for (int k=absent?3:1;k<=14 && k*hz<sr*.44;++k)
                y+=.08*std::sin(k*p+.15*k*k)/std::sqrt(double(k));
        } else if (shape=="pluck") {
            y=.09*(std::exp(-t/.18)*std::sin(p)
              + .14*std::exp(-t/.125)*std::sin(2.003*p+.2)
              + .04*std::exp(-t/.082)*std::sin(3.012*p+.3));
        } else if (shape=="noise") {
            y=.006*randomSigned(state);
        } else if (shape=="handling") {
            walk=.996*walk+.004*randomSigned(state);
            y=.65*walk*std::exp(-t/.28);
        } else if (shape=="mains") {
            y=.015*std::sin(p)+.003*std::sin(2*p+.4);
        } else if (shape=="pair") {
            // Two actual lines, no subharmonic. Only a common-divisor lock counts here.
            y=.075*std::sin(2*p)+.05*std::sin(3*p+.3);
        } else {
            throw std::logic_error("Unknown signal");
        }
        if (std::abs(y)>.99) throw std::logic_error("Clipped signal");
        pcm[n]=static_cast<float>(rise*y);
    }
    return pcm;
}

void probe(const char* group,int sr,int ref,int key,double detune,const char* shape,
           bool lock=false,int seed=0,double overrideHz=0.) {
    const double target=ref*std::exp2((key-69)/12.);
    const double hz=overrideHz>0 ? overrideHz : target*std::exp2(detune/1200.);
    const bool reject=std::string(group)=="under" || std::string(group)=="over" || std::string(group)=="ambient";
    const bool pair=std::string(group)=="pair";
    const int pre=std::lround(sr*(.25+.003*seed));
    const double duration=hz<80. ? 1.20 : .55;
    const Audio pcm=generate(sr,pre,duration,hz,shape,seed);
    for (bool strong:{false,true}) {
        Config c;
        c.sampleRate=sr;
        c.referenceHz=ref;
        c.noiseSuppression=strong ? NoiseSuppression::strong : NoiseSuppression::standard;
        c.gateDbfs=strong ? -68. : -66.;
        if (lock) c.lockedTargetHz=target;
        std::unique_ptr<Tuner> tuner;
        try { tuner=std::make_unique<Tuner>(c); }
        catch (const std::invalid_argument&) {
            if (!lock || (target>=minAnalysisHz && target<=maxAnalysisHz)) throw;
        }
        int tracked=0,wrong=0,octaves=0,wrongTarget=0,fine=0,best=0,run=0,good500=0,sub16=0;
        double first=-1.,firstHz=0;
        std::vector<double> err;
        auto receive=[&](const Frame& f){
            if (f.inputSamples<static_cast<unsigned>(pre)) return;
            const double ms=1000.*(f.inputSamples-pre)/sr;
            if (f.mono.detection!=Detection::tracked) {
                run=0;
                return;
            }
            const double pitch=f.mono.hz;
            if (!(pitch>0. && f.mono.targetHz>0.) || !std::isfinite(pitch))
                throw std::runtime_error("Invalid pitch");
            if (!tracked) firstHz=pitch;
            ++tracked;
            if (pitch<16.) ++sub16;
            const double cents=1200.*std::log2(pitch/hz);
            if (reject || pair) {
                if (reject || std::abs(cents)<50) ++wrong;
                return;
            }
            const bool correct=std::abs(cents)<50.;
            if (std::abs(std::abs(cents)-1200.)<100 || std::abs(std::abs(cents)-2400.)<100) ++octaves;
            if (std::abs(1200.*std::log2(f.mono.targetHz/target))>1.) ++wrongTarget;
            if (!correct) { run=0; ++wrong; return; }
            if (first<0.) first=ms;
            if (std::abs(cents)<=5.) ++fine;
            if (ms>=duration*500.) err.push_back(std::abs(cents));
            best=std::max(best,++run);
            if (run>=3 && ms<500.) good500=1;
        };
        const auto start=std::clock();
        if (tuner) for (size_t i=0;i<pcm.size();i+=256)
            tuner->push(pcm.data()+i,std::min<size_t>(256,pcm.size()-i),receive);
        const double cpu=1000.*(std::clock()-start)/CLOCKS_PER_SEC;
        std::sort(err.begin(),err.end());
        const double med=err.empty() ? -1. : (err[(err.size()-1)/2]+err[err.size()/2])/2;
        std::printf("%s,%d,%d,%d,%.0f,%s,%s,%d,%s,%.7f,%.7f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.3f,%.7f,%.4f,%d,%.4f\n",
            group,sr,ref,key,detune,shape,lock?"lock":"auto",seed,strong?"strong":"standard",
            target,hz,int(!tuner),tracked,wrong,octaves,wrongTarget,fine,best,int(best>=3),good500,
            first,firstHz,med,sub16,cpu);
    }
}

void endpoint() {
    for (int sr: {44100,48000}) for (int ref: {390,415,430,440,490}) {
        for (int key:{12,13}) for (int d:{-40,0,40}) for (auto shape:{"sine","series","absent"})
            probe("bass",sr,ref,key,d,shape);
        for (int d:{-40,0,40,52,55,60}) for (auto shape:{"sine","pluck"})
            probe(d>56?"over":"top",sr,ref,108,d,shape);
        for (int key:{12,13,108}) for (int d:{0,40})
            probe("fixed",sr,ref,key,d,key==108?"pluck":"series",true);
        if (ref==490) for (int d:{52,55}) for (auto shape:{"sine","pluck"})
            probe("fixed",sr,ref,108,d,shape,true);
    }
}

void extras() {
    for (int sr:{44100,48000}) for (int ref:{390,415,430,440,490}) {
        for (int d:{-30,-48}) for (auto shape:{"series","absent"})
            probe("flat",sr,ref,12,d,shape);
    }
}

void timing() {
    for (int key:{21,45,69,92,104})
        probe("timing",48000,440,key,0,key>=84?"pluck":"series");
}

void limits() {
    for (int sr:{44100,48000}) for (int ref:{390,440,490}) {
        for (int d:{-52,-55,-65,-100}) for (auto shape:{"series","absent"})
            probe(d< -56?"under":"margin",sr,ref,12,d,shape);
    }
}

void guards() {
    for (int sr:{44100,48000}) {
        for (int key=14;key<=107;++key)
            probe("interior",sr,440,key,0,key<84?"series":"pluck");
        for (int j=0;j<4;++j) {
            for (auto shape:{"noise","handling"})
                probe("ambient",sr,390,0,0,shape,false,j,35);
            for (int hz:{50,60})
                probe("ambient",sr,390,0,0,"mains",false,j,hz);
            for (double hz:{13.9,14.5,15.4,16.4,18.8})
                probe("pair",sr,390,0,0,"pair",false,j,hz);
        }
    }
}
}

int main(int argc,char** argv) {
    std::puts("group,rate,ref,midi,detune,shape,route,seed,mode,target_hz,input_hz,invalid,tracked,wrong,octave,wrong_target,fine,streak,acquired,acquired500,first_ms,first_hz,late_error_c,below16,cpu_ms");
    if (argc!=2) return 2;
    if (std::string(argv[1])=="endpoint") endpoint();
    else if (std::string(argv[1])=="extras") extras();
    else if (std::string(argv[1])=="timing") timing();
    else if (std::string(argv[1])=="limits") limits();
    else if (std::string(argv[1])=="guards") guards();
    else return 2;
}
