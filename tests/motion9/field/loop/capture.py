"""Trace the stock v008 loop in a temporary host build. No source tree edits."""
import argparse, subprocess, tempfile, os, csv, io
from pathlib import Path
HERE = Path(__file__).resolve().parent
CLIPS = {88:(.060500,[(33,35),(54,58),(170,174),(185,189.5)]),
         86:(.034708,[(99,100.52)])}
fields = {
    'target_hz':'prelimTarget','candidate_hz':'cand.hz','candidate_cents':'cents(cand.hz,prelimTarget)',
    'clarity':'cand.clarity','candidate_prominence':'cand.snrProm','raw_hz':'rawHz',
    'det_cents':'detCents','median_cents':'medCents','pll_cents':'lockCents','pll_weight':'lockWeight',
    'valid_lock':'hasValidLock','fused_cents':'fusedCents','prior_kalman_cents':'prevKalX',
    'output_cents':'outCents','filtered_hz':'prelimTarget * std::exp2(outCents / 1200.0)',
    'crest_count':'phase.crests','phase_inliers':'phase.inliers','active_pll_tracks':'activePllCnt',
    'slew_strength':'pllPegSlew','slow_votes':'slowPegVotes_','catchup_hops':'pegCatchupHops_',
    'common_null':'commonNull','phase_agrees':'phaseAgrees','min_cutoff_hz':'fcMin',
    'gamma_snr':'gammaSnr','rms_over_gate':'spectralRms/baseGate','peg_follow':'verifiedPegFollow01',
    'repluck_clamp_hops':'repluckClampHops_','note_track_hops':'noteTrackHops_','onset':'onsetActive',
    'semitone_overlap_hops':'semitoneOverlapHops_','prelock_valid':'preValidLock',
    'prelock_cents':'preLockCents','prelock_weight':'preLockWeight','carrier_amp':'kalmanCarrierAmp',
}
def build(temp, args):
    cpp=args.cpp
    src=(cpp/'mono/strobe.cpp').read_text()
    key='    return prelimTarget * std::exp2(outCents'
    if src.count(key)!=1: raise ValueError('Expected stock v008 strobe.cpp')
    fmt='%llu'+',%.9g'*len(fields)+r'\n'
    body='    std::fprintf(stderr,"'+fmt+'",static_cast<unsigned long long>(input_.rawEnd_),'+','.join('static_cast<double>('+s+')' for s in fields.values())+');\n'
    instrumented=temp/'diagnostic.cpp'
    instrumented.write_text('#include <cstdio>\n'+src.replace(key,body+key))
    exe=temp/'play-loop'
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-I'+str(cpp),'-I'+str(cpp/'mono'),args.play,instrumented,args.archive,'-pthread','-o',exe],check=True)
    return exe

def capture(exe, n, root):
    offset,windows=CLIPS[n]
    r=subprocess.run([exe,'48000','standard',root/f'{n}.f32','mic'],capture_output=True,check=True)
    if r.stdout!=(root/f'{n}.8.csv').read_bytes(): raise RuntimeError('Output mismatch')
    with (HERE/f'{n}-tracking.csv').open('w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['input_samples','time_s',*fields])
        for row in csv.reader(io.StringIO(r.stderr.decode())):
            t=int(row[0])/48000+offset
            if any(start<=t<=end for start,end in windows):
                w.writerow([row[0],f'{t:.6f}',*row[1:]])
    print(f'{n} verified full output against v008',flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('cpp','play','archive'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--data',type=Path,default=HERE.parent)
    parser.add_argument('--clips',type=int,nargs='+',default=list(CLIPS),choices=list(CLIPS))
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        exe=build(Path(d),args)
        for n in args.clips:capture(exe,n,args.data)
