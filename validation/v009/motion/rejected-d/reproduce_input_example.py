import sys,os
sys.path.insert(0,os.environ['DEV']+'/tests/motion9/synthetic')
from run import matrix,prepare
c=next(c for c in matrix() if c['id']=='A2/pair_unequal/still/48000/440/mic/standard/1.7/1.1')
audio, *rest=prepare(c)
audio.tofile('beat_case.f32')
