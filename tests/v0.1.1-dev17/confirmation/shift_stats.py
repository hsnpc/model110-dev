"""Classify displayed shifts separately from measured candidate and injected carrier steps."""
from confirm_inputs import *
import pandas as pd

def analyze(ver):
    old=pd.read_csv(CACHE/'sweep16.csv')
    new=pd.read_csv(CACHE/('sweep'+ver+'.csv'))
    group=['rate','sign','kind','pad']
    keys=group+['shape','position','sample','shift_samples','pcm']
    d=old.merge(new,on=keys,suffixes=('16','17'),validate='1:1').sort_values(group+['position'])
    assert len(old)==len(new)==len(d)
    assert abs(d.candidate_hz16-d.candidate_hz17).max()<1e-10
    assert abs(d.carrier_hz16-d.carrier_hz17).max()<1e-10
    for name,k in [('candidate','candidate_hz16'),('carrier','carrier_hz16')]:
        d[name+'_step']=1200*np.log2(d[k]/d.groupby(group)[k].shift())
    d=d[d.step16.notna()&d.step17.notna()].copy()
    d['before5']=d.step16.abs()>5
    d['after5']=d.step17.abs()>5
    d['candidate5']=d.candidate_step.abs()>5
    d['carrier5']=d.carrier_step.abs()>5
    d['added5']=d.after5&~d.before5
    d['removed5']=d.before5&~d.after5
    d['new_pub5']=d.added5&~d.candidate5&~d.carrier5
    d['added_input5']=d.added5&~d.new_pub5
    d['common_input5']=d.after5&d.before5&(d.candidate5|d.carrier5)
    d['non_input5']=d.after5&~d.candidate5&~d.carrier5
    d['other17']=d.step17.abs().where(~d.candidate5&~d.carrier5)
    d['other16']=d.step16.abs().where(~d.candidate5&~d.carrier5)
    k='before5 after5 candidate5 carrier5 added5 removed5 new_pub5 added_input5 common_input5 non_input5'.split()
    print(d.groupby('kind')[k].sum().to_string())
    print(d.groupby(['kind','pad'])[['other16','other17']].max().to_string())
    print(d[d.new_pub5][group+['position','step16','step17','carrier_step','candidate_step']].to_string(index=False))
    rows=d.groupby(group)[k].sum().reset_index().merge(
        d.groupby(group)[['other16','other17']].max().reset_index(),on=group)
    rows.to_csv((OUT if ver=='17' else CACHE)/('shift-events'+ver+'.csv'),index=False)
    return d

if __name__=='__main__':
    analyze(sys.argv[1])
