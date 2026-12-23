"""Validate derived outputs without requiring any native executables or recording bank."""
from pathlib import Path
import sys,csv,math


def read(f):
    with f.open(newline='')as fh:return list(csv.DictReader(fh))

def select(rows,**kw):return [q for q in rows if all(q[k]==v for k,v in kw.items())]

def verify(folder):
    names=['dev11','dev12','dev13']
    core={q['arm']:q['core']for q in read(folder/'beats/identity.csv')}
    assert list(core)==names and len(set(core.values()))==3
    cases=read(folder/'beats/branches.csv')
    changed=select(read(folder/'beats/changes.csv'),arm='dev13')
    assert {(r['index'],r['frame']) for r in cases}=={(r['index'],r['frame'])for r in changed}
    for r in cases:
        assert r['branch'] in {'crossing','fade','masked','split','phase'}
        assert float(r['without_'+r['branch']])==float(r['dev12'])
    for tag in names:
        for part,count in [('fixed',810),('mirror',400),('held',312),('unisons',864)]:
            rows=read(folder/part/(tag+'.csv'))
            assert len(rows)==count and {q['core']for q in rows}=={core[tag]}
            if part not in ('mirror','held'):continue
            assert len({r['pcm']for r in rows})==count
            assert len(read(folder/part/(tag+'-frames.csv')))==sum(int(r['n'])for r in rows)
            summary=select(read(folder/part/'summary.csv'),arm=tag)
            assert len(summary)==8 and sum(int(r['runs'])for r in summary)==count
            windows=select(read(folder/part/'bounds.csv'),arm=tag)
            signed=select(read(folder/part/'signed-response.csv'),arm=tag,direction='both')
            assert len(windows)==48 and len(signed)==6
            for q in summary:
                if q['shape']=='fixed':continue
                key=dict(shape=q['shape'],mirror=q['mirror'])
                g=select(windows,**key)
                assert int(q['n'])==sum(int(r['requested'])for r in g)
                assert int(q['n'])-int(q['missing'])==sum(int(r['tracked'])for r in g)
                assert int(q['outside1'])==sum(int(r['below1'])+int(r['above1'])for r in g)
                assert int(q['outside5'])==sum(int(r['outside5'])for r in g)
                z,=select(signed,**key)
                assert int(z['n'])==sum(int(r['requested'])for r in g if int(r['start_ms'])<240)
                assert int(z['pairs'])==int(z['active_pairs'])+int(z['stop_pairs'])
                assert int(z['opposite_step01'])==int(z['active_back01'])+int(z['stop_back01'])
        summary=select(read(folder/'fixed/summary.csv'),arm=tag,axis='all')
        assert len(summary)==3
        for row in summary:
            selected=select(read(folder/'fixed'/(tag+'.csv')),window=row['window'])
            assert len(selected)==270
            for f in ('n','missing','pairs','step005','step01','step025','step05','step1','step5','tv','peak'):
                assert math.isclose(float(row[f]),(max if f=='peak' else sum)(float(r[f])for r in selected))
        tabs=select(read(folder/'beats/tables.csv'),arm=tag)
        assert len(tabs)==5
        assert {q['table']:int(q['rows'])for q in tabs}['strobe.csv']==10560
        beat,=select(read(folder/'beats/identity.csv'),arm=tag)
        assert int(beat['frames'])==207120 and int(beat['trials'])==2640
        assert int(beat['vs12_pitch'])<=len(select(read(folder/'beats/changes.csv'),arm=tag))
        for panel,n in [('recorded',864),('late',120),('expanded',1152),('deep',432),('trough',1728),('unisons',864)]:
            data=read(folder/(panel+'-identity.csv'))
            assert len({r['pcm']for r in data})==1 and len(data)==3
            q,=select(data,arm=tag)
            assert int(q['n'])==n
        print('Verified',tag,'all ten panels',core[tag])

if __name__=='__main__':verify(Path(sys.argv[1]))
