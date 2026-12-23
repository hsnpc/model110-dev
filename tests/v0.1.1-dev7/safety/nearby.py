"""Follow-up on the two recordings with differences during a moving turn or initial hold."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from changed import c, read, save, D, V, G, player, replay
sys.path.insert(0, str(G))
from compare import score


def run(job):
    r, name, align, mode, waves, lead, spec_t, spec, pad, drivers, temp, archived = job
    grid = 440 * np.exp2((int(r["midi"])-69)/12)
    matches = []
    changes = []
    with tempfile.TemporaryDirectory(dir=temp) as scratch:
        path = Path(scratch)/"wave"
        for (kind,sign),(pcm,tx,move,clock) in waves.items():
            sample = bytes(4*pad)+pcm.tobytes()
            digest = hashlib.sha256(sample).hexdigest()
            path.write_bytes(sample)
            streams, values = zip(*(replay(exe,r,{"mode":mode},"direct",path) for exe in drivers))
            a,b=values
            np.testing.assert_array_equal(a[:,[0,1,3,4,5]],b[:,[0,1,3,4,5]])
            key = (name,mode,str(align),kind,str(sign))
            if key in archived:
                q=archived[key]
                assert q["pcm"]==digest and q["dev6"]==streams[0] and q["dev7"]==streams[1]
            t=(a[:,0]-pad)/r["rate"]-lead
            old,new=[np.where(v[:,1]==1,1200*np.log2(np.maximum(v[:,2],.01)/grid),np.nan) for v in values]
            base=dict(id=name,mode=mode,align=align,pad=pad,sign=sign,pcm=digest,dev6=streams[0],dev7=streams[1],
                      historical=int(key in archived),changed=int(sum(a[:,2]!=b[:,2])))
            if not sign:
                dry=np.stack([t,old])
                matches.append(dict(**base,guide="dry"))
                continue
            displacement=np.interp(t,tx,move)
            src=np.interp(t,tx,clock)
            src=np.where(abs(src-t)<1e-8,t,src)
            ctl=np.interp(src,dry[0],np.where(abs(dry[1])<=50,dry[1],np.nan),left=np.nan,right=np.nan)
            spectral=np.interp(src,spec_t,spec,left=np.nan,right=np.nan)
            for j in np.flatnonzero(a[:,2]!=b[:,2]):
                changes.append(dict(id=name,mode=mode,align=align,sign=sign,historical=base["historical"],
                    from_stop_ms=round((t[j]-.8)*1000,5),control=ctl[j]+displacement[j],
                    spectral=spectral[j]+displacement[j],dev6=old[j],dev7=new[j]))
            for tag,guide in [("control",ctl),("spectrum",spectral)]:
                q=dict(**base,guide=tag)
                for engine,y in [("dev6",old),("dev7",new)]:
                    z=score("historical",sign*20,t,y,displacement,guide)
                    eligible=np.isfinite(guide)&(abs(guide)<=50)&(abs(y-displacement)<=50)
                    for field in ("early_pairs","early_bad","arrival","ms","lost","hold5","strict","all_legs","blank","wrong"):
                        q[field+"_"+engine]=z[field]
                    for segment,window in [("prior",(t>=.25)&(t<.58)),("moving",(t>=.58)&(t<.8)),("after",t>=.8)]:
                        d=abs(y-displacement-guide)[window&eligible]
                        q[segment+"_n_"+engine]=len(d)
                        q[segment+"_over5_"+engine]=sum(d>5)
                        q[segment+"_abs_"+engine]=d.sum()
                matches.append(q)
    return matches,changes


def main(old, new, audio, work, out):
    names = ["orch_harp_065_mf_db27eb","ext_handchimes_070_30f2180a"]
    catalog = {r["id"]:r for r in read(audio/"catalog.csv")}
    keys=("id","mode","align","path","sign")
    archived = {tuple(r[k] for k in keys):r for r in read(D/"validation/v0.1.1-dev6/safety/reversals/streams.csv")
                if r["id"] in names and r["set"]==("transfer" if r["id"]==names[0] else "base")}
    fresh = out/"reversals/streams.csv"
    for r in read(fresh):
        key=tuple(r[k] for k in keys)
        if key in archived:
            archived[key]["dev7"]=r["dev7"]
    for r in archived.values():
        r.setdefault("dev7", r["dev6"])
    with tempfile.TemporaryDirectory() as temp:
        drivers=[]
        for app, version in [(old,"dev6"),(new,"dev7")]:
            folder=Path(temp)/version
            folder.mkdir()
            drivers.append(player(app,work/version/"native/core.a",folder))
        jobs=[]
        for name,folder in zip(names,["transfer",""]):
            r=next(r for r in read(V/folder/"plan.csv") if r["id"]==name)
            r["rate"]=int(r["rate"])
            assert r["rate"]==44100 and float(r["ref"])==440 and float(r["off"])==0
            signals=c.render(r,catalog[name],audio)
            for align in range(9):
                pad=round(1050*align/9)
                for mode in c.MODES:
                    jobs.append((r,name,align,mode,*signals,pad,drivers,temp,archived))
        with ThreadPoolExecutor(int(os.getenv("JOBS","2"))) as pool:
            trials,frames=zip(*pool.map(run,jobs))
    all_rows = [r for group in trials for r in group]
    dry=[r for r in all_rows if not r["sign"]]
    movements=[r for r in all_rows if r["sign"]]
    assert len(movements)==216 and len(dry)==54 and len(archived)==60
    assert sum(r["historical"] for r in dry+movements[::2])==60
    save(out/"reversals/nearby.csv",movements)
    save(out/"reversals/nearby-control.csv",dry)
    changed=[r for group in frames for r in group]
    if changed:
        save(out/"reversals/nearby-frames.csv",changed)
    results=[]
    for name in names:
        for guide in ("control","spectrum"):
            for historical in (1,0):
                group=[r for r in movements if (r["id"],r["guide"],r["historical"])==(name,guide,historical)]
                q=dict(id=name,guide=guide,historical=historical,trials=len(group),changed=sum(r["changed"]>0 for r in group),
                       frames=sum(r["changed"] for r in group))
                for k in group[0]:
                    if k.endswith(("_dev6","_dev7")) and not k.startswith("ms_"):
                        q[k]=sum(r[k] for r in group if r[k]!="")
                q.update(later=sum(r["ms_dev7"]>r["ms_dev6"] for r in group if r["ms_dev6"]!="" and r["ms_dev7"]!=""),
                         earlier=sum(r["ms_dev7"]<r["ms_dev6"] for r in group if r["ms_dev6"]!="" and r["ms_dev7"]!=""))
                results.append(q)
    save(out/"reversals/nearby-summary.csv",results)

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
