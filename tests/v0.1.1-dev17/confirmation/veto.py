"""Invalidate an already separated carrier with a real bend or a new dominant line."""
import gaps
from confirm_inputs import *

if __name__=='__main__':
    ver=sys.argv[1]
    gaps.PROFILES={k:gaps.PROFILES['fade'] for k in ['bend','takeover']}
    result=gaps.run(ver)
    if ver=='17':
        old=gaps.pd.read_csv(CACHE/'veto16.csv')
        long=old.merge(result,on='rate sign shape position sample pcm'.split(),suffixes=('16','17'),validate='1:1')
        assert len(old)==len(long)==len(result)
        long.to_csv(OUT/'veto.csv',index=False)
