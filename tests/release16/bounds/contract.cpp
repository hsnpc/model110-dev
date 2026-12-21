// Compile this host test with -fno-access-control. It calls the exact
// production resolver and does not alter the class definition or layout.
#include "mono/mono_engine.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
using namespace model110;
using namespace model110::detail;

namespace {
int pass[3]{}, rows{};

double shifted(double base, double cent) {
    return base * std::exp2(cent / 1200.);
}

void require(bool ok) {
    if (!ok) {
        std::fprintf(stderr,"Failed at row %d\n", rows);
        std::exit(1);
    }
}

void verify(const char* scenario, MonoEngine& mono, double lowerHz, double upperHz,
            double refinedHz, int expected, double target = 0., int matched = -1) {
    int observed = 217;
    auto resolveMonoTarget = [&](double f, double& t, int& i) {
        observed = 221;
        return mono.resolveMonoTarget(f,t,i);
    };
    double t = 0.;
    int index = -1;
    // The runner extracts the two original continue statements unchanged.
    for (int i=0; i<1; ++i) {
#include "scoring_section.hpp"
        observed = 0;
        t = targetHz;
        index = matchedStr;
    }
    std::printf("%s,%.2f,%d,%.16g,%.16g,%.16g,%d,%d,%.16g,%.16g,%d,%d\n",
                scenario,mono.ctx_.config_.referenceHz,mono.ctx_.config_.sampleRate,
                lowerHz,upperHz,refinedHz,expected,observed,target,t,matched,index);
    ++rows;
    require(observed == expected && std::abs(t-target)<1e-8 && index==matched);
    ++pass[observed==0 ? 0 : observed==217 ? 1 : 2];
}
}  // namespace

int main() {
    for (int sr : {44100,48000}) {
        auto input = std::make_unique<FrontEnd>(sr);
        Config conf;
        conf.sampleRate = sr;
        auto ctx = std::make_unique<AnalysisContext>(conf);
        auto engine = std::make_unique<MonoEngine>(*ctx,*input);
        auto& e = *engine;
        auto& c = ctx->config_;
        const double hi = analysisUpperHz(Mode::mono,input->rate_);
        require(hi==4900.);
        for (int ref=390; ref<=490; ++ref) {
            c = conf;
            c.referenceHz = ref;
            e.hmm_.reset();
            const double lo = computeEffectiveLowerHz(c);
            const double c0 = shifted(ref,-5700), c8 = shifted(ref,3900);
            require(std::abs(lo-std::clamp(shifted(c0,-85),13.5,16.))<1e-9);
            require(lo<shifted(c0,-56) && hi>shifted(c8,56));
            for (double d : {0.,49.99,50.01,55.999,56.001,58.,80.}) {
                const int expect = d>56 ? 221 : 0;
                verify("auto_C0",e,lo,hi,shifted(c0,-d),expect,expect ? 0. : c0);
                verify("auto_C8",e,lo,hi,shifted(c8,d),expect,expect ? 0. : c8);
            }
            verify("lower_below",e,lo,hi,std::nextafter(lo,0.),217);
            verify("lower_equal",e,lo,hi,lo,221);
            verify("upper_above",e,lo,hi,std::nextafter(hi,5000.),217);
            verify("upper_equal",e,lo,hi,hi,221);
            for (double min : {85.,880.,1145.}) {
                verify("local_below",e,min,hi,std::nextafter(min,0.),217);
                double goal = ref*std::exp2(std::round(12*std::log2(min/ref))/12.);
                verify("local_equal",e,min,hi,min,0,goal);
            }
            const double max = input->rate_*.25*.44;
            verify("sub_above",e,lo,max,std::nextafter(max,max+1),217);
            verify("sub_equal",e,lo,max,max,0,ref*std::exp2(std::round(12*std::log2(max/ref))/12.));
            c.targetsHz[0]=ref;
            c.targetsHz[1]=ref*1.5;
            c.stringCount=2;
            c.monoSnapRangeCents=120;
            double bottom = computeEffectiveLowerHz(c);
            require(std::abs(bottom-.74*ref)<1e-8);
            verify("preset_below",e,bottom,hi,bottom-.0001,217);
            verify("preset_second",e,bottom,hi,ref*1.5,0,ref*1.5,1);
            verify("preset_in",e,bottom,hi,shifted(ref,119.999),0,ref,0);
            verify("preset_out",e,bottom,hi,shifted(ref,120.001),221);
            e.hmm_.activeState_=1;
            e.hmm_.activeHz_=ref;
            e.hmm_.activeMatchedStr_=0;
            verify("held_in",e,bottom,hi,shifted(ref,-131.999),0,ref,0);
            verify("held_out",e,bottom,hi,shifted(ref,-132.001),221);
            verify("other_string",e,bottom,hi,shifted(1.5*ref,-121),221);
            c.lockedTargetHz=ref;
            bottom=computeEffectiveLowerHz(c);
            require(std::abs(bottom-.5*ref)<1e-8);
            verify("locked_in",e,bottom,hi,shifted(ref,-119.999),0,ref,0);
            verify("locked_out",e,bottom,hi,shifted(ref,-120.001),221);
            verify("lock_over_preset",e,bottom,hi,ref*1.5,221);
            c.monoSnapRangeCents=0.;
            verify("lock_unbounded",e,bottom,hi,ref*1.5,0,ref,0);
            verify("lock_below",e,bottom,hi,bottom-.0001,217);
            c.stringCount=0;
            verify("lock_no_preset",e,bottom,hi,ref,0,ref);
            for (double goal : {c0,c8}) {
                c.lockedTargetHz=goal;
                c.monoSnapRangeCents=120;
                bottom=computeEffectiveLowerHz(c);
                verify("lock_margin",e,bottom,hi,shifted(goal,goal==c0 ? -60 : 60),0,goal);
            }
        }
    }
    std::fprintf(stderr,"contracts=%d accept=%d range_exit=%d target_exit=%d\n",rows,pass[0],pass[1],pass[2]);
}
