"""Check the fixtures offline and compare like-for-like native outputs."""
import argparse
from pathlib import Path
import csv
import json
from collections import defaultdict
import numpy as np
from replay import KEYS, PAD, ratio, read, save, sha
import gzip

def audit_pcm(work, spec):
    # Independent spectral check over the scheduled post-onset second.
    # Search in cents around the rendered guide rather than trusting a
    # nominal filename. Report ambiguity instead of editing the pitch label.
    raw=np.fromfile(work/spec['file'], '<f4').astype(float)
    assert sha(work/spec['file'])==spec['pcm_sha256']
    sr=int(spec['sr'])
    f=float(spec['aim'])
    t=raw[round(sr*PAD):]
    window=np.hanning(len(t))
    n=8*65536
    bins=np.abs(np.fft.rfft(t*window,n))[:round(2300*n/sr)]
    bins/=max(1e-12,bins.max())
    c=np.arange(-200,201)
    freqs=np.arange(len(bins))*sr/n
    orders=np.arange(1,21)
    amp=np.interp(f*ratio(c[:,None])*orders[None,:],freqs,bins)
    comb=np.sum(np.sqrt(amp/orders),axis=1)
    best=int(np.argmax(comb))
    delta=int(c[best])
    def band(j):
        b=bins[(freqs>(j-.3)*f)&(freqs<(j+.3)*f)]
        return round(20*np.log10(max(1e-10,b.max())),3)
    good_peaks=0
    for k in orders:
        l,r=np.searchsorted(freqs, f*k*np.array([ratio(-50),ratio(50)]))
        ii=np.argmax(bins[l:r])+l
        if bins[ii]>=.03 and bins[ii]>=bins[ii-1] and bins[ii]>=bins[ii+1]:
            good_peaks+=1
    return dict(file=spec['file'],id=spec['id'],panel=spec['panel'],shape=spec['shape'],
                family=spec['family'],ref=spec['ref'],rate=spec['sr'],midi=spec['midi'],
                guide_hz=spec['aim'],comb_delta_c=delta,peaks=good_peaks,
                supported=int(abs(delta)<=50 and good_peaks>=2),
                rel1_db=band(1),rel2_db=band(2),rel3_db=band(3),
                clip_rms_db=round(20*np.log10(max(1e-9,np.sqrt(np.mean(t*t)))),3))

def groups(r,aud):
    panel,kind=r['panel'],r['shape']
    route=r['route']
    yield panel
    if panel=='boundary':
        key='C0' if r['midi']=='12' else 'C8'
        outward=(float(r['cents'])*(-1 if key=='C0' else 1))>56
        allowed=route!='auto' or not outward
        yield f"{panel}/{'allowed' if allowed else 'outside'}"
        yield f"{panel}/{key}/{'allowed' if allowed else 'outside'}/{route}/{kind}"
    else:
        yield panel+'/guide_'+('supported' if aud['supported'] else 'review')
        if panel=='varispeed':
            yield panel+'/shape/'+kind
            yield panel+'/key/'+KEYS[int(r['midi'])-12]
            yield panel+'/family/'+r['family']
            yield panel+'/voice/'+r['id']
            yield panel+'/reference/'+r['ref']
            if r['midi']=='12':
                yield panel+'/C0/'+kind

def metrics(rows):
    info=dict(n=len(rows))
    for key in ('hit500','hit1000','blank_only','off3','octave3','blank_n','near_n','off_n'):
        info[key]=sum(int(r[key])for r in rows)
    delays=[float(r['third_ms']) for r in rows if r['third_ms']]
    info['median_third_ms']=round(float(np.median(delays)),3) if delays else ''
    info['sustained_after_acquisition']=sum(int('+++' in r['track'] and 'OOO' in r['track'].split('+++',1)[1]) for r in rows)
    return info

def paired(x,y):
    row=dict(changed=sum(a['output_sha256']!=b['output_sha256'] for a,b in zip(x,y)))
    for key in ['hit500','hit1000','blank_only','off3','octave3']:
        row[key+'_added']=sum(int(b[key])>int(a[key])for a,b in zip(x,y))
        row[key+'_lost']=sum(int(b[key])<int(a[key])for a,b in zip(x,y))
    delta=np.array([float(b['third_ms'])-float(a['third_ms']) for a,b in zip(x,y) if a['third_ms'] and b['third_ms']])
    row.update(common=len(delta),earlier=sum(delta<0),later=sum(delta>0))
    return row

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('work','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--version',choices=['v015','v016','fixtures'],required=True)
    a=p.parse_args()
    regular=[q for q in read(a.work/'fixtures.csv') if q['panel']!='boundary']
    if a.version=='fixtures':
        rows=[audit_pcm(a.work,q) for q in regular]
        save(a.out/'spectral.csv',rows)
        return
    aud={q['file']:q for q in read(a.out/'spectral.csv')}
    for spec in aud.values():spec['supported']=int(spec['supported'])
    assert len(aud)==len(regular)==420
    x=read(a.out/'v015.csv')
    y=read(a.out/(a.version+'.csv'))
    assert len(x)==len(y)==2280
    index=defaultdict(list)
    changed=[]
    for i,(r,s)in enumerate(zip(x,y)):
        assert all(r[k]==s[k] for k in ['profile','pcm_sha256','ref','sr','route','label','aim','id','panel','shape'])
        if r['output_sha256']!=s['output_sha256']:
            changed.append(dict(file=r['file'],panel=r['panel'],profile=r['profile'],id=r['id'],
                 ref=r['ref'],shape=r['shape'],midi=r['midi'],route=r['route'],
                 prior=r['track'],candidate=s['track'],hit500_15=r['hit500'],hit500_16=s['hit500']))
        for group in groups(r,aud.get(r['file'])):index[group,r['profile']].append(i)
    summarized=[]
    for (group,profile),idx in sorted(index.items()):
        old=[x[i] for i in idx]
        new=[y[i] for i in idx]
        data=dict(group=group,profile=profile)
        data.update(metrics(new))
        if a.version=='v016':
            data.update(paired(old,new))
        summarized.append(data)
    save(a.out/f'summary-{a.version}.csv',summarized)
    if a.version=='v016':
        for version in ('v015','v016'):
            with gzip.open(a.out/f'contracts-{version}.csv.gz','rt') as f:
                rows=list(csv.DictReader(f))
                assert len(rows)==8282 and all(r['expected_exit']==r['observed_exit'] for r in rows)
        (a.out/'changed.json').write_text(json.dumps(changed,indent=2)+'\n')
        print(len(changed),'changed traces')
    for row in summarized:
        if row['group'] in ['varispeed','fixed_time','boundary/allowed','boundary/outside']:
            print(row['group'],row['profile'],row['n'],row['hit500'],row['hit1000'],row['octave3'],row['blank_only'])
if __name__=='__main__':main()
