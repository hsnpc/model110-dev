"""Exercise the physical range and resolver independently from spectral availability."""
from pathlib import Path
import argparse, gzip, hashlib, subprocess
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
for key in ['app','core','work','out']:p.add_argument('--'+key,type=Path,required=True)
p.add_argument('--version',choices=['v015','v016'],required=True)
a=p.parse_args()
cpp=a.app/'app/src/main/cpp'
a.work.mkdir(parents=True,exist_ok=True)
a.out.mkdir(parents=True,exist_ok=True)
code=(cpp/'mono/scoring.cpp').read_text()
start='if (refinedHz < lowerHz || refinedHz > upperHz) continue;'
end='if (!resolveMonoTarget(refinedHz, targetHz, matchedStr)) continue;'
assert code.count(start)==code.count(end)==1
excerpt=code[code.index(start):code.index(end)+len(end)]
assert excerpt.count('continue;')==2
(a.work/'scoring_section.hpp').write_text(excerpt+'\n')
exe=a.work/'contract'
subprocess.run(['g++','-std=c++17','-fno-access-control','-O2','-Wall','-Wextra','-Werror',
                '-I',cpp,'-I',a.work,HERE/'contract.cpp',a.core,'-pthread','-o',exe],check=True)
r=subprocess.run([exe],stdout=subprocess.PIPE,check=True)
header=b'scenario,ref,rate,lo,hi,hz,expected_exit,observed_exit,expected_target,observed_target,expected_index,observed_index\n'
(a.out/f'contracts-{a.version}.csv.gz').write_bytes(gzip.compress(header+r.stdout,mtime=0))
print('Predicate sha256',hashlib.sha256(excerpt.encode()).hexdigest())
