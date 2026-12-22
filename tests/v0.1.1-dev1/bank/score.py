"""Independent bank scan. Wait for completed playback batches or read the final cache."""
import argparse,csv,gzip,math,re,hashlib,sys,time,os
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
HERE=Path(__file__).resolve().parent
DEV=HERE.parents[2]
sys.path.insert(0,str(DEV/'tests/release18'))
import bank18 as b
import rescreen
def load(p):
    with gzip.open(p,'rt') as f:return list(csv.DictReader(f))
def savegz(p,rows):
    with gzip.open(p,'wt',newline='',compresslevel=6) as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def digest(x):return hashlib.sha256(x).hexdigest()
def cents(hz,base):
    return 1200*math.log2(hz/base)
def zero(x):return round(float(x),4) if np.isfinite(x) else ''
def clock(p,rate,pad,avail,nominal):
    ns=[];hz=[]
    for line in p.splitlines()[1:]:
        s,on,h,*_=line.split(b',')
        j=int(s)-rate//2-pad
        if 0<=j<round(rate*avail/1000):
            assert (int(on)==1)==(float(h)>0)
            ns.append(j)
            hz.append(float(h))
    return np.array(ns)*1000/rate,np.array(hz)

def reference(ident,t,nominal,data):
    # Two local lengths, each centered on the reference tick. No zero-padding
    # outside the observed excerpt. Use the source waveform alone.
    def local(span):
        half=round(span*24)
        pos=round(48*t)
        if pos<half or pos+half>len(data) or 2*half*nominal<48000*7:return 0.,-120.
        y=data[pos-half:pos+half]
        if np.mean(y*y)<1e-7:return 0.,-120.
        size=1<<(len(y)*4-1).bit_length()
        mag=np.abs(np.fft.rfft((y-y.mean())*np.hanning(len(y)),size))
        l=math.floor(.95*nominal*size/48000);r=math.ceil(1.05*nominal*size/48000)
        i=l+np.argmax(mag[l:r+1])
        if i in (l,r) or mag[i]<max(mag[i-1],mag[i+1]):return 0.,-120.
        a,m,c=np.log(np.maximum(mag[i-1:i+2],1e-15))
        return (i+.5*(c-a)/max(2*m-a-c,1e-15))*48000/size,20*math.log10(max(mag[i]/mag.max(),1e-12))
    h1,d1=local(100)
    h2,d2=local(160)
    use=int(min(d1,d2)>-14 and abs(cents(h1,h2))<=5)
    return dict(id=ident,ms=t,short_hz=round(h1,7),long_hz=round(h2,7),short_db=round(d1,3),long_db=round(d2,3),
                eligible=use,guide=math.sqrt(h1*h2) if use else 0.)
def write_references(a):
    output=[]
    from report import wave
    for i,c in enumerate(b.catalog.values()):
        key=c['id']
        x=wave(key)
        f=440*2**((int(c['midi'])-69)/12)
        for t in range(150,1100,100):
            output.append(reference(key,t,f,x))
    savegz(a.out/'spectral.csv.gz',output)
    return {(r['id'],r['ms']):r['guide']for r in output if r['eligible']}
def summarize_precision(cells):
    rows=[]
    for (scope,name),values in cells.items():
        x=np.array(values)
        y=abs(x[np.isfinite(x)])
        g=y[y<50]
        rows.append(dict(axis=scope,value=name,eligible=len(x),blank=len(x)-len(y),
                wrong=len(y)-len(g),within1=sum(y<=1),within5=sum(y<=5),near=len(g),
                abs_p50=zero(np.median(g)) if len(g) else '',abs_p90=zero(np.percentile(g,90)) if len(g) else ''))
    return rows
