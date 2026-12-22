"""Count stage visits and distinguish solitary gate failures from joint failures."""
from pathlib import Path
from collections import Counter, defaultdict
from review import read,save,field
import csv,gzip,sys

def evaluate(out):
    streams=read(out/'streams.csv')
    counts=defaultdict(Counter)
    totals=defaultdict(Counter)
    with gzip.open(out/'frames.csv.gz','rt') as h:
        for z in csv.DictReader(h):
            s=streams[int(z['trial'])]
            group=s['group']
            profile=s['profile']
            buckets=[(group,profile,'all')]
            if group=='short':
                buckets.append((group,profile,'endpoint' if float(z['after_ms'])>=119.9999 else 'before_endpoint'))
            code=z['carrier_stage']
            issues=[]
            if code=='2':
                e=field(z,'carrier_offset_c')
                d=field(z,'settle_delta_c')
                if field(z,'carrier_level')<field(z,'base_gate'): issues.append('level')
                if field(z,'carrier_spread')>.6: issues.append('spread')
                if e*d<=0: issues.append('direction')
                if abs(e-d)>8: issues.append('delta')
                if abs(e)<.90: issues.append('small')
                assert issues
            for k in buckets:
                c=totals[k]
                c['frames']+=1
                c['tracked']+=z['detection']=='1'
                c['rearm']+=z['rearm']=='1'
                c['refresh']+=z['rearm']=='1' and field(z,'clamp_before')>0
                c['clamped']+=field(z,'clamp_enter')>0 and z['raw_c']!=z['limited_c']
                c['common_null']+=z['common_null']=='1'
                c['carrier_calls']+=bool(code)
                for n in range(1,9):
                    c['stage_'+str(n)]+=str(n)==code
                c['spread_any']+='spread' in issues
                c['spread_only']+=issues==['spread']
                c['against_motion']+=z['against_motion']=='1'
                c['landing']+=field(z,'landing_c')!=0
                c['motion']+=bool(z['motion_applied_hz'])
                c['postdip']+=bool(z['dip_applied_hz'])
                if issues:
                    counts[k]['+'.join(issues)]+=1
    data=[]
    for (group,profile,window),c in sorted(totals.items()):
        assert c['carrier_calls']==sum(c['stage_'+str(n)] for n in range(1,9))
        data.append(dict(group=group,profile=profile,window=window,**c))
    save(out/'gates.csv',data)
    joint=[dict(group=g,profile=p,window=w,conditions=which,n=n)
           for (g,p,w),d in sorted(counts.items()) for which,n in d.most_common()]
    if joint:
        save(out/'carrier-root.csv',joint)

if __name__=='__main__': evaluate(Path(sys.argv[1]))
