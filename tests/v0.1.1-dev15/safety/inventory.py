"""Collate raw playback identities with explicit denominators across the twelve panels."""
from pathlib import Path
import sys
from legacy import read,save,digest

SIZES=dict(reversal=672,modulation=240,mirror=400,fixed=270,held=312,beats=2640,unisons=864,recorded=864,
           late=120,deep=432,trough=1728,expanded=1152)

def submit(work,out,arms):
    result=[]
    cores={q['arm']:q['core']for q in read(out/'beats/identity.csv')}
    for panel,size in SIZES.items():
        traces={}
        for tag in arms:
            if panel=='beats':
                rows=read(work/tag/'beats/manifest.csv')
                traces[tag]=[(q['pcm_sha256'],q['stream_sha256'])for q in rows]
            elif panel in ('deep','trough','recorded','late'):
                rows=read(work/panel/(tag+'.csv'))
                traces[tag]=[(q['pcm'],q['stream'],q['labels'],q.get('rings',''))for q in rows]
            elif panel=='expanded':
                rows=[q for q in read(work/tag/'expanded.csv') if q['window']=='full']
                traces[tag]=[(q['pcm'],q['sha'],q['labels'],q['rings'])for q in rows]
            else:
                rows=read(out/panel/(tag+'.csv'))
                if panel=='fixed':rows=[q for q in rows if q['window']=='all']
                if panel=='modulation':rows=[q for q in rows if q['window']=='move']
                assert {q['core']for q in rows}=={cores[tag]}
                traces[tag]=[(q['pcm'],q.get('sha') or q['stream'],q['labels'],q.get('harmonics',''))for q in rows]
            assert len(traces[tag])==size
        for tag in arms:
            z=dict(arm=tag,panel=panel,playbacks=size,core=cores[tag],
                   pcm=digest(r[0]for r in traces[tag]),output=digest(r[1]for r in traces[tag]))
            for prior in arms[:2]:
                matches=list(zip(traces[tag],traces[prior],strict=True))
                assert all(a[0]==b[0]for a,b in matches)
                z['changed_vs_'+prior]=sum(a[1]!=b[1]for a,b in matches)
                if panel=='beats':
                    edited=[q for q in read(out/'beats/direct.csv')if q['baseline']==prior and q['arm']==tag]
                    assert len(edited)==z['changed_vs_'+prior]
                    labels=sum(int(q['tracked_change'])>0 for q in edited)
                    rings=sum(int(q['harmonic_change'])>0 for q in edited)
                else:
                    labels=sum(a[2]!=b[2]for a,b in matches)
                    rings=sum(a[3]!=b[3]for a,b in matches)
                    if not traces[tag][0][3]:
                        # Fixed, mirror, held, late, modulation and reversal hash every column except pitch.
                        # A changed combined signature requires a frame audit.
                        rings=0 if labels==0 else ''
                z['labels_vs_'+prior]=labels
                z['strobe_vs_'+prior]=rings
            result.append(z)
    assert sum(SIZES.values())==9694
    prior=Path(__file__).resolve().parents[3]/'validation/v0.1.1-dev14/safety/inventory.csv'
    lookup={(r['arm'],r['panel']):r for r in read(prior)}
    for r in result:
        if r['arm'] in ('dev13','dev14') and r['panel']!='reversal':
            ref=lookup[r['arm'],r['panel']]
            assert all(str(r[k])==ref[k] for k in ('playbacks','core','pcm','output')),r
    save(out/'inventory.csv',result)
    print('Verified deterministic input identities across',len(arms),'versions')
if __name__=='__main__':submit(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
