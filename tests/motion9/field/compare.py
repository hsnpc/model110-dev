"""Compare two continuous field replays against the same acoustic spot checks.

The recorded screen is a third reference stream, never a candidate replay.
A field anchor estimates pitch from the mixture and can be ambiguous. Labels
here are diagnostic and do not imply an exhaustive count or a physical cause.
"""
import argparse
import csv
from pathlib import Path
import numpy as np

def table(p):
    with p.open() as f:return list(csv.DictReader(f))

def save(p, rows):
    if not rows:return
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def rounded(value,ndigits=3):
    return round(float(value),ndigits) if np.isfinite(value) else ''

def cent(h,r):
    return 1200*np.log2(np.where(h>0,h,np.nan)/r)

def med(x):
    a=np.asarray(x);a=a[np.isfinite(a)]
    return np.median(a) if len(a) else np.nan

def q(x,p):
    a=np.asarray(x);a=a[np.isfinite(a)]
    return np.percentile(a,p) if len(a) else np.nan

def span(x):
    return q(x,100)-q(x,0)

def crossing(t,h,a,b,f,d,tol=None):
    ok=(t>=a)&(t<=b)&(h>0)&((h-f)*d>=0)
    if tol is not None:ok&=(abs(h-f)<=tol)
    hits=np.flatnonzero(ok[2:]&ok[1:-1]&ok[:-2])
    return float(t[hits[0]]) if len(hits) else np.nan

class Stream:
    def __init__(self,base,clip,mode,offset):
        self.clip=clip
        self.mode=mode
        if mode=='ui':
            data=np.loadtxt(base/f'{clip}.csv',delimiter=',',skiprows=1,usecols=(0,1,2))
            self.t,self.target,self.hz=data.T
            self.bands=None
        else:
            data=np.loadtxt(base/f'{clip}-{mode}.csv',delimiter=',',skiprows=1)
            self.samples=data[:,0]
            self.t=self.samples/48000+offset
            self.hz=np.where(data[:,1]==1,data[:,2],0.)
            self.target=data[:,3]
            band_file=base/f'{clip}-{mode}-bands.csv'
            self.bands=np.loadtxt(band_file,delimiter=',',skiprows=1) if band_file.exists() else None
            if self.bands is not None:
                if not np.array_equal(self.bands[:,0],self.samples):raise ValueError(f'Sample mismatch {band_file}')
        if len(self.t)<2 or not np.all(np.diff(self.t)>0):raise ValueError(f'Bad sample order {base}/{clip}')
    def nearest(self,t):
        k=np.clip(np.searchsorted(self.t,t),1,len(self.t)-1)
        i=np.where(abs(self.t[k]-t)<abs(self.t[k-1]-t),k,k-1)
        return self.hz[i]
    def events(self,a,b,h):
        keep=(self.t>=a)&(self.t<b)
        t,y=self.t[keep],self.hz[keep]
        e=cent(y,h)
        ok=np.abs(e)<=50
        active=y>0
        hit=np.flatnonzero(ok[:-2]&ok[1:-1]&ok[2:])
        return dict(hit=int(bool(len(hit))),first_ms=rounded((t[hit[0]]-a)*1000,0) if len(hit) else '',
                    near=int(ok.sum()),mismatch=int((active&~ok).sum()),missing=int((~active).sum()),
                    median_hz=rounded(med(y[active]),2))
    def window(self,a,b):
        keep=(self.t>=a)&(self.t<=b)
        return self.t[keep],self.hz[keep]

def event_score(refdir,streams,offset):
    result=[]
    for n in (41,84,85):
        if n==85:refs=table(refdir/'piano/piano.csv')
        else:refs=[r for r in table(refdir/'harps/anchors.csv') if int(r['clip'])==n]
        for i,r in enumerate(refs):
            if r['confidence']!='high':continue
            a=float(r['onset_s'])+offset[n]
            nxt=float(refs[i+1]['onset_s'])+offset[n] if i+1<len(refs) else a+2
            b=min(a+(.50 if n==85 else .75),nxt+.10)
            f=float(r['hz'])
            row=dict(clip=n,section=r.get('section','plucks'),note=r.get('note',''),
                     onset_video_s=rounded(a,6),end_video_s=rounded(b,6),ref_hz=f)
            for (name,k),s in streams.items():
                if k!=n:continue
                row.update({f'{name}_{key}':val for key,val in s.events(a,b,f).items()})
            result.append(row)
    return result

