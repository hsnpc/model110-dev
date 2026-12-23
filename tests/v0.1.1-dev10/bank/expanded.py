"""Prepare the legacy range reader's metadata without modifying the supplied bank."""
import csv
from hashlib import sha256
import io
from pathlib import Path
import sys


def prepare(bank, work):
    work.mkdir(exist_ok=True, parents=True)
    for name in ('clips','catalog.csv','sources.csv'):
        src, link = bank/name, work/name
        if not src.exists():
            raise FileNotFoundError(src)
        if not link.exists():
            link.symlink_to(src, target_is_directory=src.is_dir())
        if not link.samefile(src):
            raise ValueError('Different bank in scratch: ' + str(link))
    with (bank/'catalog.csv').open(newline='', encoding='utf-8') as f:
        rows = list(csv.reader(f))
    legacy = io.StringIO(newline='')
    csv.writer(legacy).writerows(row[:20] for row in rows)
    data = legacy.getvalue().encode('utf-8')
    expected = '787796bff1b37175c757938d30c1458c0ea689dcae5d28f684bfec8107172bd0'
    if sha256(data).hexdigest() != expected:
        raise ValueError('Expected original 3,247-clip bank')
    path = work/'clips.csv'
    if not path.exists():
        path.write_bytes(data)
    if path.read_bytes() != data:
        raise ValueError('Different range metadata in scratch: ' + str(path))


if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
