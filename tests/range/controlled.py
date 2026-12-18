"""Known-F0 reference, semitone, cent and target-lock controls."""
from run import *
from prepare import note

SHIFTS=sorted(set([0]+[x*s for x in (1,2,3,5,10,15,20,30,40,45,48,49,50,51,52,75,100,150,200) for s in (1,-1)]))
REFERENCES=[390,392,400,415,430,432,440,442,444,460,466,480,490]

def synth(sr,f):
    t=np.arange(sr//2)/sr
    y=sum(np.sin(2*np.pi*f*i*t+0.13*i)/i for i in range(1,8) if f*i<sr*.42)
    y*=.14*np.minimum(1,t/.008)*np.exp(-1.6*t)
    return np.pad(y,(sr//2,0)).astype('=f4')

def control(group,exe):
    jobs=[];lines=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,p in enumerate(group):
            key=p['midi'];sr=p['rate'];label=p['a4']*2**((key-69)/12)
            aim=label*2**(p['shift']/1200)
            path=Path(tmp)/str(i);synth(sr,aim).tofile(path)
            c=dict(note=note(key),midi=key,instrument='ExactHarmonics',dynamic='fixed')
            for lock in [0,1]:
                for m,mode in enumerate(('standard','strong')):
                    lines.append(f"{m} {sr} {p['a4']} {label if lock else 0}\t{path}\n")
                    jobs.append((c,dict(p,case=p['case']+'_'+str(lock),lock=lock),mode))
        out=subprocess.run([exe],input=''.join(lines),text=True,check=True,stdout=subprocess.PIPE)
        blocks=out.stdout.rstrip().split('\n\n')
        if len(blocks)!=len(jobs):raise ValueError('Driver length mismatch')
        result=[]
        for (c,p,mode),block in zip(jobs,blocks):
            ratio=1200*math.log2(p['a4']/440)+p['shift']
            row,details=score(c,p,mode,p['rate']//2,ratio,1,csv.DictReader(io.StringIO(block)))
            tc=[float(t) for ms,mark,h,t in details if ms>=200 and mark!='-']
            offsets=[1200*math.log2(float(h)/row['aim_hz']) for ms,mark,h,t in details if ms>=200 and mark!='-']
            row['target_flips']=sum(not math.isclose(i,j) for i,j in zip(tc,tc[1:]))
            row['target_exact_late']=int(row['late_frames']==(row['late_original'] if p['lock'] else row['late_nearest']))
            row['abs_med_c']=round(abs(float(np.median(offsets))),5) if offsets else ''
            result.append((row,details))
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',type=Path,default=DEV/'build/range')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    a=p.parse_args()
    jobs=[]
    for key in (28,45,69,84,96):
        for a4,shift in [(440,x) for x in SHIFTS]+[(x,0) for x in REFERENCES if x!=440]:
            k=f'control_{key}_{a4}_{shift}'
            jobs.append(dict(case=k,suite='control',id=k,midi=key,shift=shift,a4=a4,rate=48000,level_db=0,delay_ms=0))
    a.out.mkdir(exist_ok=True,parents=True)
    exe=a.build.resolve()/'jobs'
    rows=[]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool,gzip.open(a.out/'frames.csv.gz','wt',newline='') as f:
        w=csv.writer(f);w.writerow(['case','mode','ms','status','hz','target_hz'])
        for group in pool.map(lambda g:control(g,exe),[jobs[i:i+4] for i in range(0,len(jobs),4)]):
            for row,details in group:
                rows.append(row)
                w.writerows([row['case'],row['mode'],*x] for x in details)
    write(a.out/'trials.csv',rows)
    print(len(rows),'synthetic controls')

if __name__=='__main__':main()