def event_summary(events,names):
    groups=[(str(n),[r for r in events if r['clip']==n]) for n in (41,84,85)]
    groups += [(p,[r for r in events if r['section']==p and r['clip']==85]) for p in ('up','down','extra')]
    groups += [(k,[r for r in events if r['clip']==85 and a<=r['ref_hz']<b]) for k,a,b in
               [('piano below C2',0,64),('piano C2-B5',64,1020),('piano C6-E7',1020,2730),('piano F7-C8',2730,5000)]]
    out=[]
    for group,rows in groups:
        r={'group':group,'anchors':len(rows)}
        for name in names:
            r.update({f'{name}_{metric}':sum(x[f'{name}_{metric}'] for x in rows) for metric in ('hit','near','mismatch','missing')})
        if 'candidate' in names:
            r.update(gained=sum(x['candidate_hit']>x['baseline_hit'] for x in rows),
                     lost=sum(x['candidate_hit']<x['baseline_hit'] for x in rows))
        out.append(r)
    return out

def ramp_score(refdir,streams):
    rows=[]
    R=table(refdir/'tuning/ramps.csv')
    for r in R:
        if not r['coarse_hz']:continue
        rows.append(dict(clip=88,section=r['section'],time_s=float(r['video_s']),ref_hz=float(r['coarse_hz'])))
    for r in table(refdir/'guitars/tracks.csv'):
        if r['estimated_hz']:
            rows.append(dict(clip=int(r['clip']),section='guitar',time_s=float(r['time_s']),ref_hz=float(r['estimated_hz'])))
    conditions=table(refdir/'guitars/crossings.csv')
    for r in rows:
        t=r['time_s'];n=r['clip']
        if n in (86,87):
            z=[c for c in conditions if int(c['clip'])==n and float(c['start_s'])<=t<=float(c['end_s'])]
            r['section']=z[0]['event'] if z else 'other'
        for (name,k),s in streams.items():
            if k!=n:continue
            h=float(s.nearest(t));e=cent(h,r['ref_hz'])
            r[f'{name}_hz']=h
            r[f'{name}_err_c']=rounded(e)
    result=[]
    for n,section in sorted(set((r['clip'],r['section']) for r in rows)):
        subset=sorted([r for r in rows if r['clip']==n and r['section']==section],key=lambda r:r['time_s'])
        ref=np.array([r['ref_hz'] for r in subset])
        z=dict(clip=n,section=section,n_ref=len(subset),initial_ref_hz=ref[0])
        for (name,k),s in streams.items():
            if k!=n:continue
            h=np.array([r[f'{name}_hz'] for r in subset])
            err=cent(h,ref)
            # Use exactly the same independent first acoustic sample each time.
            # If the initial output is missing or on another note/partial
            # family, do not create a relative score from a later frame.
            rel_ref=cent(ref,ref[0])
            rel_hz=cent(h,h[0]) if h[0]>0 and abs(err[0])<=50 else np.full_like(ref,np.nan)
            rel=rel_hz-rel_ref
            z.update({f'{name}_valid_n':int(np.isfinite(err).sum()),f'{name}_within50_n':int((abs(err)<=50).sum()),
                      f'{name}_median_abs_c':rounded(med(abs(err))),
                      f'{name}_p95_abs_c':rounded(q(abs(err),95)),
                      f'{name}_initial_err_c':rounded(err[0]),
                      f'{name}_relative_valid_n':int(np.isfinite(rel).sum()),
                      f'{name}_relative_median_abs_c':rounded(med(abs(rel))),
                      f'{name}_relative_p95_abs_c':rounded(q(abs(rel),95)),
                      f'{name}_relative_end_error_c':rounded(rel[-1])})
            for row,val in zip(subset,rel):row[f'{name}_relative_err_c']=rounded(val)
        result.append(z)
    return rows,result

def guitar_score(refdir,streams):
    out=[]
    for r in table(refdir/'guitars/crossings.csv'):
        n=int(r['clip']); a,b,f=map(float,[r['start_s'],r['end_s'],r['threshold_hz']])
        d=int(r['direction']); ar=float(r['audio_120ms_s'])
        z={k:r[k] for k in ('clip','event','start_s','end_s','threshold_hz','direction','audio_100ms_s','audio_120ms_s','audio_160ms_s')}
        for (name,k),s in streams.items():
            if k==n:
                c=crossing(s.t,s.hz,a,b,f,d,.1*f)
                z[f'{name}_crossing_s']=rounded(c,4)
                z[f'{name}_delay_ms']=rounded(1000*(c-ar),0)
        out.append(z)
    return out

