"""Compare the optional 20-suite host fixtures with the separate 93-trace recording panel."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,csv,sys,os,argparse
kit=Path(os.environ['DEV'])
args=argparse.ArgumentParser(description=__doc__)
args.add_argument('log',type=Path)
args.add_argument('--out',type=Path,default=Path('results/field/optional-host-checks.csv'))
args.add_argument('--stored',type=Path,help='compare a verified field/inputs.csv without decoding the private media again')
a=args.parse_args()
log=json.loads(a.log.read_text())
assert log['suites_total']==20 and log['optional_fixture_checks_skipped']==19 and log['no_fixtures']
assert log['core_lib_sha256']==hashlib.sha256(Path(os.environ['CORE17']).read_bytes()).hexdigest()
spec=(kit/'tests/gemini/fixtures-sha256.txt').read_text()
manifest={name:(stamp,clip)for stamp,name,clip in re.findall(r'([a-f0-9]{64})\s+(\S+\.f32)\s+# from (\d+\.mp4)',spec)}
assert len(manifest)==11
with (kit/'validation/v0.1.1-dev16/regression/field/inputs.csv').open()as h:
    panel={'100003'+r['clip']+'.mp4':r['pcm'] for r in csv.DictReader(h)}
assert len(panel)==15
for name,(digest,clip) in manifest.items():
    assert clip not in panel and digest not in panel.values()
if a.stored:
    with a.stored.open() as h:
        verified={'100003'+r['clip']+'.mp4':r['pcm'] for r in csv.DictReader(h)}
    assert panel==verified
else:
    for video,digest in panel.items():
        p=Path('field')/(video[6:10]+'.f32')
        assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
rows=[]
for s in log['suites']:
    for line in s['lines']:
        m=re.fullmatch(r'\[SKIP\] \[FIELD\] (\w+)\. (\S+\.f32) \(disabled\)',line)
        if not m:continue
        case,key=m.groups()
        stamp,clip=manifest.get(key,('',''))
        rows.append(dict(suite=s['suite'],case=case,fixture=key,source=clip,expected_pcm=stamp,
                         same_as_recording_panel='no' if stamp else 'unknown',outcome='skipped'))
counts=Counter(r['fixture']for r in rows)
assert len(rows)==19 and len({r['suite'] for r in rows})==6
assert set(counts)==set(manifest)|{'repro_buzz_real.f32','repro_cs6_real.f32'}
assert sum(counts[k]for k in manifest)==17
for r in rows:r['uses']=counts[r['fixture']]
a.out.parent.mkdir(exist_ok=True,parents=True)
with a.out.open('w',newline='')as h:
    w=csv.DictWriter(h,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
print('Optional host checks:',len(rows),'across',len(counts),'files','manifest-backed',len(manifest))
