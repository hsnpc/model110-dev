"""Pair the v018 native regression panels to their v017 counterparts."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import statistics
import sys
from pathlib import Path
from baseline import D,T,F,digest,read,save,valleys
from shifted import matched
sys.path.insert(0,str(T/'release17/motion'))
import review

C=F/'controls'
M=F/'motion'


def meta(p):
    return json.loads(p.read_text())


def rows(p):
    if p.suffix=='.gz':
        with gzip.open(p,'rt',newline='')as f:
            return list(csv.DictReader(f))
    return read(p)


def recorded_pairs(candidate):
    # The frozen report uses a prefix instead of a subdirectory for the old run.
    class Previous:
        def __truediv__(self,name):
            return M/('recorded-'+name)

    path=T/'motion9/recorded/compare.py'
    spec=importlib.util.spec_from_file_location('recorded_comparison',path)
    scoring=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scoring)
    previous=Previous()
    summary,trials=scoring.compare(previous,candidate)
    detail=scoring.frame_integrity(previous,candidate)
    counts=[dict(metric=key,count=value) for key,value in detail.items() if isinstance(value,int)]
    assert len(trials)==738 and detail['frames']==23616
    return {'recorded-pairs.csv':trials,'recorded-summary.csv':summary,'recorded-integrity.csv':counts}


def audit(root,full):
    old=meta(C/'identity.json')['tested']
    panels, deltas, scores, timing=[],[],[],[]
    extra={}
    builds=set()

    def check(name,a,b,n,cols,write=True):
        assert len(a)==len(b)==n,(name,len(a),len(b))
        keys=list(a[0])[:cols] if isinstance(cols,int) else cols.split() if isinstance(cols,str) else cols
        count=tracks=0
        for i,(x,y) in enumerate(zip(a,b,strict=True),1):
            assert all(x[k]==y[k] for k in keys),(name,i,x,y)
            if 'track' in x:
                assert len(x['track'])==len(y['track']),(name,i)
            if x!=y:
                count+=1
                tracks+=any(x.get(k)!=y.get(k) for k in ['track','early','late'])
                if write:
                    for k in x:
                        if x[k]!=y[k]:
                            deltas.append(dict(panel=name,row=i,metric=k,v017=x[k],v018=y[k]))
        panels.append(dict(panel=name,rows=n,changed=count,changed_tracks=tracks))
        return list(zip(a,b))

    def pair(name,x,y,n,keys,write=True):
        a,b=rows(x),rows(y)
        assert list(a[0])==list(b[0]), name
        return check(name,a,b,n,keys,write)

    def tally(name,data,fields,fn=None):
        assert data,name
        for key in fields.split():
            def number(r):return int(fn(r) if fn else (r[key] or 0))
            v=[(number(x),number(y))for x,y in data]
            scores.append(dict(panel=name,metric=key,trials=len(v),v017=sum(x for x,y in v),v018=sum(y for x,y in v),
                plus=sum(max(0,y-x) for x,y in v),minus=sum(max(0,x-y)for x,y in v)))

    def speed(name,data,*fields):
        for k in fields:
            pairs=[(float(x[k]),float(y[k])) for x,y in data if x[k] and y[k]]
            if not pairs:continue
            diffs=[y-x for x,y in pairs]
            mid=lambda nums:round(statistics.median(nums),3)
            timing.append(dict(panel=name,metric=k,trials=len(data),common=len(pairs),
                new=sum(not x[k] and bool(y[k]) for x,y in data),lost=sum(bool(x[k]) and not y[k]for x,y in data),
                earlier=sum(d<0 for d in diffs),later=sum(d>0 for d in diffs),
                v017=mid(x for x,y in pairs),v018=mid(y for x,y in pairs),
                median_delta=mid(diffs),min_delta=round(min(diffs),4),max_delta=round(max(diffs),4)))

    def available(p):
        if full:assert p.exists(),p
        return p.exists()

    def where(data,key,val):return [(x,y) for x,y in data if x[key]==val]
    for part,keys,n in [('host/trials',5,315),('host/transitions',5,36),('host/limits',5,24),
                         ('live-reference',5,8),('dynamics/trials',6,288),('dynamics/phase',6,108),
                         ('dynamics/gaps',4,22),('dynamics/recorded',5,56),('dynamics/summary',4,146),
                         ('dynamics/recorded-frames',6,1792),('host/frames',8,6439),('dynamics/frames',8,40608)]:
        p='host/'+part+('.csv.gz' if part=='dynamics/frames' else '.csv')
        if not available(root/p): continue
        data=pair(part,C/p,root/p,n,keys,n<10000)
        if part=='host/trials':
            ok=lambda r:r['status']=='PASS'
            guarded=[z for z in data if z[0]['status']!='OBS']
            tally('daily',guarded,'pass',ok)
            tally('daily/weak',where(data,'group','weak_start'),'pass',ok)
            tally('daily',guarded,'correct missing wrong down_oct down_2oct up_oct')
            speed('daily',guarded,'first_correct_ms','settled_after_turn_ms')
            observations=where(data,'status','OBS')
            tally('daily/diagnostic',observations,'correct missing wrong down_oct down_2oct up_oct')
            speed('daily/diagnostic',observations,'first_correct_ms','settled_after_turn_ms')
        elif part=='host/transitions':
            assert 'PASS 36 treble transitions'in (root/'host/host/run.log').read_text()
            tally(part,data,'correctFrames oldFrames otherFrames')
            speed(part,data,'firstMs')
        elif part in ('host/limits','live-reference'):
            tally(part,data,'pass',lambda r:r['status']=='PASS')
        elif part=='dynamics/trials':
            builds.add(meta(root/'host/dynamics/run.json')['core_archive_sha256'])
            for label in ['all']+sorted({x['motion']for x,y in data}):
                sub=data if label=='all' else where(data,'motion',label)
                name='dynamic/'+label
                tally(name,sub,'acquired missing wrong valley_n valley_tracked valley_over1 tail_over1 tail_missing')
                speed(name,sub,'settled_ms','midpoint_delay_ms')
        elif part=='dynamics/phase':
            tally(part,data,'total valid pitch_c_offzero_n pitch_c_opposite_n phase_c_offzero_n phase_c_opposite_n')
        elif part=='dynamics/gaps':
            tally(part,data,'frames missing wrong')
        elif part=='dynamics/recorded':
            speed(part,data,'midpoint_delay_ms')

    for name,n in [('balanced',960),('neighbors',1062),('descending',108),('synthetic',96),('phase',180),('energy',72),('pairs',80)]:
        p=root/'field'/name/'v018.csv'
        if not available(p):continue
        oldpath=C/'field'/name/'v017.csv'
        keys=list(read(oldpath)[0])
        keys=[s for s in keys[:keys.index('track')]if s!={'synthetic':'prior','pairs':'previous','descending':'established'}.get(name)]
        data=pair(name,oldpath,p,n,keys)
        details=meta(p.with_suffix('.json'))
        if full and name in ('phase','energy'):
            assert details['driver_sha256']==meta(root/'probes/run.json')['binary_sha256']
        if full and name=='synthetic':
            assert details['play_sha256']==meta(root/'retention/main/capture.json')['play_sha256']
        if 'table_sha256' in details:
            assert digest(p)==details['table_sha256']
        if 'core'in details or 'core_sha256'in details:builds.add(details.get('core',details.get('core_sha256')))
        if name in ('balanced','neighbors','descending'):
            metrics='acquired correct blank '+('sustained_third' if name=='descending' else 'sustained_octave sustained_other')
            samples=[(name,data)]
            for k in ('mode','family'):
                if k in data[0][0]:
                    samples.extend((name+'/'+v,where(data,k,v))for v in sorted(set(x[k]for x,y in data)))
            for section,sub in samples:
                tally(section,sub,metrics)
                tally(section,sub,'return_after_three',lambda r:'P'in r['track'].partition('+++')[2])
                speed(section,sub,'stable_ms')
        elif name in ('phase','energy'):
            for s in sorted({x['expected']for x,y in data}):
                tally(name+'/'+s,where(data,'expected',s),'upper',lambda r:'HHH' in r['track'])
        elif name=='pairs':
            tally(name,data,'hit')
            speed(name,data,'stable_ms')
        else:
            tally('octave',data,'acquired false_octave missed_upper')

    for name,n in [('contracts',8282),('guards',400),('partners',500),('recorded',252),('shifted',252),('acoustic',2280)]:
        path='acoustic/v0{}.csv' if name=='acoustic' else f'bounds/{name}-v0{{}}.csv'+('.gz' if name=='contracts' else '')
        p=root/path.format(18)
        if not available(p):continue
        keys=12 if name=='contracts'else 15 if name=='acoustic' else list(read(p)[0]).index('hit')
        group='range/'+name
        data=pair(group,C/path.format(17),p,n,keys)
        if name=='contracts':
            tally(group,data,'correct',lambda r:r['expected_exit']==r['observed_exit'] and r['expected_index']==r['observed_index']
                  and abs(float(r['expected_target'])-float(r['observed_target']))<1e-8)
        else:
            speed(group,data,'third_ms')
            if name=='acoustic':
                builds.add(meta(p.with_suffix('.json'))['core'])
                assert len({x['pcm_sha256'] for x,y in data})==510
                assert len({(x['pcm_sha256'],x['route']) for x,y in data})==570
                fields='hit500 hit1000 blank_only off3 octave3 blank_n near_n off_n'
                tally(group,data,fields)
                for case in ('varispeed','fixed_time','boundary'):
                    tally(group+'/'+case,where(data,'panel',case),fields)
            else:
                tally(group,data,'hit suspect3 low3 other3 blank')

    for name,n in [('fourth',256),('fourth/rich',144)]:
        p=root/name/'v018.csv'
        if not available(p):continue
        driver=meta(p.parent/'build.json')
        builds.add(driver['core_sha256'])
        if full:
            assert driver['binary_sha256']==meta(root/'probes/run.json')['binary_sha256']
        data=pair(name,C/name/'v017.csv',p,n,7)
        for s in sorted({x['scene']for x,y in data}):
            tally(name+'/'+s,where(data,'scene',s),'pre4 acq600 late_match late_wrong late_gaps')

    ret=root/'retention'
    if available(ret/'tables/paired.csv'):
        for name in ('main','extra','bass'):
            capture=meta(ret/name/'capture.json')
            builds.add(capture['core_sha256'])
            assert hashlib.sha256((ret/name/'frames.csv.gz').read_bytes()).hexdigest()==capture['frames_sha256']
            assert digest(C/'retention'/name/'inputs.csv')==digest(ret/name/'inputs.csv')
            if name=='bass':continue
            path=f'tables/{name}_pairs.csv'
            frozen=rows(C/'retention'/path)
            data=rows(ret/path)
            assert len(data)==(640 if name=='main' else 56)
            for x,y in zip(frozen,data,strict=True):
                assert list(x.values())[:10]==list(y.values())[:10]
                for k in ('hit','stable_ms','late_correct','late_wrong','late_blank','up','down'):
                    assert x['new_'+k]==y['old_'+k]
            pairs=tuple(({k[4:]:v for k,v in r.items()if k.startswith('old_')},
                         {k[4:]:v for k,v in r.items()if k.startswith('new_')}) for r in data)
            tally('retention/'+name,pairs,'hit fast late_correct late_wrong late_blank up down')
            tally('retention/'+name,pairs,'held_upper',lambda r:int(r['up_run'])>=3)
            tally('retention/'+name,pairs,'held_lower',lambda r:int(r['down_run'])>=3)
            speed('retention/'+name,pairs,'stable_ms')
            for i,(x,y) in enumerate(pairs,1):
                for k in ('hit','fast','stable_ms','up','down','late_correct','late_wrong','late_blank'):
                    if x[k]!=y[k]:
                        deltas.append(dict(panel='retention/'+name,row=i,metric=k,v017=x[k],v018=y[k]))
            panels.append(dict(panel='retention/'+name,rows=len(data),changed=sum(x!=y for x,y in pairs),
                               changed_tracks=''))
        assert read(ret/'tables/v017-bass.csv')==read(C/'retention/tables/v017-bass.csv')
        bass=pair('retention/bass',ret/'tables/v017-bass.csv',ret/'tables/v018-bass.csv',108,5)
        tally('retention/bass',[(x,y) for x,y in bass if x['group']==x['split']=='all'],'trials hit endpoint late_rival_lock late_wrong_run')
        detail=rows(ret/'tables/paired.csv')
        assert len(detail)==332
        for key in ('gain','loss','lost_end','gained_end','new_wrong','new_rival'):
            tally('retention/bass changes',[({key:0},r) for r in detail],key)

    if available(root/'neighborhood/trials.csv'):
        folder=root/'neighborhood'
        from neighborhood import validate
        validate(folder)
        identity=meta(folder/'builds.json')
        assert identity['v017']==old
        builds.add(identity['v018'])
        trials=read(folder/'trials.csv')
        assert len(trials)==168
        def select_version(v):
            return [{k:w for k,w in r.items() if k!='version'}for r in trials if r['version']==v]
        data=check('sparse',select_version('v017'),select_version('v018'),84,12)
        for g,sub in [('fixed',where(data,'step','0.0')),('moving',[r for r in data if float(r[0]['step'])!=0])]:
            key='sparse/'+g
            tally(key,sub,'samples blank wrong near_half over5 hit3 held_half held_one')
            speed(key,sub,'hit_ms')
        for step in (1.5,3.,6.):
            sub=[r for r in data if abs(float(r[0]['step']))==step]
            group='sparse/'+str(step)
            tally(group,sub,'samples blank wrong near_half over5 hit3 held_half held_one')
            speed(group,sub,'hit_ms')

    if available(root/'probes/run.json'):
        summary, changed = matched(root)
        extra['shifted-frames.csv']=summary
        if changed:
            extra['shifted-changes.csv']=changed
        recorded=meta(root/'probes/run.json')
        builds.add(recorded['core_sha256'])
        assert recorded['plan']==meta(F/'probes/run.json')['plan']
        data=pair('probes',F/'probes/trials.csv',root/'probes/trials.csv',10504,17)
        labels={r['id']:r for r in read(D/'validation/range/catalog.csv')}
        partitions=[('all',data)]
        for field in ('suite','mode','band','family'):
            def group(r):return r[field] if field in r else labels[r['id']][field]
            for part in sorted({group(x) for x,y in data}):
                partitions.append((part,[(x,y)for x,y in data if group(x)==part]))
        for part,sub in partitions:
            tally('probes/'+part,sub,'hit stable any_wrong octave clean wrong_only no_output late_frames late_tracked late_nearest late_original')
            speed('probes/'+part,sub,'third_ms')
            for k,fn in [('frames',len),('correct',lambda t:t.count('+')),('blank',lambda t:t.count('-')),
                         ('wrong',lambda t:len(t)-t.count('+')-t.count('-')),
                         ('oct_frames',lambda t:sum(c in 'dDuU' for c in t))]:
                tally('probes/'+part,sub,k,lambda r:fn(r['track']))

    if available(root/'fades/v018-trials.csv'):
        builds.add(meta(root/'fades/v018.json')['core'])
        assert digest(root/'fades/inputs.csv')==digest(F/'fades/inputs.csv')
        data=pair('fades',F/'fades/v017-trials.csv',root/'fades/v018-trials.csv',1872,8)
        for part in ['all']+sorted({x['scene']for x,y in data}):
            sub=data if part=='all' else where(data,'scene',part)
            tally('fades/'+part,sub,'early_ok late_ok eligible supported_hits supported_blank supported_off other3 oct3 gap3 late_blank late_other voiced_mute after100 out_of_range target_off_grid')
            speed('fades/'+part,sub,'early_ms','late_ms')

    legacy=meta(M/'summary.json')
    for name,n in [('synthetic',546),('beat-holdout',60),('overlap',32),('recorded',738)]:
        p=root/name
        if not available(p/'frames.csv.gz'): continue
        h=digest(p/'frames.csv.gz')
        with gzip.open(p/'frames.csv.gz','rb')as f:
            assert sum(1 for _ in f)==legacy[name]['frames']+1
        if name in ('synthetic','beat-holdout'):
            assert read(p/'plan.csv')==read(D/f'validation/v009/motion/{name}009/plan.csv')
            builds.add(meta(p/'run.json')['core_sha256'])
            assert len(read(p/'plan.csv'))==n
            for mode,new in valleys(p,name).items():
                old_values=legacy[name]['valleys'][mode]
                assert new['frames']==old_values['frames']
                tally(name+'/'+mode,[(old_values,new)],'frames missing over1 over5')
                for z in scores[-4:]:z['trials']=new['frames']
        elif name=='overlap':
            olddir=D/'validation/v009/motion/overlap009'
            assert digest(olddir/'frames.csv.gz')==legacy[name]['sha256']
            builds.add(meta(p/'run.json')['core_sha256'])
            data=pair(name,olddir/'trials.csv',p/'trials.csv',n,6)
            tally(name,data,'successor_acquired missing_frames ghost_frames late_new_frames')
            speed(name,data,'first_new_ms')
        else:
            prior=read(M/'recorded-trials.csv')
            current=read(p/'trials.csv')
            assert len({r['id'] for r in current})==82
            extra.update(recorded_pairs(p))
            import occupancy
            extra.update(occupancy.compare(p))
            info=meta(p/'run.json')
            if full:
                assert info['play_sha256']==meta(root/'retention/main/capture.json')['play_sha256']
                assert rows(p/'manifest.csv')==read(T/'motion9/recorded/manifest.csv')
            assert len(prior)==len(current)
            for x,y in zip(prior,current,strict=True):
                assert all(x[k]==y[k]for k in ('id','mode','path','pcm_sha256'))
            post=check('recorded/post',prior,current,n,'id mode path pcm_sha256')
            tally('recorded',post,'post_frames post_missing post_wrong post_octave post_double_octave')
            data=pair('recorded',M/'recorded-response.csv',p/'response.csv',n,7)
            tally(name,data,'scaled_settled')
            tally(name,data,'crossed',lambda z:bool(z['three_frame_midpoint_delay_ms']))
            speed(name,data,'three_frame_midpoint_delay_ms','scaled_settle_delay_ms')
            for family in sorted({x['family'] for x,y in data}):
                region=where(data,'family',family)
                tally('recorded/'+family,region,'scaled_settled')
                speed('recorded/'+family,region,'three_frame_midpoint_delay_ms','scaled_settle_delay_ms')
        panels.append(dict(panel=name+'/stream_hash',rows=legacy[name]['frames'],changed=int(h!=legacy[name]['sha256']),changed_tracks=''))

        if name=='beat-holdout' and available(p/'stability.csv'):
            from stability import checks
            assert read(p/'stability.csv')==[{k:str(v)for k,v in r.items()}for r in checks(p)]
        if name=='synthetic' and available(p/'trials.csv'):
            archive=D/'validation/v015/motion/synthetic'
            assert digest(D/'validation/v009/motion/synthetic009/frames.csv.gz')==legacy[name]['sha256']
            data=pair('original motion',archive/'trials.csv',p/'trials.csv',n,10)
            tally('original motion',data,'acquired late_n late_missing late_outside50 late_ghost')
            moves=[r for r in data if r[0]['motion']!='still']
            for label,sub in [('all',moves),('single',where(moves,'ambiguous_reference','0'))]:
                key='original motion/'+label
                tally(key,sub,'settled settled1c moving_near')
                speed(key,sub,'midpoint_delay_ms','settle_ms','settle1c_ms')
            data=pair('original rings',archive/'rings.csv',p/'rings.csv',4*n,11)
            tally('original rings',data,'eligible ring_missing ring_false_present opposite_frames offzero_frames phase_pairs')

    for name,n in [('shapes',360),('duets',324)]:
        p=root/name
        if not available(p/'trials.csv'): continue
        builds.add(meta(p/'identity.json')['core'])
        data=pair(name,M/(name+'-trials.csv'),p/'trials.csv',n,'job mode path midi rate pcm_sha256')
        if name=='shapes':
            sub=[z for z in data if z[0]['path']!='rest']
            tally('shapes/rest',where(data,'path','rest'),'settled blank wrong late_over5')
            tally(name,sub,'settled blank wrong late_over5')
            tally(name,sub,'crossed',lambda r:bool(r['cross_ms']))
            speed(name,sub,'cross_ms')
            for k in ['vib','path']:
                for v in sorted({x[k]for x,y in sub}):
                    group=where(sub,k,v)
                    tally('shapes/'+k+'='+v,group,'settled blank wrong late_over5')
                    speed('shapes/'+k+'='+v,group,'cross_ms')
            tally('shapes/pauses',[z for z in sub if z[0]['paused_on_target']!=''],'paused_on_target')
        else:
            for part in ('open','close','still'):
                group=where(data,'path',part)
                tally('duets/'+part,group,'held_upper opening_eligible inside_late upper_late late_n late_outside late_blank valley_n valley_outside valley_blank')
                if part=='open':
                    speed('duets/open',group,'cross_ms')
                    tally('duets/open',group,'crossed',lambda r:bool(r['cross_ms']))
            # Reuse the historical open-string endpoint rule with its expected file names.
            from tempfile import TemporaryDirectory
            from shutil import copyfile
            with TemporaryDirectory() as tmp:
                for filename in ('hops.csv.gz','trials.csv'):
                    copyfile(p/filename,Path(tmp)/('duets-'+filename))
                current=review.open_pairs(Path(tmp))
            prior=review.open_pairs(M)
            assert len(prior)==len(current)==108
            tally('duets/open',list(zip(prior,current)),'held')

    if available(root/'sweep/sweep-trials.csv'):
        builds.add(meta(root/'sweep/identity.json')['core'])
        for name,n,keys in [('sweep',432,'job path reference rate base_hz mode pcm_sha256'),
                            ('ring',1296,'job path mode order')]:
            previous=[{k:v for k,v in z.items() if k!='version'}for z in read(M/(name+'-trials.csv')) if z['version']=='v017']
            current=[{k:v for k,v in z.items() if k!='version'} for z in read(root/'sweep'/(name+'-trials.csv'))]
            data=check(name,previous,current,n,keys)
            for part in sorted({x['path']for x,y in data}):
                sub=where(data,'path',part)
                label=name+'/'+part
                if name=='sweep':
                    tally(label,sub,'endpoint samples on_target over5 blank wrong reversed overshoot')
                    if part in ('am','dry'):
                        tally(label,sub,'hit3',lambda r:bool(r['hit3_ms']))
                        speed(label,sub,'cross_ms','hit3_ms')
                else:
                    tally(label,sub,'valid directional opposite phase_pairs large_residual')

    if available(root/'host/low-rates.csv'):
        def normalize(path,version):
            return [{k.replace(version+'_',''):v for k,v in r.items()if not k.startswith('v0')or k.startswith(version)}for r in read(path)]
        data=check('rates',normalize(C/'host/low-rates.csv','v017'),normalize(root/'host/low-rates.csv','v018'),96,5)
        tally('rates',data,'over')

    if available(root/'ambient/summary.csv'):
        adir=root/'ambient'
        meta_ambient=meta(adir/'builds.json')
        builds.add(meta_ambient['v018']['core_sha256'])
        assert meta_ambient['v017']['core_sha256']==old
        previous=[v for v in rows(C/'ambient/trials.csv') if v['version']=='v017']
        direct=[v for v in rows(adir/'trials.csv') if v['version']=='v017']
        assert len(previous)==len(direct)==116
        assert all(x[k]==y[k]for x,y in zip(previous,direct)for k in x if k!='changed_hops')
        data=rows(adir/'summary.csv')
        mode_rows=lambda v:[r for r in data if r['version']==v]
        assert len(data)==8
        for x,y in zip(mode_rows('v017'),mode_rows('v018'),strict=True):
            assert x['mode']==y['mode']
            tally('ambient/'+x['mode'],[(x,y)],'ambient_hops ambient_voiced ambient_sustained tones tone_hits descent')
    if available(root/'timing/median.csv'):
        timings=meta(root/'timing/builds.json')
        assert timings['v017']==old
        builds.add(timings['v018'])
        assert len(rows(root/'timing/raw.csv'))==48 and len(rows(root/'timing/median.csv'))==16

    if (root/'baseline.csv').is_file() or full:
        reference = read(root/'baseline.csv')
        assert len(reference)==len({r['table']for r in reference})==28
        for item in reference:
            path=Path(item['table'])
            assert not path.is_absolute() and '..' not in path.parts
            if path.parts[0] in ('synthetic','beat-holdout'):
                if path.name=='frames.csv.gz':
                    expected=legacy[path.parts[0]]['sha256']
                else:
                    expected=digest(D/'validation/v015/motion'/path)
            else:
                expected=digest(C/path)
            assert item['reference']==item['replayed']==expected

    inventory=dict(v017=old)
    suite=root/'host/host/suites/results.json'
    if available(suite):
        v=meta(suite)
        builds.add(v['core_lib_sha256'])
        assert v['guarded_cutoff'] and v['jni_portable']['passed'] and v['suites_total']==20
        assert v['active_checks_passed']+v['checks_failed']==250
        inventory['suite']={k:v[k] for k in ['active_checks_passed','checks_failed','optional_fixture_checks_skipped','suites_passed']}
        inventory['failures']=[row for s in v['suites']for row in s['lines'] if row.startswith('[FAIL]')]
        if inventory['failures']:
            assert len(inventory['failures'])==1 and 'Single-Core CPU Occupancy' in inventory['failures'][0]
        else:
            assert inventory['suite']['suites_passed']==20
        if (root/'host/repeat/results.json').is_file():
            second=meta(root/'host/repeat/results.json')
            builds.add(second['core_lib_sha256'])
            inventory['repeat']=[row for s in second['suites']for row in s['lines']if 'Single-Core CPU Occupancy' in row]
    if full:
        assert len(builds)==1 and old not in builds, builds
        if (root/'development.csv').is_file():
            from pilots import verify
            verify(root,next(iter(builds)))
        if (root/'refinement.csv').is_file():
            from refinement import verify
            verify(root,next(iter(builds)))
    inventory['tested']=sorted(builds)
    return {'summary.csv':scores,'changed.csv':deltas,'latency.csv':timing,'panels.csv':panels,**extra},inventory


def check_files(root,write):
    path=root/'files.csv'
    data=[]
    for f in sorted(root.rglob('*')):
        if not f.is_file() or f.suffix=='.md' or f==path:
            continue
        assert not f.is_symlink(),f
        h=hashlib.sha256(f.read_bytes()).hexdigest()
        data.append(dict(path=f.relative_to(root).as_posix(),sha256=h))
    if write:
        save(path,data)
    else:
        assert read(path)==data,'Changed result file or file inventory'
    print('Verified',len(data),'files')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',required=True,type=Path)
    p.add_argument('--partial',action='store_true')
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    assert __debug__
    tables,inventory=audit(a.root,not a.partial)
    print(inventory)
    for filename,data in tables.items():
        if not data: continue
        if a.write: save(a.root/filename,data)
        else: assert read(a.root/filename)==[{k:str(v) for k,v in row.items()} for row in data],filename
        print(filename,len(data))
    out=a.root/'identity.json'
    if a.write: out.write_text(json.dumps(inventory,indent=2)+'\n')
    else: assert inventory==meta(out)
    if not a.partial:
        check_files(a.root,a.write)
    for r in tables['summary.csv']:
        if r['plus'] or r['minus']: print(r)


if __name__=='__main__':
    main()
