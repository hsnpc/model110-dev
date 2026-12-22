"""Log branch provenance on the original C#3. Scratch instrumentation only."""
from pathlib import Path
import csv, subprocess,os
w=Path(os.environ['W']);d=Path(os.environ['D']);results=Path(os.environ.get('RESULTS',str(w/'plan/results')))
for tag in (16,15):
 c=(Path(os.environ['A']) if tag==16 else Path(os.environ['B']))/'app/src/main/cpp'
 b=w/str(tag)
 s=(c/'mono/scoring.cpp').read_text().splitlines(True)
 for i,line in enumerate(s):
  if 'dominatedByUpperFundamental = true;' in line:
   m='divM'if i+1 in [622,638] else ('subM' if i+1==524 else '0')
   s[i]=line+'''if (std::abs(cents(refinedHz,138.59))<42.) std::fprintf(stderr,"reject,%.3f,%.3f,%d,%d,%d,%d,%.4f,%.4f\\n",input_.inputSamples_/48.0-500,peaks.bin,%d,%s,int(onsetActive),int(isActiveContinuation),refinedHz,prevHz);
'''.replace('%.3f,%.3f,%d,%d,%d,%d,%.4f,%.4f','TIME').replace('%d,%s',str(i+1)+','+m).replace('TIME','%.3f,%.3f,%d,%d,%d,%d,%.4f,%.4f')
 s=''.join(s).replace('++nonMultHits;',r'''if(std::abs(cents(refinedHz,138.59))<42. && input_.inputSamples_>43500 && input_.inputSamples_<54200) std::fprintf(stderr,"peak,%.3f,%.3f,%d,%d,%d,%d,%.4f,%.4f\n",input_.inputSamples_/48.0-500,peaks.bin,divM,k,int(onsetActive),int(isActiveContinuation),pk->hz,pk->amplitude/p0AmpFrac);
                        ++nonMultHits;''')
 a=(c/'analysis.cpp').read_text().replace('    ctx_.prevHighBandRms_ = (peaks.highBandRms',r'''    std::fprintf(stderr,"attack,%.3f,%.3f,%d,%d,%d,%d,%.6f,%.6f\n",result.inputSamples/48.0-500,peaks.bin,int(cleanTrebleJump),int(narrowbandFluxJump),int(musicalEnvJump),int(ctx_.onsetActiveHops_),peaks.onsetFluxRms,refMusPrev);
    ctx_.prevHighBandRms_ = (peaks.highBandRms''')
 t=(c/'mono/tracker.cpp').read_text().replace('        nextLog[s] = bestPrior + lObs;',r'''        if(s==42)std::fprintf(stderr,"state,0,0,%d,%d,%d,%d,%.6f,%.6f\n",int(activeState_),int(cand.valid),int(zombieTailBlocked),int(freshEnergyRise),lObs,bestPrior);
        nextLog[s] = bestPrior + lObs;''')
 srcs=[]
 for i,src in enumerate([s,a,t]):
  p=b/f'log{i}.cpp'
  p.write_text('#include <cstdio>\n'+src)
  srcs.append(p)
 subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(c),d/'tests/real/play.cpp',*srcs,b/'core.a','-pthread','-o',b/'log'],check=True)
 for m in ['standard','strong']:
  args=['48000',m,w/'pcm/meta_049_3-48000-direct','direct']
  x=subprocess.run([b/'log',*args],capture_output=True,check=True)
  assert subprocess.check_output([b/'play',*args])==x.stdout
  buf=[];now=''
  for row in csv.reader(x.stderr.decode().splitlines()):
   if row[0]=='attack':now=row[1];bin_hz=row[2]
   if row[0]=='state':row[1:3]=[now,bin_hz]
   buf.append(row)
  for kind,names in [('attack','treble flux musical onset_left flux_rms reference_rms'),('reject','branch multiple onset continuation refined_hz previous_hz'),('peak','divisor order onset continuation peak_hz relative_amp'),('state','old_state valid tail_block fresh_rise observation prior')]:
   with (results/f'{tag}-{m}-{kind}.csv').open('w',newline='')as f:
    wr=csv.writer(f)
    wr.writerow(['ms','bin_hz']+names.split())
    kept=[r[1:] for r in buf if r[0]==kind]
    # The real step follows any preview step in this hop.
    if kind=='state':kept=list({r[0]:r for r in kept}.values())
    wr.writerows(kept)
