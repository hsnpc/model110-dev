"""Inspect changed fixed-AM traces against the dry source, including after each dip."""
import argparse
from pathlib import Path
import tempfile

import numpy as np

from review import BASE, LABELS, read, save
import composite as c


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("audio","out","current"):
        p.add_argument("--"+name,type=Path,required=True)
    for v in LABELS:
        p.add_argument("--"+v,nargs=2,type=Path,required=True)
    a=p.parse_args()
    draws=read(a.out/"disjoint-trials.csv")
    rows=[read(BASE/"composite-trials.csv"),read(a.current)]
    for i,v in enumerate(LABELS):
        rows[i]+=[r for r in draws if r["version"]==v]
    changed={}
    for x,y in zip(*rows,strict=True):
        assert x["pcm_sha256"]==y["pcm_sha256"] and x["mode"]==y["mode"]
        if x["path"]=="fixed" and x["stream_sha256"]!=y["stream_sha256"]:
            changed[x["id"],x["mode"]]=dict(zip(LABELS,(x,y)))
    index={r["id"]:r for r in read(a.audio/"catalog.csv")}
    measurements={}
    for v in LABELS:
        with tempfile.TemporaryDirectory() as tmp:
            app,archive=getattr(a,v)
            exe=c.driver(app,archive,Path(tmp))
            for key in sorted({k[0] for k in changed}):
                row=next(z[v] for k,z in changed.items() if k[0]==key)
                sr,ref=int(row["sr"]),int(row["reference"])
                base,clock,am,render=c.render_source(a.audio,index[key],float(row["off_c"]),ref,sr)
                for path in ("dry","fixed"):
                    pcm,_=render(clock*0,path=="fixed")
                    for mode,digest,stream,b in c.traces(exe,pcm,sr,ref):
                        if (key,mode) not in changed:
                            continue
                        if path=="fixed":
                            sample=changed[key,mode][v]
                            assert digest==sample["pcm_sha256"] and stream==sample["stream_sha256"]
                        times=b[:,0]/sr-c.LEAD
                        measurements[key,mode,v,path]=times,np.interp(times,clock,am),c.rec.as_cents(b,base)
    records=[]
    for key,mode in changed:
        u,w=(measurements[key,mode,v,"fixed"][2] for v in LABELS)
        t,gain,dry=measurements[key,mode,LABELS[0],"dry"]
        np.testing.assert_array_equal(dry,measurements[key,mode,LABELS[1],"dry"][2])
        for i in np.flatnonzero((u!=w)&(~np.isnan(u)|~np.isnan(w))):
            records.append(dict(id=key,mode=mode,time_s=c.num(t[i]),gain=c.num(gain[i]),
                dry_c=c.num(dry[i]),v016_c=c.num(u[i]),v017_c=c.num(w[i]),
                old_ae_c=c.num(abs(u[i]-dry[i])),new_ae_c=c.num(abs(w[i]-dry[i]))))
    if records:
        save(a.out/"fixed-changes.csv",records)


if __name__=="__main__":
    main()
