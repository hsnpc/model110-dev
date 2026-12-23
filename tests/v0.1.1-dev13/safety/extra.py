"""Reconcile new native outcomes with saved dev11/dev12 cancellation panels."""
from pathlib import Path
import sys
from legacy import ROOT,read,save,digest
import expanded
history=ROOT/'validation/v0.1.1-dev12/safety'
inventory={q['panel']:q for q in read(history/'inventory.csv')}
sys.path.append(str(ROOT/'tests/v0.1.1-dev10/safety'))
import trough_scores

def compare(inp,out,panel,arms):
    full={}
    key='stream'
    if panel=='expanded':
        expanded.compare({v:(inp,v)for v in arms},out,read,save,digest)
        key='sha'
        full={tag:[r for r in read(inp/tag/'expanded.csv')if r['window']=='full']for tag in arms}
    elif panel in ('deep','trough'):
        for tag in arms:
            full[tag]=trough_scores.score(inp/panel,tag)
            save(out/panel/(tag+'-summary.csv'),trough_scores.summarize(full[tag]))
    else:
        full={tag:read(out/panel/(tag+'.csv')) for tag in arms}
        for tag in ('dev11','dev12'):
            if panel!='unisons':
                assert full[tag]==read(history/panel/(tag+'.csv'))
    count={'trough':1728,'deep':432,'unisons':864,'expanded':1152,'late':120,'recorded':864}[panel]
    totals=[]
    changed=[]
    ref=full['dev12']
    for tag,rows in full.items():
        assert len(rows)==count
        for r,q in zip(rows,ref,strict=True):
            assert all(r[k]==q[k]for k in list(q)[:list(q).index(key)])
        hashes=digest(r['pcm']for r in rows)
        result=digest(r[key]for r in rows)
        if panel in inventory:
            assert hashes==inventory[panel]['inputs']
            if tag!='dev13':assert result==inventory[panel][tag]
        if tag in ('dev11','dev12')and panel=='unisons':
            assert rows==read(history/panel/(tag+'.csv'))
        metrics=dict(panel=panel,arm=tag,n=len(rows),pcm=hashes,stream=result)
        for f in (key,'labels','rings','harmonics'):
            if f not in ref[0]:continue
            for old in ('dev11','dev12'):
                metrics[f+'_vs_'+old]=sum(a[f]!=b[f] for a,b in zip(rows,full[old]))
        totals.append(metrics)
        print(panel,tag,count,metrics[key+'_vs_dev12'])
        for j,(a,b)in enumerate(zip(rows,ref)):
            if a[key]!=b[key] and panel in ('trough','deep'):
                for v in arms:changed.append(dict(version=v,**full[v][j]))
    save(out/(panel+'-identity.csv'),totals)
    if changed:
        save(out/panel/'changed.csv',list({(r['version'],r['id']):r for r in changed}.values()))

if __name__=='__main__':compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:])
