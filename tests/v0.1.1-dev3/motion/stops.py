"""Disentangle movement, reference coverage and settling at exact native callback times."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import io
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import firwin

from preview import (ROOT, DEV1, FROZEN, s, read, settle, as_series, trajectory, mapped_control)
from score import save


def compressed(file, rows):
    buf = io.StringIO()
    out = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
    file.write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))


def value(x):
    return round(float(x),8) if np.isfinite(x) else ''


def median(v):
    return value(np.median(v)) if len(v) else ''


def triple(mask):
    starts = s.three(mask)
    return starts[0] if len(starts) else len(mask)


def diagnostic(t, tstop, window, arrival, err, matched, amp):
    tol = min(1,abs(amp)*.25)
    signed = np.sign(amp)*err
    valid = matched & window
    inside = matched & (abs(err)<=tol)
    hit = inside[window]
    arrived = triple(arrival & inside)
    after = arrival & (np.arange(len(t))>arrived)
    usable = after & matched
    low = usable & (signed< -tol)
    high = usable & (signed>tol)
    miss = usable & ~inside
    hop_ms = float(np.median(np.diff(t))*1e3)
    suffix = int(np.cumprod(hit[::-1]).sum())
    stamp = lambda k: value(1000*(t[k]-tstop)) if k<len(t) else ''
    first = np.flatnonzero(window)[-suffix] if suffix>=3 else len(t)
    last = first+2 if suffix>=3 else len(t)
    signed_peak = lambda v: value(max(0.,max(v))) if len(v) else ''
    def run(x):
        return int(triple(x)<len(t))
    return dict(
        arrived=int(arrived<len(t)),arrival_ms=stamp(arrived),terminal3=int(suffix>=3),
        suffix_start_ms=stamp(first),suffix_confirm_ms=stamp(last),suffix_n=suffix,
        hold=int(10*sum(hit)>=9*len(hit) and all(hit[-3:])),
        hold1=int(10*sum(valid&(abs(err)<=1))>=9*len(hit) and all((valid&(abs(err)<=1))[window][-3:])),
        hold5=int(10*sum(valid&(abs(err)<=5))>=9*len(hit) and all((valid&(abs(err)<=5))[window][-3:])),
        valid=sum(valid),inside=sum(hit),outside=sum(valid&~inside),
        outside_ms=value(hop_ms*sum(valid&~inside)),peak_over_c=signed_peak(signed[valid]),
        peak_under_c=signed_peak(-signed[valid]),absolute_c=value(abs(err[valid]).sum()),
        over5=sum(valid&(abs(err)>5)),eligible_after=run(usable),n_after=sum(after),
        unavailable_after=sum(after&~matched),outside_after=sum(miss),
        outside_after_ms=value(hop_ms*sum(miss)),lost_including_gaps=run(after&~inside),
        departed=run(miss),departed_behind=run(low),departed_ahead=run(high),
        departure_ms=stamp(triple(miss)),behind_after_c=signed_peak(-signed[usable]),
        ahead_after_c=signed_peak(signed[usable]))


def score(labels,t,stop,window,arrival,move,ref,spectral,offset,streams,reports,actions,extras):
    long = labels['panel'] in ('long','generated')
    travel = not long
    output = []
    near = (lambda f: abs(f-offset)<50) if travel else (lambda f: abs(f-offset)<=50)
    guide = near(ref)
    source = near(spectral)
    amp = labels['amount']
    def diff(y,reference):
        # Preserve the arithmetic order used by the corresponding historic driver.
        return y-reference-move if travel else y-(reference+move)
    x,y = streams
    common = near(x-move)&near(y-move)
    exact = common&guide&window
    alt = common&source&window
    both = exact & alt
    tag = (labels['id'],labels['path'],labels['route'] if travel else labels['mode'])
    for version,z in zip(('dev2','dev3'),streams,strict=True):
        r = reports[version]
        ok = near(z-move)
        err = diff(z,ref)
        extra = diff(z,spectral)
        summary = diagnostic(t,stop,window,arrival,err,ok&guide,amp)
        other = diagnostic(t,stop,window,arrival,extra,ok&source,amp)
        assert sum(window)==int(r['end_n'])
        assert summary['valid']==int(r['paired' if travel else 'end_paired'])
        assert summary['hold']==int(r['strict' if travel else 'held'])
        assert summary['hold1']==int(r['hold1' if travel else 'held_1'])
        assert summary['hold5']==int(r['hold5' if travel else 'held_5'])
        assert sum(window&~np.isfinite(z))==int(r['missed' if travel else 'end_blank'])
        if travel:
            assert summary['lost_including_gaps']==int(r['lost_after3'] or 0)
            assert summary['arrived']==bool(r['hit3_ms'])
            when = r['hit3_ms']
        else:
            assert summary['departed']==int(r['later_loss'])
            assert summary['arrived']==int(r['hit3'])
            assert other['valid']==int(r['source_pair'])
            when = r['settle_ms']
        if when:
            assert abs(float(when)-summary['arrival_ms'])<=.000501
        active = actions[version][tag]
        active_idx = np.array(sorted(active),dtype=int)
        detail = dict(**labels,version=version,dev2_active=int(bool(actions['dev2'][tag])),
                      active=int(bool(active)),active_hops=len(active),
                      active_end=int(sum(window[active_idx])),
                      eligible=int(r['supported' if travel else 'available']),scheduled=sum(window),
                      dry_n=sum(guide&window),source_n=sum(source&window),
                      missing=sum(window&~np.isfinite(z)),off_band=sum(window&~ok&np.isfinite(z)),
                      **summary,**{'source_'+k:v for k,v in other.items()},
                      matched_n=sum(exact),paired_abs_c=value(sum(abs(err[exact]))),
                      matched_source_n=sum(alt),matched_source_abs_c=value(sum(abs(extra[alt]))),
                      both_n=sum(both),common_abs_c=value(sum(abs(err[both]))),
                      common_source_abs_c=value(sum(abs(extra[both]))),
                      guide_disagreement_abs_c=value(sum(abs(ref[both]-spectral[both]))))
        if labels['id']=='iowa_piano_mf_e3' and labels['path']=='quick' or any(actions[v][tag] for v in actions):
            for i in np.flatnonzero((t>=stop-.10)&(t<=stop+.61)):
                extras.append(dict(id=labels['id'],path=labels['path'],mode=labels['mode'],route=labels['route'],
                                   version=version,ms=value((t[i]-stop)*1e3),window=int(window[i]),
                                   action=active.get(i,''),move_c=value(move[i]),hz_offset_c=value(z[i]),
                                   dry_c=value(ref[i]),dry_valid=int(guide[i]),spectral_c=value(spectral[i]),
                                   spectral_valid=int(source[i]),on_band=int(ok[i]),error_c=value(err[i]),
                                   spectral_error_c=value(extra[i])))
        output.append(detail)
    return output


def meta(r, panel, path, mode, route, amount):
    return dict(panel=panel,id=r['id'],upstream=r['upstream'],family=r['family'],split=r['split'],
                instrument=r['instrument'],band=r['band'],midi=r['midi'],path=path,mode=mode,route=route,
                amount=float(amount),direction='up' if amount>0 else 'down',size=abs(amount),
                start_offset=float(r['off']),reference=r['ref'],rate=r['rate'],align=r.get('align',r.get('pad_index')))


def long_scores(builds,actions,out,examples):
    guides = np.load(ROOT/'validation/v018/motion/v017/controls.npz',allow_pickle=False)
    reports = {v:{(r['id'],r['mode'],r['path']):r for r in read(w/'long/trials.csv')} for v,w in builds.items()}
    for r in read(builds['dev2']/'long/panel.csv'):
        name = r['id']
        panel = 'generated' if r['split']=='calibrated' else 'long'
        with np.load(builds['dev2']/'traces'/(name+'.npz'),allow_pickle=False) as old:
            a = dict(old)
        with np.load(builds['dev3']/'traces'/(name+'.npz'),allow_pickle=False) as new:
            b = dict(new)
        assert a.keys()==b.keys()
        for path in settle.CURVES:
            np.testing.assert_array_equal(a[path],b[path])
            t,clock,move,_,spectral = a[path]
            stop = settle.CURVES[path][0][-1]
            window = (t>=stop+.1)&(t<=stop+.6)
            for mode in settle.MODES:
                key = path+'_'+mode
                np.testing.assert_array_equal(np.delete(a[key],2,axis=1),np.delete(b[key],2,axis=1))
                if path in ('fixed','dry'):
                    continue
                details = {v:table[(name,mode,path)] for v,table in reports.items()}
                nominal = float(r['ref'] if panel=='generated' else 440)*2**((int(r['midi'])-69)/12+float(r['off'])/1200)
                z = [settle.rec.as_cents(stream[key],nominal) for stream in (a,b)]
                if panel=='generated':
                    ref = np.zeros_like(t)
                else:
                    reference = name+('_fixed_' if path=='through' else '_dry_')+mode
                    ref = settle.c.near_at(t,guides[reference],clock)
                labels = meta(r,panel,path,mode,'auto',float(r['amount']))
                out.append(score(labels,t,stop,window,window,move,ref,spectral,float(r['drift']),z,
                                 details,actions,examples))
    guides.close()
    assert len(out)==1980


def travel_scores(builds,actions,out,examples,audio):
    frozen = np.load(FROZEN/'travel-reference.npz',allow_pickle=False)
    reports = {v:{(r['id'],r['path'],r['route']):r for r in read(w/'observed/travel/fixed-trials.csv')}
               for v,w in builds.items()}
    catalog = {r['id']:r for r in read(audio/'catalog.csv')}
    hashes = defaultdict(list)
    for row in read(DEV1/'travel/hashes.csv'):
        hashes[row['id']].append(row)
    for r in s.choose(audio):
        name = r['id']
        sr = r['rate']
        z = catalog[name]
        prefix = round({48000:1144,44100:1050}[sr]*r['align']/9)
        speed = r['ref']/440*2**(r['off']/1200)
        carrier = r['ref']*2**((r['midi']-69)/12)*2**(r['off']/1200)
        traces = [(w/'travel'/(name+'.trace')).read_bytes().split(b'\n\n') for w in builds.values()]
        t,render = s.input_signal(z,r,audio)
        x,sr0 = sf.read(audio/z['clip'])
        x = np.convolve(x,firwin(193,.78*min(1,sr/(sr0*speed*1.08)),window=('kaiser',8.6)),'same')
        estimate, partial = settle.rec.source_reference(x,sr0,z)
        for old,new,k in zip(*traces,hashes[name],strict=True):
            a,b = as_series(old),as_series(new)
            np.testing.assert_array_equal(np.delete(a,2,axis=1),np.delete(b,2,axis=1))
            path,route = k['path'],k['route']
            if path not in s.DESIGN:
                continue
            tau = (a[:,0]-prefix)/sr-.39
            amp,move = trajectory(t,r,path)
            _,clock = render(move,path=='dip')
            source = settle.rec.interpolate(estimate,partial,np.interp(tau,t,clock)*speed)
            base = frozen[name+('_notch_' if path=='dip' else '_fixed_')+route]
            ref = mapped_control(tau,t,clock,base)
            _,stop = s.DESIGN[path]
            grid = (tau>=stop+.10)&(tau<stop+(.20 if path=='late' else .475))
            labels = meta(r,'late' if path=='late' else 'regular',path,r['mode'],route,amp)
            details = {v:table[(name,path,route)] for v,table in reports.items()}
            pairs = [settle.rec.as_cents(series,carrier) for series in (a,b)]
            out.append(score(labels,tau,stop,grid,tau>=stop,np.interp(tau,t,move),ref,source,0.,pairs,
                             details,actions,examples))
    frozen.close()
    assert len(out)==3900


def summarize(pairs):
    groups = defaultdict(list)
    for a,b in pairs:
        panel = a['panel']
        assert a['eligible']==b['eligible']
        groups[panel,'all','all'].append((a,b))
        for k in ('id','family','band','split','path','mode','route','direction','size','start_offset',
                  'reference','rate','align','dev2_active'):
            groups[panel,k,str(a[k])].append((a,b))
        if a['eligible']:
            groups[panel,'coverage','dry-supported'].append((a,b))
        if a['arrived'] and b['arrived']:
            groups[panel,'events','paired-arrivals'].append((a,b))
            if a['eligible']:
                groups[panel,'events','supported-paired-arrivals'].append((a,b))
            if a['eligible_after'] and b['eligible_after']:
                groups[panel,'events','paired-follow-up'].append((a,b))
        if a['active'] or b['active']:
            groups[panel,'active','either'].append((a,b))
    data = []
    for (panel,k,group),items in sorted(groups.items()):
        summary = dict(panel=panel,axis=k,group=group,trials=len(items),sources=len(set(a['id'] for a,b in items)))
        for v,selected in zip(('dev2','dev3'),zip(*items),strict=True):
            for key in ('active','active_end','eligible','scheduled','dry_n','source_n','missing','off_band',
                        'arrived','terminal3','hold','hold1','hold5','valid','inside','outside','outside_ms',
                        'over5','eligible_after','unavailable_after','outside_after','outside_after_ms',
                        'lost_including_gaps','departed','departed_behind','departed_ahead',
                        'source_valid','source_inside','source_departed','source_hold','source_hold5',
                        'matched_n','paired_abs_c','matched_source_n','matched_source_abs_c',
                        'both_n','common_abs_c','common_source_abs_c','guide_disagreement_abs_c'):
                summary[v+'_'+key] = value(sum(r[key] for r in selected))
            for key in ('arrival_ms','suffix_confirm_ms','peak_over_c','peak_under_c','ahead_after_c','behind_after_c'):
                valid = [r[key] for r in selected if r[key]!='']
                summary[v+'_'+key+'_n'] = len(valid)
                summary[v+'_'+key+'_p50'] = median(valid)
                summary[v+'_'+key+'_p90'] = value(np.percentile(valid,90)) if valid else ''
        for key in ('arrived','terminal3','hold','hold1','hold5','departed','arrival_ms','suffix_confirm_ms',
                    'outside_after_ms','peak_over_c','matched_source_abs_c','paired_abs_c'):
            changes = [(a[key],b[key]) for a,b in items if a[key]!='' and b[key]!='']
            summary[key+'_increase'] = sum(y>x for x,y in changes)
            summary[key+'_decrease'] = sum(y<x for x,y in changes)
        data.append(summary)
    return data


def earlier(builds,out,nameplate='earlier'):
    observations = [read(work/'reports'/(nameplate+'.csv')) for work in builds.values()]
    summary = []
    for a,b in zip(*observations,strict=True):
        assert a['version']=='dev2' and b['version']=='dev3'
        for k in ('id','path','mode','align','start_ms','stop_ms','dry_pcm','pcm'):
            assert a[k]==b[k]
    combined = [r for rows in observations for r in rows]
    compressed(out/(nameplate+'-trials.csv.gz'),combined)
    for version in builds:
        for name in sorted({r['id'] for r in combined}):
            for kind in ('all','original-mode-align'):
                rows = [r for r in combined if r['id']==name and r['version']==version and
                        (kind=='all' or int(r['historic_profile_and_alignment']))]
                n = Counter(r['status'] for r in rows)
                item = dict(version=version,id=name,group=kind,trials=len(rows),stop_500ms=sum(int(r['stop_500ms']) for r in rows),
                            inactive=n['no correction'],post_release_500ms=n['observed'],censored=n['censored'])
                for key in ('recoil1','recoil5'):
                    item[key] = sum(int(r[key]) for r in rows if r[key]!='') if n['observed'] else ''
                summary.append(item)
    save(out/(nameplate+'.csv'),summary)
    print('Earlier',summary)


def main(args):
    workspaces = {v:args.root/v for v in ('dev2','dev3')}
    actions = {}
    logged = []
    for v,w in workspaces.items():
        actions[v] = defaultdict(dict)
        for r in read(w/'reports/actions.csv'):
            key = r['id'],r['path'],r['setting']
            actions[v][key][int(r['frame'])] = int(r['action'])
            logged.append(r)
    save(args.out/'actions.csv',logged)
    pairs,examples = [],[]
    long_scores(workspaces,actions,pairs,examples)
    travel_scores(workspaces,actions,pairs,examples,args.audio)
    compressed(args.out/'stop-trials.csv.gz',[r for pair in pairs for r in pair])
    compressed(args.out/'stop-frames.csv.gz',examples)
    rows = summarize(pairs)
    compressed(args.out/'stop-groups.csv.gz',rows)
    summary = [r for r in rows if r['axis'] in ('all','coverage','events','active','dev2_active')]
    save(args.out/'stops.csv',summary)
    for r in summary:
        if r['axis']=='all':
            print(r['panel'],{k:v for k,v in r.items() if k.endswith(('_arrived','_hold','_departed'))})
    chosen = [r for pair in pairs for r in pair if r['id']=='iowa_piano_mf_e3' and r['path']=='quick']
    save(args.out/'piano-e3.csv',chosen)
    changes = []
    for a,b in pairs:
        if any(a[k]!=b[k] for k in a if k!='version'):
            changes.extend((a,b))
    save(args.out/'stop-changes.csv',changes,list(pairs[0][0]))
    earlier(workspaces,args.out)
    earlier(workspaces,args.out,'extensions')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('root','out','audio'):
        p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
