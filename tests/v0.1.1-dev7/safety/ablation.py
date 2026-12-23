"""Replay the initially affected reversals with and without the half-window requirement."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from changed import c, read, save, player, replay, V


def preliminary(app, core, folder):
    cpp=app/"app/src/main/cpp"
    original=(cpp/"mono/settling.cpp").read_text()
    begin=original.index("        // Accept the plateau only if the latest half-width fit agrees.")
    end=original.index("        if (recent) {",begin)
    replacement="""        // Prefer a verified ramp ending at a stable frequency.
        if (std::abs(lag) > 4.0 && followPlateau(pitch, guide, gate)) return true;
"""
    code=original[:begin]+replacement+original[end:]
    assert hashlib.sha256(code.encode()).hexdigest()=="e224d1f72aa9cafa841f94cd1267ea945b8f00f51222a992cd2d866347f2ec60"
    source=folder/"settling.cpp"
    source.write_text(code)
    obj=folder/"core_29.o"
    archive=folder/"core.a"
    shutil.copyfile(core,archive)
    subprocess.run([os.getenv("CXX","g++"),"-std=c++17","-O3","-Wall","-Wextra","-Werror",
                    "-I"+str(cpp),"-c",source,"-o",obj],check=True)
    subprocess.run(["ar","rcs",archive,obj],check=True)
    # A complete preliminary run used this same core.
    assert hashlib.sha256(archive.read_bytes()).hexdigest()=="aec1569c07b6463912078de16aad48ede66f1bd837edd9af4bfc7dcfc47ba1ee"
    return archive


def main(old, new, audio, work, out):
    catalog={r["id"]:r for r in read(audio/"catalog.csv")}
    selection=read(Path(__file__).with_name("selection.csv"))
    assert len(selection)==6
    events=[]
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        drivers={}
        for tag in ("dev6","initial","dev7"):
            folder=tmp/tag
            folder.mkdir()
            if tag=="initial":
                core=preliminary(new,work/"dev7/native/core.a",folder)
            else:
                core=work/tag/"native/core.a"
            drivers[tag]=player(old if tag=="dev6" else new,core,folder)
        for row in selection:
            panel="" if row["set"]=="base" else row["set"]
            name=row["id"]
            z=next(r for r in read(V/panel/"plan.csv") if r["id"]==name)
            z["rate"]=int(z["rate"])
            waves,lead,_,_=c.render(z,catalog[name],audio)
            nominal=440*np.exp2((int(z["midi"])-69)/12)
            assert float(z["off"])==0 and float(z["ref"])==440
            path,sign=row["path"],int(row["sign"])
            pad=int(row["pad"])
            payload=bytes(4*pad)+waves[path,sign][0].tobytes()
            assert hashlib.sha256(payload).hexdigest()==row["pcm"]
            audio_path=tmp/"input"
            audio_path.write_bytes(payload)
            data={}
            for tag,exe in drivers.items():
                digest,record=replay(exe,z,row,"direct",audio_path)
                if tag=="dev7":
                    row[tag]=digest
                else:
                    assert row[tag]==digest
                data[tag]=record
            a,b,d=data.values()
            assert any(a[:,2]!=b[:,2])
            for candidate in (b,d):
                np.testing.assert_array_equal(a[:,[0,1,3,4,5]],candidate[:,[0,1,3,4,5]])
            t=(a[:,0]-pad)/z["rate"]-lead
            if sign:
                with np.load(work/"dev7/reversals/old"/panel/(name+".npz")) as ref:
                    prefix=row["mode"]+"_"+row["align"]
                    observed=ref[prefix+"_"+path+"_"+str(sign)]
                    dry=ref[prefix+"_control_0"]
                    fixed=np.interp(observed[3],dry[0],np.where(abs(dry[1])<=50,dry[1],np.nan),left=np.nan,right=np.nan)
                    np.testing.assert_array_equal(t,observed[0])
            for j in np.flatnonzero((a[:,2]!=b[:,2])|(a[:,2]!=d[:,2])):
                assert a[j,1]==1
                record=dict(id=name,mode=row["mode"],align=row["align"],sign=sign,frame=int(j),
                            from_start_ms=round(t[j]*1000,5),from_stop_ms="",fixed_guide="",spectrum_guide="")
                if sign:
                    record.update(from_stop_ms=round((t[j]-.8)*1000,5),fixed_guide=fixed[j]+observed[2,j],
                                  spectrum_guide=observed[4,j]+observed[2,j])
                for tag,x in data.items():
                    v=1200*np.log2(x[j,2]/nominal)
                    record[tag]=v
                    record[tag+"_error"]=abs(v-record["fixed_guide"]) if sign else ""
                events.append(record)
    save(out/"reversals/half-window.csv",events)
    save(out/"reversals/half-window-streams.csv",selection)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
