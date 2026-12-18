"""Verify alignment, on-disk manifests, mode pairs, status streams and fixed controls."""
from run import *
from collections import Counter,defaultdict

def check(root,audio):
    c=read(root/'catalog.csv')
    assert len(set(r['clip_sha256'] for r in c))==len(c)
    if audio:
        assert {r['id']:r['clip_sha256'] for r in read(audio/'clips.csv')}=={r['id']:r['clip_sha256'] for r in c}
        for r in c:
            assert sha(audio/r['clip'])==r['clip_sha256']
    report=dict(clips=len(c),screened=sum(not r['review'] for r in c))
    for suite in ('native','probes','controlled','guarded'):
        folder=root/suite
        if not folder.is_dir():continue
        trials=read(folder/'trials.csv')
        t={(r['case'],r['mode']):r for r in trials}
        assert len(t)==len(trials)
        if suite in ('native','probes'):
            plan=read(root/(suite+'.csv'))
            assert set(t)=={(p['case'],m) for p in plan for m in ('standard','strong')}
            assert sha(root/(suite+'.csv'))==json.loads((folder/'run.json').read_text())['plan']
        tracks=defaultdict(list)
        n=0
        with gzip.open(folder/'frames.csv.gz','rt') as f:
            for row in csv.DictReader(f):
                k=row['case'],row['mode']
                assert k in t
                tracks[k].append(row['status'])
                assert math.isfinite(float(row['hz'])) and 0<=float(row['ms'])<500
                n+=1
        assert len(tracks)==len(t)
        for k,v in t.items():
            line=''.join(tracks[k])
            assert v['track']==line and int(v['stable'])==int('+++' in line)
            assert int(v['no_output'])==int(set(line)=={'-'})
        report[suite]=dict(trials=len(t),frames=n)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--audio',type=Path)
    a=p.parse_args()
    print(json.dumps(check(a.root,a.audio),indent=2))
