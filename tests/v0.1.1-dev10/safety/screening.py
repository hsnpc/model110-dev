"""Keep the discarded prototype separate from the release comparison."""
import csv
from pathlib import Path
import sys
import hashlib

from boundary import save
from ring_changes import steps


def read(p):
    with p.open() as source:
        return list(csv.DictReader(source))


def collect(raw, folder):
    out = []
    for test in ('deep', 'trough'):
        a, b = [read(folder/test/(k+'.csv')) for k in ('dev9','dev10')]
        z = {j:(x,y) for j,(x,y) in enumerate(zip(a,b,strict=True)) if x['stream']!=y['stream']}
        changes = steps(raw,test,z)
        core = hashlib.sha256((raw/'dev10/native/core.a').read_bytes()).hexdigest()
        assert core=='8e210e02f23d56cfffea929c295d972c4f210eff7f5f771e5eed1317e746b2ab'
        for arm in ('static','motion'):
            for name, rows in [('dev9',a),('discarded',b)]:
                group = [q for q in rows if q['arm']==arm]
                selected = [q for q in changes if rows[q['id']]['arm']==arm]
                digest = hashlib.sha256(''.join(q['stream']+'\n' for q in group).encode()).hexdigest()
                k = 'dev9' if name=='dev9' else 'dev10'
                out.append(dict(panel=test,arm=arm,build=name,n=len(group),
                                core=core if name=='discarded' else hashlib.sha256((raw.parent/'dev9/native/core.a').read_bytes()).hexdigest(),
                                stream_digest=digest,
                                changed=sum(x['arm']==arm for x,y in z.values()) if name=='discarded' else 0,
                                earlier=sum(x['arm']==arm and bool(x['delay_ms']) and bool(y['delay_ms'])
                                            and float(y['delay_ms'])<float(x['delay_ms']) for x,y in z.values()) if name=='discarded' else 0,
                                later=sum(x['arm']==arm and bool(x['delay_ms']) and bool(y['delay_ms'])
                                          and float(y['delay_ms'])>float(x['delay_ms']) for x,y in z.values()) if name=='discarded' else 0,
                                step1=sum(int(x['all_step1']) for x in group),
                                dip_step1=sum(int(x['dip_step1']) for x in group),
                                dip_step5=sum(int(x['dip_step5']) for x in group),
                                altered_step_pairs=len(selected),altered_reverse1=sum(x['reverse1_'+k] for x in selected)))
    return out


if __name__=='__main__':
    raw,folder,target=map(Path,sys.argv[1:])
    save(target/'discarded.csv',collect(raw,folder))
