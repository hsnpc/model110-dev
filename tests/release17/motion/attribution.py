"""Isolate the two shipping branches on each changed composite stream."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from review import BASE, read, save
import composite as c


def main():
    p=argparse.ArgumentParser(description=__doc__)
    labels=("v016","motion","decay","v017")
    for k in ("audio","out","current"):
        p.add_argument("--"+k,type=Path,required=True)
    for label in labels:
        p.add_argument("--"+label,nargs=2,type=Path,required=True,metavar=("APP","CORE"))
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    edits={}
    for x,y in zip(read(BASE/"composite-trials.csv"),read(a.current),strict=True):
        assert all(x[k]==y[k] for k in ("pcm_sha256","id","mode","path"))
        if x["stream_sha256"]!=y["stream_sha256"]:
            edits[y["id"],y["path"],y["mode"]]=(x,y)
    rows=[]
    frames=[]
    manifest={}
    with tempfile.TemporaryDirectory() as tmp:
        drivers={}
        for label in labels:
            folder=Path(tmp)/label
            folder.mkdir()
            app,archive=getattr(a,label)
            drivers[label]=c.driver(app,archive,folder)
            manifest[label]=dict(core=c.rec.digest(archive),probe=c.rec.digest(drivers[label]))
        for row,ref,off,sr,direction in c.choose(a.audio):
            if not any(key[0]==row["id"] for key in edits):
                continue
            nominal, clock, am, synth=c.render_source(a.audio,row,off,ref,sr)
            for path,start,stop,amp in (("fixed",.3,.3,0),("trough",.4,.6,3),("fast",.36,.44,18),
                                         ("slow",.22,.78,12),("late",.68,.8,5)):
                source,_=synth(np.interp(clock,[start,stop],[0,direction*amp]))
                digest=c.sha256(source.tobytes()).hexdigest()
                for mode in c.MODES:
                    key=(row["id"],path,mode)
                    if key not in edits:
                        continue
                    x,y=edits[key]
                    assert digest==x["pcm_sha256"]
                    fields=dict(id=key[0],path=path,mode=mode)
                    stamps,probes={},{}
                    for name,exe in drivers.items():
                        data=subprocess.check_output([exe,str(sr),str(ref),mode,"mic"],input=source.tobytes())
                        stamps[name]=c.sha256(data).hexdigest()
                        probes[name]=np.loadtxt(c.io.BytesIO(data),delimiter=",")
                    assert stamps["v016"]==x["stream_sha256"] and stamps["v017"]==y["stream_sha256"]
                    u,v=probes["v016"],probes["v017"]
                    np.testing.assert_array_equal(u[:,0],v[:,0])
                    changed=np.any(u!=v,axis=1)
                    rows.append(dict(**fields,pcm_sha256=digest,**stamps,
                                     motion_matches_v017=int(stamps["motion"]==stamps["v017"]),
                                     decay_matches_v016=int(stamps["decay"]==stamps["v016"]),
                                     changed_hops=sum(changed),mono_changed=sum(u[:,2]!=v[:,2]),
                                     ring_changes=np.sum(u[:,7::6]!=v[:,7::6]),
                                     phase_changes=np.sum(u[:,11::6]!=v[:,11::6])))
                    for i in np.flatnonzero(changed):
                        t=u[i,0]/sr-c.LEAD
                        detail=dict(**fields,time_s=round(t,6),guide_c=round(float(np.interp(t,
                                    [start,stop],[0,direction*amp])),6))
                        for tag,trace in (("v016",u),("v017",v)):
                            detail[tag+"_mono_c"]=c.num(1200*np.log2(trace[i,2]/nominal)) if trace[i,1] else ""
                            for order in range(1,5):
                                h=trace[i,order*6:order*6+6]
                                detail[f"{tag}_h{order}_c"]=c.num(1200*np.log2(h[1]/(order*nominal))) if h[0] else ""
                                detail[f"{tag}_h{order}_phase"]=c.num(h[5])
                        frames.append(detail)
    assert len(rows)==len(edits)
    save(a.out/"branch-streams.csv",rows)
    save(a.out/"branch-hops.csv",frames)
    (a.out/"branch-identity.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__=="__main__":
    main()