def fine_score(refdir,streams,offset):
    r=table(refdir/'tuning/fine.csv')
    t=np.asarray([float(x['video_s']) for x in r])
    audio=np.array([float(x['change_cents']) if x['change_cents'] else np.nan for x in r])
    plateaus=np.array([(185,185.5),(186.,186.8),(187.3,188.),(188.45,189.20)])+offset[88]
    ac=[med(audio[(t>=a-1e-5)&(t<=b+1e-5)]) for a,b in plateaus]
    rows=[]
    for (name,k),s in streams.items():
        if k!=88:continue
        base=med(s.hz[(s.t>=plateaus[0][0])&(s.t<=plateaus[0][1])&(s.hz>0)])
        c=cent(s.hz,base)
        for i,(a,b) in enumerate(plateaus):
            v=c[(s.t>=a)&(s.t<=b)]
            row=dict(stream=name,step=i,video_start_s=rounded(a,6),video_end_s=rounded(b,6),
                     acoustic_change_c=rounded(ac[i]),native_base_hz=rounded(base,6),
                     native_change_c=rounded(med(v)),abs_change_error_c=rounded(abs(med(v)-ac[i])),
                     p90_minus_p10_c=rounded(q(v,90)-q(v,10)),missing=int((~np.isfinite(v)).sum()),
                     acoustic_midpoint_s='',native_midpoint_s='',midpoint_delay_ms='')
            if i:
                p,b2=plateaus[i-1][1],a
                m=(ac[i-1]+ac[i])/2
                ia=np.flatnonzero((t>=p-.00001)&(t<=b2)&(audio>m))
                # Three output frames in the correct neighborhood, not an octave jump above threshold.
                h=base*2**(m/1200)
                good=(c>=m)&(c<=ac[i]+25)&(s.t>=p)&(s.t<=b)
                j=np.flatnonzero(good[2:]&good[1:-1]&good[:-2])
                at=t[ia[0]] if len(ia) else np.nan;et=s.t[j[0]] if len(j) else np.nan
                row.update(acoustic_midpoint_s=rounded(at,4),native_midpoint_s=rounded(et,4),
                           midpoint_delay_ms=rounded(1000*(et-at),0))
            rows.append(row)
    return rows

def valley_score(refdir,streams):
    r=table(refdir/'tuning/sustain.csv')
    a,b=170.56,173.86
    valley=[float(x['video_s']) for x in r if x['trough_prominence_573_db'] and a<float(x['video_s'])<b]
    rows=[]
    for (name,k),s in streams.items():
        if k!=88:continue
        keep=(s.t>=a)&(s.t<=b); t=s.t[keep]
        at_valley=np.any(abs(t[:,None]-np.array(valley)[None,:])<=.10,axis=1)
        tracks={'mono':s.hz}
        if s.bands is not None:
            for h in range(1,5):
                i=(h-1)*4+1
                tracks[f'h{h}']=np.where(s.bands[:,i]>0,s.bands[:,i+1]/h,0.)
        for band,h in tracks.items():
            f=h[keep]
            # Compare local trace to own robust center. A true physical beat or
            # unknown slow drift cannot be separated rigorously in this clip.
            pivot=med(f[f>0])
            e=cent(f,pivot)
            diff=np.diff(e)
            rows.append(dict(stream=name,band=band,start_s=a,end_s=b,center_hz=rounded(pivot,4),
                             active_n=int((f>0).sum()),missing=int((f<=0).sum()),max_excursion_c=rounded(q(abs(e),100)),
                             p90_minus_p10_c=rounded(q(e,90)-q(e,10)),max_adjacent_jump_c=rounded(q(abs(diff),100)),
                             valley_n=int(at_valley.sum()),valley_active_n=int((at_valley&(f>0)).sum()),
                             valley_peak_excursion_c=rounded(q(abs(e[at_valley]),100)),
                             other_peak_excursion_c=rounded(q(abs(e[~at_valley]),100))))
    return rows

def freeze_samples(streams):
    refs=[(88,33.5),(88,34.02),(88,34.31),(88,34.36),(88,34.60),
          (86,99.68),(86,100.00),(86,100.35),(86,100.40),
          (88,54.26),(88,55.06),(88,55.66),(88,56.26),(88,57.9),
          (87,99.0),(84,149.4),(84,150.9),(41,117.6)]
    out=[]
    for n,t in refs:
        row=dict(clip=n,time_s=t)
        for (name,k),s in streams.items():
            if k==n:row[f'{name}_hz']=rounded(s.nearest(t),3)
        out.append(row)
    return out

def runs(mask):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return [(int(a),int(b)) for a,b in zip(edges[::2],edges[1::2])]

