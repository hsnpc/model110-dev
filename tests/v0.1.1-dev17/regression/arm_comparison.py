"""Compare matched A8 and A9 evidence. Mark how many trials ran directly on each archive."""
import csv

def compare(root):
    def rows(base,name):
        with (base/(name+'.csv')).open() as f:
            return list(csv.DictReader(f))
    screen=root/'screen'
    coverage=[{r['panel']:r for r in rows(base,'coverage')}for base in (screen,root)]
    for panel,name,unit in [
        ('bank','bank/replays','direct starts'),
        ('continuous','transfer/series-streams','streams'),
        ('reversals','transfer/reversal-streams','streams'),
        ('holds','transfer/hold-streams','streams'),
        ('offgrid','offgrid/streams','streams'),
        ('auxiliary','auxiliary/digests','tables'),
        ('interference','safety/inventory','panels'),
        ('primary field','field/primary','traces'),
        ('older field','field/older','traces')]:
        a,b=[c[panel] for c in coverage]
        assert a['unit']==b['unit'] and a['comparisons']==b['comparisons']
        baseline=rows(screen,name)
        count=0
        for before,after in zip(baseline,rows(root,name),strict=True):
            # Direct status can differ on retained panels. Each matched digest has
            # to describe the same input, metadata and dev16 reference.
            excluded={'dev17','direct','a8_direct','retained'}
            def meta(r):return {k:v for k,v in r.items() if k not in excluded}
            assert meta(before)==meta(after),(panel,before,after)
            count+=int(before['dev17']!=after['dev17'])
        yield dict(panel=panel,unit=a['unit'],total=a['comparisons'],
                   a8_direct=a['direct'],a9_direct=b['direct'],evidence=unit,
                   digests=str(len(baseline)),changed_digests=str(count))
