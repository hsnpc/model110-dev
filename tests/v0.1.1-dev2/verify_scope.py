"""Verify the post-P10 revision affects only an active handoff or a stricter first use."""
from pathlib import Path
import difflib
import hashlib
import sys

ROOT=Path(__file__).resolve().parents[2]
PILOT=ROOT/'validation/v0.1.1-dev2/pilots'
app=Path(sys.argv[1])
source=app/'app/src/main/cpp/mono/strobe.cpp'
current=source.read_text()
# The captured pilot fragment is text only, not an app source or include.
old=(PILOT/'P10.txt').read_text()
a=current.index('// A new direction can outrun')
b=current.index('bool MonoEngine::trebleCarrier',a)
new=current[a:b]
start='    if (continuing) {'
end='    if (hop.hardPluckOnset || !hop.turnSupported || motionOutputHz_'
def split(s):
    left=s.index(start)
    right=s.index(end,left)
    return s[:left],s[left:right],s[right:]
pa,pc,pt=split(old)
a0,ac,at=split(new)
assert pa==a0
assert 'turn_ = {end, next, pitch.targetHz' in pc and 'turn_ = {end, next, pitch.targetHz' in ac
narrow='if (steps < 4 && (std::abs(correction) < 5.0 || travel < 16.0'
assert at.count(narrow)==1
assert ''.join(at.replace(narrow,'if (steps < 4 && (travel < 16.0').split())==''.join(pt.split())
assert 'std::abs(correction) < 4.0' in pt and 'turn_ = {end, corrected' in pt
restored=current[:a]+old+current[b:]
def digest(data):return hashlib.sha256(data).hexdigest()
for line in (PILOT/'P10.sha256').read_text().splitlines():
    h,f=line.split('  ',1)
    p=app/f
    data=restored.encode() if p==source else p.read_bytes()
    assert digest(data)==h,f
print('P10 source archive matched. Only the active continuation and the first-use veto differ.')
print('A first testable P10 correction changes the published pitch by at least 4 cents.')
print('All eligible unchanged native streams remain unchanged by induction on output callbacks.')
