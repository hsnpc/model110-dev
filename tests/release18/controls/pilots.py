"""Collect two rejected development results and the same cases in the release build."""
import argparse
import json
from pathlib import Path
from baseline import F, read, save, digest


def collect(a):
    tags = []
    frozen = read(F/'motion/shapes-trials.csv')
    for folder in (a.early, a.strict, a.release):
        src = folder / 'shapes'
        core = json.loads((src/'identity.json').read_text())['core']
        active = read(src/'trials.csv')
        assert len(frozen) == len(active) == 360
        for i, (base, new) in enumerate(zip(frozen, active, strict=True), 1):
            assert all(base[k]==new[k] for k in ('mode','midi','path','vib','pcm_sha256'))
            if base['vib'] != '10' or base['midi'] != '94':
                continue
            tags.append(dict(core=core, panel='vibrato', row=i,
                             mode=new['mode'], case=new['path'], rate=new['rate'],
                             old_settled=base['settled'], new_settled=new['settled'],
                             old_over5=base['late_over5'], new_over5=new['late_over5'],
                             old_ms=base['cross_ms'], new_ms=new['cross_ms'],
                             old_upper_median='', new_upper_median=''))
    for root, core in [(a.sparse,a.pilot_core),(a.release,a.release_core)]:
        frozen = read(F/'controls/host/host/trials.csv')
        trial = read(root/'host/host/trials.csv')
        assert len(frozen)==len(trial)==315
        for i,(base,new) in enumerate(zip(frozen,trial,strict=True),1):
            assert list(base.values())[:5]==list(new.values())[:5]
            if base['case'] != 'A3_h1-2_up3':
                continue
            tags.append(dict(core=digest(core),panel='sparse',row=i,mode=new['mode'],
                             case=new['case'],rate=new['sr'],
                             old_settled=int(bool(base['settled_after_turn_ms'])),
                             new_settled=int(bool(new['settled_after_turn_ms'])),
                             old_over5='',new_over5='',
                             old_ms=base['settled_after_turn_ms'],new_ms=new['settled_after_turn_ms'],
                             old_upper_median=base['upper_median_abs_c'],new_upper_median=new['upper_median_abs_c']))
    assert len(tags)==112
    save(a.release/'development.csv',tags)


def verify(root, candidate):
    rows = read(root/'development.csv')
    assert len(rows)==112
    indexed={(r['core'],r['panel'],r['row']):r for r in rows}
    assert len(indexed)==112
    assert len({r['core'] for r in rows})==4
    for name in ('sparse','vibrato'):
        group=[r for r in rows if r['panel']==name]
        if name=='sparse':
            base = read(F/'controls/host/host/trials.csv')
            new = read(root/'host/host/trials.csv')
            assert len(group)==4
        else:
            base = read(F/'motion/shapes-trials.csv')
            new = read(root/'shapes/trials.csv')
            assert len(group)==108
        for r in group:
            i=int(r['row'])-1
            assert (candidate,name,r['row']) in indexed
            assert r['mode']==base[i]['mode']
            if name=='sparse':
                assert r['case']==base[i]['case']=='A3_h1-2_up3'
                assert r['old_upper_median']==base[i]['upper_median_abs_c']
                assert r['old_ms']==base[i]['settled_after_turn_ms']
                if r['core']==candidate:
                    assert r['new_ms']==new[i]['settled_after_turn_ms']
                    assert r['new_upper_median']==new[i]['upper_median_abs_c']
            else:
                assert r['case']==base[i]['path'] and base[i]['midi']=='94' and base[i]['vib']=='10'
                for first,second in [('settled','settled'),('ms','cross_ms'),('over5','late_over5')]:
                    assert r['old_'+first]==base[i][second]
                    if r['core']==candidate:
                        assert r['new_'+first]==new[i][second]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('early','strict','release','sparse','pilot_core','release_core'):
        p.add_argument('--'+arg.replace('_','-'),type=Path,required=True)
    collect(p.parse_args())
