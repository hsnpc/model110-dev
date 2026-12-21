"""Verify numerical motion reports without audio or a native build."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from score16 import DEV, FROZEN, PRIOR, OLD_PANELS, EXTRA, SIZES, read, summarize, save, total, paired


def check(out):
    old = json.loads((FROZEN/'summary.json').read_text())
    for tag in ('v015','v016'):
        base = out/tag
        report = json.loads((base/'summary.json').read_text())
        for panel in OLD_PANELS:
            info = report[panel]
            if info['equal_archive']:
                assert info['sha256']==old[panel]['trace']['sha256']
                folder = FROZEN/panel if panel=='recorded' else PRIOR/(panel+'009')
                path = folder/'frames.csv.gz'
            else:
                assert tag=='v016'
                path = base/(panel+'-frames.csv.gz')
            with gzip.open(path,'rb') as f:
                raw = f.read()
            assert hashlib.sha256(raw).hexdigest()==info['sha256']
            assert raw.count(b'\n')-1==info['frames']==old[panel]['trace']['frames']
        recorded = read(base/'recorded-response.csv')
        summary = report['recorded']['response']
        assert len(recorded)==738==int(summary['trials'])
        assert sum(bool(r['three_frame_midpoint_delay_ms']) for r in recorded)==int(summary['midpoint_3_frames'])
        assert total(recorded,'scaled_settled')==int(summary['scaled_settled'])
        for panel in EXTRA:
            info = report[panel]
            assert info['core']==report['legacy_core']
            table = read(base/(panel+'-trials.csv'))
            assert len(table)==SIZES[panel]
            assert len(set(r['mode'] for r in table))==3
            if panel=='composite':
                assert len(set(r['family'] for r in table))==8
                assert len(set(r['id'] for r in table))==48
                assert len(set(r['reference'] for r in table))==6
            with TemporaryDirectory() as tmp:
                test = Path(tmp)/'test.csv'
                save(test,summarize(panel,table))
                assert read(test)==read(base/(panel+'-summary.csv'))
            if tag=='v016':
                assert paired(out,panel,write=False)==info['paired']
                if not info['paired']['changed']:
                    for k in ('trials.csv','hops.csv.gz'):
                        a,b = [out/v/(panel+'-'+k) for v in ('v015','v016')]
                        if k.endswith('.gz'):
                            with gzip.open(a,'rb') as x, gzip.open(b,'rb') as y:
                                assert x.read()==y.read()
                        else:
                            assert read(a)==read(b)
    print('Motion and beat archives verified')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results',type=Path)
    check(p.parse_args().results)