def analyze(a):
    a.out.mkdir(exist_ok=True,parents=True)
    rescreen.start(a)
    from bank import mark
    from report import assess
    from line_check import candidates
    upstream={v['id']:v['sha256']for v in b.read(a.audio/'sources.csv')}
    assert len(upstream)==3247 and len(set(upstream.values()))==2577
    old=DEV/'validation/v018/bank'
    oldhash={b.key(r):r['sha256'] for r in load(old/'stream-hashes.csv.gz')}
    changes={b.key(r):r['after'] for r in b.read(old/'changed.csv')}
    release={(r['id'],r['mode']):r['after'] for r in b.read(DEV/'validation/v0.1.0/bank.csv')}
    assert len(oldhash)==69390 and len(release)==6494
    groups=defaultdict(list)
    for r in b.archived():groups[tuple(r[k] for k in ('panel','rate','route','mode'))].append(r)
    cache=a.work/'cache'/b.sha(a.build/'core.a')
    guides=write_references(a)
    print('Independent root estimates',len(guides),flush=True)
    data=[];risks=[];rises=[];precision=[];errors=defaultdict(list)
    for group,rs in groups.items():
        panel,rate,route,mode=group
        sr=int(rate)
        for i in range(0,len(rs),20):
            f=cache/('-'.join((*group,str(i)))+'.gz')
            until=time.monotonic()+a.wait
            while not f.is_file() and time.monotonic()<until:time.sleep(5)
            samples=gzip.decompress(f.read_bytes()).strip().split(b'\n\n')
            for row,block in zip(rs[i:i+20],samples,strict=True):
                k=b.key(row);ident=row['id'];c=b.catalog[ident];pad=int(row['pad'])
                f0=440*2**((int(c['midi'])-69)/12)
                clock_ms,hz=clock(block,sr,pad,float(c['available_ms']),f0)
                track=''.join(mark(x,int(c['midi'])) for x in hz)
                original=changes.get(k,b.whole(row))
                assert len(track)==len(original)
                initial=track[:len(row['early'])]
                late=track[len(initial):len(initial)+len(row['late'])]
                first=track.find('+++')
                published=(panel=='native' and sr==48000 and route=='mic' and mode!='prostrong')
                fingerprint=digest(block)
                z={name:row[name] for name in ('panel','id','rate','route','mode','pad')}
                d=dict(**z,family=c['family'],kind=c['kind'],instrument=c['instrument'],band=c['band'],note=c['note'],
                    source=c['source'],review=c['review'],upstream=upstream[ident],sha=fingerprint,
                    release_check=int(track==release[ident,mode]) if published else '',
                    stream_changed=int(fingerprint!=oldhash[k]),labels_changed=int(track!=original),
                    first_ms=zero(clock_ms[first+2]) if first>=0 else '',early=initial,late=late,end=track[len(initial)+len(late):])
                data.append(d)
                if panel!='native':continue
                rises.extend(rescreen.runs(row,clock_ms,track,hz,c))
                for m in re.finditer('-{3,}',track):
                    start=max(m.start(),len(initial));end=m.end()
                    if end-start<3 or '+++' not in track[:m.start()]:continue
                    left=round(clock_ms[start],4)
                    right=round(min(float(c['available_ms']),clock_ms[-1]+clock_ms[1]-clock_ms[0] if end==len(track) else clock_ms[end]),4)
                    p=assess(ident,left,right);q=candidates(ident,left,right)
                    risks.append(dict(**z,family=c['family'],note=c['note'],review=c['review'],start=left,stop=right,
                        frames=end-start,following=int(track[max(0,m.start()-3):m.start()]=='+++'),
                        returned=int('+++' in track[end:]),reason=p['evidence'],corr=p['corr'],level=p['db_mid'],
                        drop=p['drop_db'],lines=p['lines'],spectral=q['spectral'],supported=int(p['evidence']=='falling' and p['supported'] and q['spectral'])))
                for t in range(150,1100,100):
                    guide=guides.get((ident,t))
                    if not guide:continue
                    j=int(np.argmin(abs(clock_ms-t)))
                    assert abs(clock_ms[j]-t)<12.1
                    e=cents(hz[j],guide) if hz[j] else np.nan
                    precision.append(dict(id=ident,rate=sr,route=route,mode=mode,tick=t,ms=zero(clock_ms[j]),hz=round(hz[j],7),error=zero(e)))
                    for axis,value in [('total','all'),('family',c['family']),('band',c['band']),('route',route),('mode',mode),
                                       ('time',str(t)),('label','flagged' if c['review'] else 'screened')]:
                        errors[axis,value].append(e)
        print(*group,len(data),flush=True)
        if a.smoke:break
        if panel=='native' and len(data)==32470:
            savegz(a.out/'native.csv.gz',data)
            savegz(a.out/'errors.csv.gz',precision)
            b.save(a.out/'error-summary.csv',summarize_precision(errors))
            b.save(a.out/'late-upper.csv',rises)
            b.save(a.out/'late-blanks.csv',risks)
    if not a.smoke:
        assert len(data)==69390
        (a.out/'native.csv.gz').unlink()
    savegz(a.out/'runs.csv.gz',data)
    if a.smoke:
        b.save(a.out/'late-blanks.csv',risks)
        b.save(a.out/'late-upper.csv',rises)
        b.save(a.out/'error-summary.csv',summarize_precision(errors))
    return data