def compare_continuity(streams, events):
    summary=[]; intervals=[]
    has_candidate=any(name=='candidate' for name,n in streams)
    for n in (41,84,85,86,87,88):
        old=streams['baseline',n]
        dt=med(np.diff(old.t))*1000
        ui=streams['ui',n].nearest(old.t)>0
        b=old.hz>0
        z=dict(clip=n,n_frames=len(b),baseline_active=int(b.sum()),
               baseline_ui_overlap_active=int((b&ui).sum()),ui_active_at_native_frame=int(ui.sum()))
        # Selected high-confidence windows only. Every native sample is
        # counted once, even where adjacent event windows overlap.
        covered=np.zeros(len(b),dtype=bool)
        correct=np.zeros(len(b),dtype=bool)
        for r in events:
            if r['clip']!=n:continue
            a,t,f=r['onset_video_s'],r['end_video_s'],r['ref_hz']
            keep=(old.t>=a)&(old.t<t)
            covered|=keep
            correct|=keep&(abs(cent(old.hz,f))<=50)
        z.update(anchor_frames=int(covered.sum()),baseline_correct_anchor_frames=int(correct.sum()))
        if has_candidate:
            new=streams['candidate',n]
            if not np.array_equal(old.samples,new.samples):raise ValueError(f'Native sample mismatch {n}')
            c=new.hz>0
            diff=cent(new.hz,np.where(b,old.hz,np.nan))
            correct_new=np.zeros(len(b),dtype=bool)
            for r in events:
                if r['clip']!=n:continue
                a,t,f=r['onset_video_s'],r['end_video_s'],r['ref_hz']
                correct_new|=(old.t>=a)&(old.t<t)&(abs(cent(new.hz,f))<=50)
            both=b&c
            lost=b&~c
            gained=c&~b
            lostruns=runs(lost)
            gainedruns=runs(gained)
            z.update(candidate_active=int(c.sum()),lost_active=int(lost.sum()),gained_active=int(gained.sum()),
                     lost_active_ui_overlap=int((lost&ui).sum()),gained_active_ui_overlap=int((gained&ui).sum()),
                     candidate_changed_ge50c=int((both&(abs(diff)>=50)).sum()),
                     candidate_changed_ge600c=int((both&(abs(diff)>=600)).sum()),
                     old_correct_anchor_untracked=int((correct&lost).sum()),
                     old_correct_anchor_replaced=int((correct&c&~correct_new).sum()),
                     candidate_correct_anchor_frames=int(correct_new.sum()),
                     gained_correct_anchor_frames=int((correct_new&~correct).sum()),
                     lost_active_runs_ge3=sum(e-a>=3 for a,e in lostruns),
                     longest_lost_run_ms=rounded(max((e-a for a,e in lostruns),default=0)*dt,1),
                     gained_active_runs_ge3=sum(e-a>=3 for a,e in gainedruns),
                     longest_gained_run_ms=rounded(max((e-a for a,e in gainedruns),default=0)*dt,1))
            for key,rr in [('lost',lostruns),('gained',gainedruns)]:
                for a,e in rr:
                    if e-a<3:continue
                    intervals.append(dict(clip=n,kind=key,start_s=rounded(old.t[a],4),end_s=rounded(old.t[e-1],4),
                                          n_frames=e-a,duration_ms=rounded((e-a)*dt,1),
                                          old_median_hz=rounded(med(old.hz[a:e][old.hz[a:e]>0]),3),
                                          candidate_median_hz=rounded(med(new.hz[a:e][new.hz[a:e]>0]),3),
                                          ui_active=int(ui[a:e].sum()),old_correct_anchor_frames=int(correct[a:e].sum())))
        summary.append(z)
    return summary,intervals

def score_all(args,mode):
    base=args.root/'replay/008'; offset={int(r['clip']):float(r['audio_start_s']) for r in table(args.root/'manifest.csv')}
    candidates={'baseline':base}
    if args.candidate:candidates['candidate']=args.candidate
    # The old screen is included as context for either suppression replay.
    streams={(name,clip):Stream(dir_,clip,mode,offset[clip])
             for name,dir_ in candidates.items() for clip in offset}
    streams.update({('ui',clip):Stream(args.root/'replay/ui',clip,'ui',offset[clip]) for clip in offset})
    ref=args.root/'reference'; out=args.out/mode;out.mkdir(parents=True,exist_ok=True)
    rows=event_score(ref,streams,offset)
    save(out/'events.csv',rows)
    save(out/'event-summary.csv',event_summary(rows,[*candidates,'ui']))
    continuity,intervals=compare_continuity(streams,rows)
    save(out/'continuity.csv',continuity)
    save(out/'active-change-runs.csv',intervals)
    rows,summary=ramp_score(ref,streams)
    save(out/'ramps.csv',rows); save(out/'ramp-summary.csv',summary)
    save(out/'guitar-crossings.csv',guitar_score(ref,streams))
    save(out/'fine-steps.csv',fine_score(ref,streams,offset))
    save(out/'beat-candidate.csv',valley_score(ref,streams))
    save(out/'spot-checks.csv',freeze_samples(streams))
    print(out,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True,help='v009/field validation folder')
    p.add_argument('--candidate',type=Path,help='Candidate replay directory. Omit for baseline report.')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--modes',choices=('standard','strong'),nargs='+',default=('standard','strong'))
    a=p.parse_args()
    for mode in a.modes:score_all(a,mode)
