"""Reconstruct paired detuning stress with two different unmodified references."""
import csv,sys
from pathlib import Path
def audit(out,verify=False):
    def read(name):
        with (out/(name+'.csv')).open() as stream:return list(csv.DictReader(stream))
    rows=read('gain-pitch')
    altered=[r for r in rows if float(r['shift']) and (float(r['offset'])!=0 or float(r['gain'])!=1)]
    def uid(r):
        return (r['id'],r['offset'],r['mode'],r['gain'])
    dry={uid(r):r for r in rows if not float(r['shift'])}
    def k(r):return uid(r)+(r['path'],int(r['sign']) if 'sign'in r else (1 if float(r['shift'])>0 else -1))
    details={k(r):r for r in read('control-gain')}
    assert len(dry)==135 and len(altered)==336 and len(details)==72
    for r in rows:
        if not float(r['shift']):continue
        if k(r) not in details:
            assert not int(r['edits']) and not int(dry[uid(r)]['edits'])
            continue
        for v in ['14','15']:
            for j in ['valid','eligible_after','departed','terminal3','absolute_c','unresolved']:
                assert abs(float(r[j+v])-float(details[k(r)]['fixed_'+j+v]))<1e-5
    lines=[]
    for title,group in [('all_altered',altered),('changed_dry',[r for r in altered if int(dry[uid(r)]['edits'])]),('unchanged_dry',[r for r in altered if not int(dry[uid(r)]['edits'])])]:
        for guide in ['fixed','own']:
            for v in ['14','15']:
                line=dict(scope=title,reference=guide,version=v,trials=len(group))
                for j in ['valid','eligible_after','departed','unresolved','terminal3','absolute_c']:
                    f=float if j=='absolute_c' else int
                    line[j]=sum(f(details[k(r)][guide+'_'+j+v])if k(r) in details else f(r[j+v]) for r in group)
                lines.append(line)
    if verify:
        assert read('stress-controls')==[{k:str(v)for k,v in r.items()}for r in lines]
    else:
        with (out/'stress-controls.csv').open('w') as stream:
            w=csv.DictWriter(stream,fieldnames=lines[0],lineterminator='\n')
            w.writeheader()
            w.writerows(lines)
if __name__=='__main__':audit(Path(sys.argv[1]))
