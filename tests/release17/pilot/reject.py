"""Inspect rejected hypotheses close to the C#3 line without changing decisions."""
from pathlib import Path
import os,subprocess,collections,csv
w=Path(os.environ['W'])
c=Path(os.environ['C'])
v=Path(os.environ['V'])
b=w/'16'
d=Path(os.environ['D'])
out=Path(os.environ.get('RESULTS',str(w/'plan/results')))
s=(c/'mono/scoring.cpp').read_text().splitlines(True)
sites=[int(r['line'])for r in csv.DictReader((v.parent/'v015/gates/coverage.csv').open())]
for n in sites:
 k=n+(26 if n>=1252 else 14 if n>985 else 12 if n==983 else 14 if n==985 else 0)
 assert 'continue;' in s[k-1],(n,k,s[k-1])
 f='seedF' if n==143 else 'refinedHz'
 s[k-1]=s[k-1].replace('continue;',f'''{{if(std::abs(cents({f},138.59))<50.0)std::fprintf(stderr,"%llu,%.3f,%.2f,%d,%.4f,%.4f,%d\\n",(unsigned long long)ctx_.sequence_,input_.inputSamples_/48.0-500,peaks.bin,{k},seedF,{f},(int)onsetActive);continue;}}''')
src=b/'reason.cpp'
src.write_text('#include <cstdio>\n'+''.join(s))
subprocess.run(['g++','-O3','-std=c++17','-I'+str(c),d/'tests/real/play.cpp',src,b/'core.a','-pthread','-o',b/'reason'],check=True)
for m in ('standard','strong'):
 args=['48000',m,w/'pcm/meta_049_3-48000-direct','direct']
 p=subprocess.run([b/'reason',*args],capture_output=True,check=True)
 assert p.stdout==subprocess.check_output([b/'play',*args])
 (out/f'reject-{m}.csv').write_text('sequence,ms,bin_hz,source_line,seed_hz,refined_hz,onset\n'+p.stderr.decode())
 print(m,collections.Counter((r.split(',')[1],r.split(',')[3])for r in p.stderr.decode().splitlines() if 380<float(r.split(',')[1])<650))
