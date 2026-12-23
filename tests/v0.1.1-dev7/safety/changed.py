"""Recapture every changed reversal with both native drivers.

Verify the full stream hashes, including any changed dry controls. Inspect
errors on common callback positions under the historical and spectral guides.
"""
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

D = Path(__file__).resolve().parents[3]
V = D / "validation/v0.1.1-dev2/reversals"
G = D / "tests/v0.1.1-dev2/reversals"
sys.path.insert(0, str(G))
import capture as c

read = c.read
save = c.save

def player(app, core, folder):
    exe = folder / "player"
    subprocess.run(["g++","-O3","-std=c++17","-Wall","-Wextra","-Werror",
                    "-I"+str(app/"app/src/main/cpp"), G/"jobs.cpp", core, "-pthread","-o",exe],check=True)
    return exe

def replay(exe, plan, stream, stage, path):
    job = f"{plan['rate']} {plan['ref']} {stream['mode']} {stage}\t{path}\n"
    raw = subprocess.check_output([exe],input=job.encode()).strip()
    return hashlib.sha256(raw).hexdigest(), np.loadtxt(io.BytesIO(raw),delimiter=",",skiprows=1)


def main(old, new, audio, work, out):
    changes = out / "reversals/streams.csv"
    if not changes.exists():
        return
    rows = read(changes)
    catalog = {row["id"]: row for row in read(audio / "catalog.csv")}
    events=[]
    totals = {}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        for tag in ("dev6","dev7"):
            (p/tag).mkdir()
        exes = {tag:player(app,work/tag/"native/core.a",p/tag) for tag,app in [("dev6",old),("dev7",new)]}
        for panel in sorted({r["set"] for r in rows}):
            suffix = "" if panel=="base" else panel
            plan = {r["id"]:r for r in read(V/suffix/"plan.csv")}
            for name in sorted({r["id"] for r in rows if r["set"]==panel}):
                z = plan[name]
                for k in ("rate","midi","align","full"):
                    z[k]=int(z[k])
                for k in ("ref","off","notch","size"):
                    z[k]=float(z[k])
                stage="direct" if z["split"]=="diagnostic" or z.get("transfer") else "mic"
                signals,lead,_,_=c.render(z,catalog[name],audio)
                pitch = z["ref"]*np.exp2((z["midi"]-69)/12+z["off"]/1200)
                with np.load(work/"dev7/reversals/old"/suffix/(name+".npz")) as ref:
                    for r in rows:
                        if r["set"]!=panel or r["id"]!=name:
                            continue
                        path=r["path"]
                        sign=int(r["sign"])
                        pad=int(r["pad"])
                        pcm,tx,move,clock=signals[path,sign]
                        payload = bytes(pad*4)+pcm.tobytes()
                        assert hashlib.sha256(payload).hexdigest()==r["pcm"]
                        file=p/"wave"
                        file.write_bytes(payload)
                        values={}
                        for tag,exe in exes.items():
                            digest,a=replay(exe,z,r,stage,file)
                            assert digest==r[tag]
                            values[tag]=a
                        a,b=values.values()
                        np.testing.assert_array_equal(a[:,[0,1,3,4,5]],b[:,[0,1,3,4,5]])
                        change=np.flatnonzero(a[:,2]!=b[:,2])
                        assert len(change) and (a[change,1]==1).all()
                        x=(a[:,0]-pad)/z["rate"]-lead
                        base="_".join(r[k] for k in ("mode","align"))
                        key=base+"_"+path+"_"+r["sign"]
                        q=ref[key]
                        np.testing.assert_array_equal(x,q[0])
                        if sign:
                            dry=ref[base+("_notch_0" if path=="dip" else "_control_0")]
                            u=np.interp(q[3],dry[0],np.where(abs(dry[1])<=50,dry[1],np.nan),left=np.nan,right=np.nan)
                            stop=c.CURVES[path][0][-1]
                        for j in change:
                            prev,now=map(lambda v:1200*np.log2(v[j,2]/pitch), (a,b))
                            record=dict(panel=panel,id=name,mode=r["mode"],path=path,sign=sign,
                                        align=r["align"],frame=int(j),from_start_ms=round(x[j]*1e3,5),
                                        from_stop_ms="",move="",fixed_guide="",spectral_guide="",dev6=prev,dev7=now)
                            if sign:
                                t=x[j]-stop
                                record.update(from_stop_ms=round(t*1e3,5),move=q[2,j])
                                for tag,g in (("fixed",u),("spectral",q[4])):
                                    if not np.isfinite(g[j]) or abs(g[j])>50:
                                        continue
                                    guide=g[j]+q[2,j]
                                    record[tag+"_guide"]=guide
                                    if max(abs(prev-q[2,j]),abs(now-q[2,j]))>50:
                                        continue
                                    span="before" if t<0 else "0-50" if t<.05 else "50-100" if t<.1 else "100-250" if t<.25 else "250+"
                                    totals.setdefault((tag,span),[]).append((abs(prev-guide),abs(now-guide)))
                            events.append(record)
    save(out/"reversals/frames.csv",events)
    stats=[]
    for (tag,span),errors in sorted(totals.items()):
        a,b=np.array(errors).T
        row=dict(guide=tag,window_ms=span,n=len(a),over5_dev6=sum(a>5),over5_dev7=sum(b>5),
                 added5=sum((a<=5)&(b>5)),removed5=sum((a>5)&(b<=5)),closer=sum(b<a),
                 farther=sum(b>a),mae_dev6=a.mean(),mae_dev7=b.mean())
        print(row)
        stats.append(row)
    if stats:
        save(out/"reversals/response.csv",stats)

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