def group_table(rows):
    cells=defaultdict(list)
    for r in rows:
        s=b.whole(r)
        for part in ['all',r['panel']]:
            cells[part,'total','all'].append((r,s))
            for label in ('family','band','mode','route','rate','source'):
                cells[part,label,r[label]].append((r,s))
            if part=='native':
                cells[part,'instrument',r['instrument']].append((r,s))
                cells[part,'kind',r['kind']].append((r,s))
                cells[part,'chain','-'.join((r['rate'],r['route'],r['mode']))].append((r,s))
                cells[part,'review','flagged' if r['review'] else 'screened'].append((r,s))
                for name,seq in [('attack',r['early']),('late',r['late'])]:
                    if name=='late' and (r['review'] or float(b.catalog[r['id']]['available_ms'])<1000):continue
                    for axis,key in [('total','all'),('family',r['family']),('band',r['band'])]:
                        cells[name,axis,key].append((r,seq))
    out=[]
    for (part,axis,label),g in cells.items():
        m=Counter()
        for r,s in g:
            m.update(b.tally(s))
        times=[float(r['first_ms']) for r,s in g if r['first_ms']!='' and '+++' in s and part!='late']
        out.append(dict(panel=part,axis=axis,value=label,clips=len({r['id'] for r,s in g}),
              upstream=len({r['upstream'] for r,s in g}),trials=len(g),frames=sum(len(s) for r,s in g),**m,
              pct_lock=zero(100*m['lock']/len(g)),p50_ms=zero(np.median(times)) if times else '',
              p90_ms=zero(np.percentile(times,90)) if times else ''))
    return out

def report(a,rows):
    sums=group_table(rows)
    b.save(a.out/'summary.csv',sums)
    summary=[r for r in sums if r['axis']=='total']
    if not a.smoke:
        assert {r['panel']:r['trials'] for r in summary}==dict(all=69390,native=32470,balanced=24760,offset=12160,attack=32470,late=29840)
        assert sum(r['frames'] for r in summary if r['panel']=='all')==3416735
    for r in summary:print(r,flush=True)
    gaps=b.read(a.out/'late-blanks.csv')
    high=b.read(a.out/'late-upper.csv')
    selected=[]
    for title,table in [('blank',gaps),('wrong',high),('upper',[r for r in high if int(r['order'])])]:
        for axis in ['total','family','stage']:
            for value in sorted({r['family']for r in table}) if axis=='family' else (['all']if axis=='total' else ['prior','initial']):
                g=[r for r in table if axis=='total' or (axis=='family' and r['family']==value) or
                   (axis=='stage' and ('initial' if r.get('stage')=='unestablished' else 'prior')==value)]
                count=lambda z:sum(int(r.get('frames') or r['late_count'])for r in z)
                yes=[r for r in g if int(r.get('supported',r.get('independent_checks')))]
                selected.append(dict(kind=title,axis=axis,value=value,runs=len(g),clips=len({r['id']for r in g}),
                    frames=count(g),order_frames=sum(int(r.get('matched_order_hops',0))for r in g),supported=len(yes),sources=len({r['id'] for r in yes}),supported_frames=count(yes),supported_order_frames=sum(int(r.get('matched_order_hops',0))for r in yes)))
    b.save(a.out/'decay.csv',selected)
    print('0.0.18 raw changes',sum(int(r['stream_changed']) for r in rows),'nominal changes',
          sum(int(r['labels_changed'])for r in rows),'0.1.0 original matches',sum(str(r['release_check'])=='1' for r in rows))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','build','out','app','audio'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--wait',type=int,default=0);p.add_argument('--smoke',action='store_true')
    p.add_argument('--report-only',action='store_true')
    a=p.parse_args()
    rows=load(a.out/'runs.csv.gz') if a.report_only else analyze(a)
    report(a,rows)
