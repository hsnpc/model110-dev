"""Rebuild all 22 comparison digests from the two earlier runs and one new run."""
import sys
from pathlib import Path
import expanded,precision
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev11/safety'))
from match import PANELS, digest, file_hash, read, save, unpack, validate_arm
PREV=ROOT/'validation/v0.1.1-dev11/safety'

def collect(prev,current,out,stage):
    final=stage=='final'
    arms={'dev10':(prev/'base','dev10'),'dev11':(prev/'final','dev10')}
    if final: arms['dev12']=(current/'final','dev10')
    refs={r['panel']:r for r in read(PREV/'inventory.csv')}
    manifest=[]
    for arm,(folder,slot) in arms.items():
        for row in validate_arm(folder,slot).splitlines():
            sha,filename=row.split()
            manifest.append(dict(build=arm,binary=filename,sha256=sha))
        assert tuple(q['sha256'] for q in manifest if q['build']==arm)[0]==file_hash(folder/slot/'native/core.a')
    inventory=[]
    changes=[]
    for panel,expected in PANELS.items():
        r=refs[panel]
        items={tag:unpack(path,10,panel,tag=='dev10') for tag,(path,slot) in arms.items()}
        inputs=[a for a,b in items['dev10']]
        assert len(inputs)==expected and r['inputs']==digest(inputs)
        summary=dict(panel=panel,n=expected,comparison=r['comparison'],inputs=digest(inputs))
        for tag,z in items.items():
            assert [a for a,b in z]==inputs
            summary[tag]=digest(y for x,y in z)
            if tag!='dev12':assert summary[tag]==r[tag],(tag,panel)
        if final:assert (current/'final'/(panel+'.done')).is_file(),panel
        for tag in list(arms)[1:]:
            summary['vs10_'+tag]=sum(x!=y for x,y in zip(items['dev10'],items[tag],strict=True))
        assert int(r['changed_10_to_11'])==summary['vs10_dev11']
        if final: summary['vs11_dev12']=sum(x!=y for x,y in zip(items['dev11'],items['dev12'],strict=True))
        for j,row in enumerate(zip(*items.values(),strict=True)):
            values={tag:item[1] for tag,item in zip(arms,row)}
            if len(set(values.values()))==1:continue
            changes.append(dict(panel=panel,index=j,input_id=inputs[j],**values))
        print(panel,expected,summary['vs10_dev11'],summary.get('vs11_dev12',''),flush=True)
        inventory.append(summary)
    if final:
        precision.short(arms,out,read,save,file_hash)
        expanded.compare(arms,out,read,save,digest)
        precision.beats(arms,out,read,save,file_hash)
        if (out/'beat-trajectories.csv').exists():
            save(out/'beat-effects.csv',precision.beat_metrics(read(out/'beat-trajectories.csv'),arms))
        precision.reversals(arms,out,read,save)
        import sensitivity
        sensitivity.compare(out,prev/'final',current/'final',sensitivity.AVAILABLE)
    save(out/'inventory.csv',inventory)
    save(out/'builds.csv',manifest)
    save(out/'changes.csv',changes)

if __name__=='__main__':collect(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
