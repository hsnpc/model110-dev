"""Check historical Dev manifests using their exact version of both shared indexes."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT/'docs/inventories/v017'

def main():
    for code in ['007','008','012','013','014','015','016','017']:
        folder = ROOT/'validation'/('v'+code)
        home = folder if code in ('007','008') else ROOT
        count = 0
        for row in (folder/'checksums.sha256').read_text().splitlines():
            expected, name = row.split(maxsplit=1)
            path = home/name.lstrip('*')
            if path == ROOT/'README.md':
                path = SAVED/'root.txt'
            if path == ROOT/'docs/README.md':
                path = SAVED/'docs.txt'
            assert path.resolve().is_relative_to(ROOT)
            assert hashlib.sha256(path.read_bytes()).hexdigest()==expected, (code, name)
            count += 1
        print('v'+code, count, 'file digests verified')

if __name__=='__main__':
    main()
