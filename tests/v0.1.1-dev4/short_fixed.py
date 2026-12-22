"""Re-score the historical movements on fixed dry references while retaining the new dry scores."""
from pathlib import Path
import csv,gzip,subprocess,sys,shutil,tempfile
here=Path(__file__).resolve().parent
dev=here.parents[1]
legacy=here.parent/'v0.1.1-dev2'
sys.path.insert(0,str(legacy))
import short
def run(folder,dest):
    dest.mkdir(exist_ok=True,parents=True)
    old=dev/'validation/v0.1.1-dev3/short'
    own=short.c.short(folder)
    changed=[]
    for file in ('trials.csv','manifest.csv'):shutil.copyfile(folder/file,dest/file)
    with gzip.open(folder/'frames.csv.gz','rt') as a,gzip.open(old/'frames.csv.gz','rt') as b,gzip.open(dest/'frames.csv.gz','wt') as f:
        reader=csv.DictReader(a)
        writer=csv.DictWriter(f,reader.fieldnames)
        writer.writeheader()
        for candidate,base in zip(reader,csv.DictReader(b),strict=True):
            assert all(candidate[k]==base[k]for k in base if k not in ('control_mapped_c','warped_c'))
            assert bool(candidate['warped_c'])==bool(base['warped_c'])
            if candidate['control_mapped_c']!=base['control_mapped_c']:
                changed.append({k:candidate[k] for k in ('id','mode','path','t_s')})
                changed[-1].update(fixed=base['control_mapped_c'],own=candidate['control_mapped_c'])
            candidate['control_mapped_c']=base['control_mapped_c']
            writer.writerow(candidate)
    subprocess.run([sys.executable,dev/'tests/motion9/recorded/response.py',dest],check=True)
    short.compare(dest,dest)
    fixed=short.c.short(dest)
    if changed:short.c.save(dest/'dry-changes.csv',changed)
    changes=[]
    for a,b in zip(fixed,own,strict=True):
        assert short.c.key(a)==short.c.key(b)
        for k in a:
            if a[k]!=b[k]:
                changes.append(dict(id=a['id'],mode=a['mode'],path=a['path'],metric=k,fixed=a[k],own=b[k]))
    if changes:short.c.save(dest/'own-deltas.csv',changes)
    print('Changed references',len(changed),'own score differences',len(changes))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
