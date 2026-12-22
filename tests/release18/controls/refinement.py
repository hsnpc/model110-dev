"""Compare saved panel results around the last decay-veto threshold change."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
from baseline import read, save


def decoded(path):
    return gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes()


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def count(data):
    # Every stored result uses one line per row, including the header.
    count = data.count(b'\n')
    assert count >= 2 and data.endswith(b'\n')
    return count - 1


def panels(root):
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if path.parent == root or relative.parts[0] == 'timing':
            continue
        if path.is_file() and path.suffix in ('.csv', '.gz'):
            yield relative


def collect(first, release, earlier_core, release_core):
    original = json.loads((first / 'identity.json').read_text())['tested']
    earlier = sha(earlier_core.read_bytes())
    selected = sha(release_core.read_bytes())
    assert original == [earlier] and earlier != selected
    assert list(panels(first)) == list(panels(release))
    entries, changed = [], []
    for name in panels(first):
        left, right = (decoded(root / name) for root in (first, release))
        n = count(left)
        assert n == count(right), name
        changed_count = 0
        if left != right:
            columns = None
            for i, (before, after) in enumerate(zip(io.BytesIO(left), io.BytesIO(right), strict=True)):
                if before == after:
                    if not i:
                        columns = next(csv.reader([before.decode()]))
                    continue
                assert i and columns and before.endswith(b'\n') and after.endswith(b'\n')
                old, new = (next(csv.reader([v.decode()])) for v in (before, after))
                assert len(columns) == len(old) == len(new)
                for key, a, b in zip(columns, old, new):
                    if a != b:
                        assert key not in ('pcm_sha256', 'clip_sha256', 'sample', 't_s', 'sr')
                changed.append(dict(path=name.as_posix(), row=i, prior_line=before.rstrip(b'\r\n').decode()))
                changed_count += 1
        entries.append(dict(path=name.as_posix(), rows=n, changed_rows=changed_count,
                            prior_sha256=sha(left), selected_sha256=sha(right),
                            prior_core=earlier, selected_core=selected))
    assert len(entries) == 74
    save(release / 'refinement.csv', entries)
    if changed:
        save(release / 'refinement-rows.csv', changed)
    print('Changed', len(changed), 'rows across', sum(r['changed_rows'] > 0 for r in entries), 'of', len(entries), 'tables')
    verify(release, selected)


def verify(root, selected):
    entries = read(root / 'refinement.csv')
    assert [r['path'] for r in entries] == [p.as_posix() for p in panels(root)]
    assert len(entries) == 74
    assert len({r['prior_core'] for r in entries}) == 1
    patch = root / 'refinement-rows.csv'
    revisions = defaultdict(dict)
    if patch.is_file():
        for item in read(patch):
            i = int(item['row'])
            group = revisions[item['path']]
            assert i > 0 and i not in group
            group[i] = item['prior_line'].encode()
    for item in entries:
        assert item['prior_core'] != selected == item['selected_core']
        name = item['path']
        payload = decoded(root / name)
        assert count(payload) == int(item['rows']) and sha(payload) == item['selected_sha256'], name
        rows = revisions.pop(name, {})
        assert len(rows) == int(item['changed_rows']), name
        if rows:
            stream = io.BytesIO()
            for i, line in enumerate(io.BytesIO(payload)):
                if i in rows:
                    prior = rows.pop(i)
                    assert line.rstrip(b'\r\n') != prior
                    line = prior + (b'\r\n' if line.endswith(b'\r\n') else b'\n')
                stream.write(line)
            assert not rows, name
            payload = stream.getvalue()
        assert sha(payload) == item['prior_sha256'], name
    assert not revisions


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('first', 'release', 'earlier-core', 'release-core'):
        parser.add_argument('--' + key, type=Path, required=True)
    collect(**vars(parser.parse_args()))
