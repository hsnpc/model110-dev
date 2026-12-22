"""Explain delayed arrivals and narrow losses on the random-phase confirmation panel."""
from pathlib import Path
import sys,os,subprocess,csv,io,tempfile
from confirm import sample, np, sha, save
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'observer'))
from observe import instrument

def review(path,tools):
    result=[]
    for row in csv.DictReader((path/'confirm.csv').open()):
        a,b=row['arrival_dev2'],row['arrival_dev3']
        reason=[]
        if a and b and float(a)<float(b):reason.append('later')
        if row['hold1_dev2']=='1' and row['hold1_dev3']=='0':reason.append('loss')
        if not b:reason.append('no_arrival')
        if row['hold5_dev3']=='0':reason.append('outside5')
        if not reason:continue
        i=int(row['seed'])
        pcm,t,truth,d=sample(i)
        assert sha(pcm)==row['pcm']
        for tag,exe in tools.items():
            p=subprocess.run([exe,str(d['sr']),str(d['ref']),row['mode'],'mic',str(d['hz'])],input=pcm,
                capture_output=True,check=True)
            assert sha(p.stdout)==row['stream_'+tag]
            data=np.loadtxt(io.BytesIO(p.stdout),delimiter=',')
            obs={int(v[0]):v for v in csv.reader(p.stderr.decode().splitlines())}
            for k,frame in enumerate(data):
                ms=1000*(frame[0]/d['sr']-d['stop'])
                if not -150<=ms<600:continue
                z=obs.get(k)
                cents=lambda f:1200*np.log2(float(f)/d['hz']) if float(f)>0 else ''
                result.append(dict(seed=i,mode=row['mode'],issue='+'.join(reason),engine=tag,frame=k,after_ms=ms,
                    guide_c=np.interp(frame[0]/d['sr'],t,truth),published_c=cents(frame[5]),
                    target=cents(frame[7]),underlying_c=cents(z[3])if z else '',candidate_c=cents(z[1])if z else '',
                    pending=z[5]if z else '',action=z[6]if z else '',reason=z[7]if z else ''))
    save(path/'confirm-review.csv',result)
    print('Captured',len(result),'observations, every stream digest verified.')

if __name__=='__main__':
    with tempfile.TemporaryDirectory()as tmp:
        tools={tag:instrument(Path(os.environ[env+'_APP'])/'app/src/main/cpp',
                 Path(os.environ[env+'_CORE']),Path(tmp)/tag) for tag,env in [('dev2','BASE'),('dev3','FINAL')]}
        review(Path(sys.argv[1]),tools)
