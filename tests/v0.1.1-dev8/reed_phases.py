"""Repeat the downward-first turn on two other C6 harmonicas at 27 offsets."""
from pathlib import Path
import subprocess, sys, tempfile
import csv

n = Path(__file__).resolve().parent
safety=n/'safety'
out=Path(sys.argv[1])
fields=['trials','differences','summary','examples']
result={tag:[] for tag in fields}
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    script=safety/'harmonica.py'
    for clip in ['ext_chromaticharmonica_084_198e6c53','ext_chromaticharmonica_084_705f8bf4']:
        folder=root/clip
        subprocess.run([sys.executable,script,sys.argv[2],sys.argv[2],sys.argv[3],folder,clip],
            check=True)
        for tag in fields:
            path=folder/f'harmonica-{tag}.csv'
            if not path.exists() and tag in ('differences','examples'):continue
            with path.open() as f:
                for row in csv.DictReader(f):
                    result[tag].append(dict(id=clip,**row))
for tag,records in result.items():
    if not records:continue
    with (out/f'reed-phases-{tag}.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
