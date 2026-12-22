"""Join the Standard, zero-pad chromaharp trace with the existing terminal grid."""
from pathlib import Path
import math, csv, gzip, json, sys
from statistics import median
from bisect import bisect_left
from review import read,save,field,delta,TESTS

def main(out,terminal):
    manifest=json.loads((TESTS/'release14/field/sources.json').read_text())['2608']
    stream,=read(out/'streams.csv')
    assert stream['pcm_sha256']==manifest['pcm_sha256']
    with gzip.open(out/'frames.csv.gz','rt') as h:
        rows=list(csv.DictReader(h))
    offsets=manifest['clock_offsets']
    def time(row):
        s=int(row['sample'])
        return s+next(o for i,o in reversed(offsets) if s>=i)
    times=[time(r) for r in rows]
    result=[]
    for z in read(terminal):
        if z['mode']!='standard' or z['pad']!='0':
            continue
        s=int(z['tick'])
        ix=bisect_left(times,s)
        if times[ix]-s>s-times[ix-1]:
            ix-=1
        r=rows[ix]
        assert abs(float(z['output_hz'])-field(r,'hz'))<.000001
        row=dict(turn=z['turn'],tick=s,sample=r['sample'],relative_ms=z['offset_to_end_ms'],
                 usable=z['usable'],goal_hz=z['goal_hz'],output_c=z['err_c'])
        for k in ('nsdf_hz','highest_hz','candidate_hz','filtered_hz','publish_hz','recovered_hz'):
            v=delta(r,k,float(z['goal_hz']))
            row[k[:-2]+'c']=round(v,3) if v is not None else ''
        for k in ('same_note','clamp_before','rearm','clamp_enter','raw_c','limited_c',
                  'phase_agrees','common_null','carrier_stage','landing_c','motion_applied_hz',
                  'dip_applied_hz','kal_before_c','kal_after_c','vel_before'):
            row[k]=round(float(r[k]),5) if r[k] else ''
        result.append(row)
    assert len(result)==156
    save(out/'terminal.csv',result)
    summary=[]
    for number in sorted({r['turn'] for r in result},key=int):
        cells=[r for r in result if r['turn']==number and r['usable']=='1']
        row=dict(turn=number,n=len(cells))
        for k in ('candidate_c','filtered_c','output_c'):
            valid=[float(r[k]) for r in cells if r[k]!='']
            row[k+'_n']=len(valid)
            row[k+'_median']=round(median(valid),3) if valid else ''
        comparable=[r for r in cells if r['candidate_c']!='' and r['output_c']!='']
        row['candidate_output_paired']=len(comparable)
        row['output_minus_candidate_c']=round(median(float(r['output_c'])-float(r['candidate_c']) for r in comparable),3) if comparable else ''
        for k in ('rearm','common_null','carrier_stage','landing_c','motion_applied_hz','dip_applied_hz'):
            row[k]=sum(field(r,k)!=0 for r in cells)
        row['repluck_limited']=sum(bool(field(r,'clamp_enter')) and r['limited_c']!=r['raw_c'] for r in cells)
        summary.append(row)
    save(out/'turns.csv',summary)

if __name__=='__main__': main(Path(sys.argv[1]),Path(sys.argv[2]))
