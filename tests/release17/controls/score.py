"""Audit a portable replay against the v016 records. Data-only verification requires no engine."""
import argparse
import csv
import gzip
import hashlib
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = HERE.parents[2]/'validation/v016'
OLD = json.loads((REF/'range/binary-digests.json').read_text())['v016']['core.a']


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def json_file(p):
    return json.loads(p.read_text())


def table(p):
    loader=gzip.open if p.suffix=='.gz' else open
    with loader(p,'rt',newline='') as f:
        data=list(csv.DictReader(f))
    assert data and all(None not in r and None not in r.values() for r in data),p
    return data


def csv_bytes(data):
    import io
    stream=io.StringIO()
    w=csv.DictWriter(stream,list(data[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    return stream.getvalue().encode()


def compare(out,baseline):
    inventories, scores, changes, timing=[],[],[],[]
    core=json_file(out/'field/balanced/v017.json')['core']
    if baseline:
        assert core==OLD
    def select(name,left,right,keys,n):
        a,b=table(left),table(right)
        assert list(a[0])==list(b[0]) and len(a)==len(b)==n,(name,len(a),len(b),n)
        keys=list(a[0])[:keys] if isinstance(keys,int) else keys
        for x,y in zip(a,b,strict=True):
            assert all(x[k]==y[k]for k in keys),(name,x,y)
            if 'track'in x:
                assert len(x['track'])==len(y['track'])
        diff=sum(x!=y for x,y in zip(a,b))
        if baseline:
            assert diff==0,(name,diff)
        inventories.append(dict(panel=name,rows=n,changed_rows=diff,
            changed_tracks=sum(x.get('track')!=y.get('track') for x,y in zip(a,b)),
            reference=digest(left),replayed=digest(right)))
        if diff and diff<=3000:
            for i,(x,y) in enumerate(zip(a,b)):
                for k in x:
                    if x[k]!=y[k]:
                        changes.append(dict(panel=name,row=i+1,field=k,reference=x[k],candidate=y[k]))
        return a,b
    def latency(panel,pair,key,condition=lambda _:True):
        selected=[(x[key],y[key]) for x,y in zip(*pair,strict=True) if condition(x)]
        common=[(float(x),float(y)) for x,y in selected if x and y]
        if not common:
            return
        diffs=[y-x for x,y in common]
        med=lambda values:round(statistics.median(values),4)
        timing.append(dict(panel=panel,endpoint=key,trials=len(selected),
                           pairs=len(common),gained=sum(not x and bool(y) for x,y in selected),
                           lost=sum(bool(x) and not y for x,y in selected),
                           earlier=sum(t<0 for t in diffs),later=sum(t>0 for t in diffs),
                           old_ms=med(x for x,y in common),new_ms=med(y for x,y in common),
                           paired_delta_ms=med(diffs),slowest_delta_ms=round(max(diffs),4)))
    def record(panel,pair,metric,func=None,condition=lambda _:True):
        f=func or (lambda r:int(r[metric]))
        selected=[(f(x),f(y))for x,y in zip(*pair,strict=True)if condition(x)]
        assert selected,panel
        scores.append(dict(panel=panel,metric=metric,rows=len(selected),
                           v016=sum(int(x) for x,y in selected),replay=sum(int(y) for x,y in selected),
                           added=sum(max(int(y)-int(x),0)for x,y in selected),
                           removed=sum(max(int(x)-int(y),0)for x,y in selected)))
    for path,k,n in [
        ('host/trials.csv',5,315),('host/transitions.csv',5,36),('host/limits.csv',5,24),
        ('live-reference.csv',5,8),('host/frames.csv',8,6439),('dynamics/trials.csv',6,288),
        ('dynamics/summary.csv',4,146),('dynamics/gaps.csv',4,22),('dynamics/phase.csv',6,108),
        ('dynamics/recorded.csv',5,56),('dynamics/recorded-frames.csv',6,1792),
        ('dynamics/frames.csv.gz',8,40608)]:
        pair=select(path,REF/'host'/path,out/'host'/path,k,n)
        if path=='host/trials.csv':
            for k in ('frames','correct','missing','wrong','down_oct','down_2oct','up_oct'):
                record('daily',pair,k)
                for group in ('PASS','OBS'):
                    record('daily/'+group,pair,k,condition=lambda r:r['status']==group)
            for label,cond,expected in [
                ('guarded',lambda r:r['status']!='OBS',259),
                ('weak_start',lambda r:r['group']=='weak_start',200)]:
                record('daily',pair,label,lambda r:r['status']=='PASS',cond)
                assert scores[-1]['replay']==expected
        if path in ('host/limits.csv','live-reference.csv'):
            record(path,pair,'passes',lambda r:r['status']=='PASS')
            assert scores[-1]['replay']==n
        if path=='host/transitions.csv':
            latency('treble',pair,'firstMs')
            for k in ('otherFrames','correctFrames','oldFrames'):
                record(path,pair,k)
            assert 'PASS 36 treble transitions'in (out/'host/host/run.log').read_text()
        if path=='dynamics/trials.csv':
            for k in ('acquired','frames','missing','wrong'):
                record('dynamics',pair,k)
            for k in ('valley_tracked','valley_n','valley_over1'):
                record('dynamics/still',pair,k,condition=lambda r:r['motion']=='still')
            for motion in sorted({r['motion'] for r in pair[0]}):
                for k in ('valley_n','valley_tracked','valley_over1'):
                    if motion!='still':
                        record('dynamics/'+motion,pair,k,condition=lambda r:r['motion']==motion)
            for k in ('settled_ms','midpoint_delay_ms'):
                latency('dynamics',pair,k)
                record('dynamics',pair,'reported_'+k,lambda r:bool(r[k]))
        if path=='dynamics/recorded.csv':
            latency('dynamics/recorded',pair,'midpoint_delay_ms')
            record('dynamics/recorded',pair,'crossed',lambda r:bool(r['midpoint_delay_ms']))
    assert json_file(out/'host/dynamics/run.json')['core_archive_sha256']==core
    rate=table(out/'host/low-rates.csv')
    previous=table(REF/'host/low-rates.csv')
    assert len(rate)==len(previous)==96
    for x,y in zip(previous,rate):
        assert all(x[k]==v for k,v in y.items() if not k.startswith('v017_'))
        if baseline:
            assert x['v016_sha256']==y['v017_sha256'] and x['v016_over']==y['v017_over']
    def over(r):
        return int(r.get('v017_over',r['v016_over']))
    record('low_rates',(previous,rate),'over_frames',over)
    record('low_rates',(previous,rate),'over_streams',lambda r:over(r)>0)
    inventories.append(dict(panel='low_rates',rows=len(rate),changed_rows=sum(
        x['v016_sha256']!=y['v017_sha256'] for x,y in zip(previous,rate,strict=True)),
        changed_tracks='',reference=digest(REF/'host/low-rates.csv'),
        replayed=digest(out/'host/low-rates.csv')))
    for p,n in [('balanced',960),('neighbors',1062),('descending',108),('synthetic',96),('phase',180),('energy',72),('pairs',80)]:
        file=out/f'field/{p}/v017.csv'
        meta=json_file(file.with_suffix('.json'))
        if p in ('balanced','neighbors','descending','pairs'):
            assert meta.get('core',meta.get('core_sha256'))==core
        if 'table_sha256'in meta:
            assert meta['table_sha256']==digest(file)
        header=list(table(file)[0])
        keys=header[:header.index('track')]
        exclude={'synthetic':'prior','descending':'established','pairs':'previous'}
        if p in exclude:keys.remove(exclude[p])
        pair=select(p,REF/f'field/controls/{p}/v016.csv',file,keys,n)
        if p=='balanced':
            families=sorted({r['family'] for r in pair[0]})
            assert len(families)==8
            for family in families:
                for k in ('acquired','sustained_other','sustained_octave'):
                    record('family/'+family,pair,k,condition=lambda r:r['family']==family)
                    assert scores[-1]['rows']==120
        if p in ('balanced','neighbors','descending'):
            for mode in ('standard','prostrong','basic'):
                latency(p+'/'+mode,pair,'stable_ms',lambda r:r['mode']==mode)
                for k in ('acquired','sustained_octave','sustained_other','sustained_third','blank','correct'):
                    if k in header:
                        record(p+'/'+mode,pair,k,condition=lambda r:r['mode']==mode)
                record(p+'/'+mode,pair,'return_after_one',lambda r:'P'in r['track'].partition('+')[2],
                       lambda r:r['mode']==mode)
                record(p+'/'+mode,pair,'return_after_three',lambda r:'P'in r['track'].partition('+++')[2],
                       lambda r:r['mode']==mode)
        elif p in ('phase','energy'):
            for label in sorted({r['expected']for r in pair[0]}):
                record(p+'/'+label,pair,'upper',lambda r:'HHH'in r['track'],lambda r:r['expected']==label)
        elif p=='pairs':
            for mode in ('standard','strong'):
                latency(p+'/'+mode,pair,'stable_ms',lambda r:r['mode']==mode)
                record(p+'/'+mode,pair,'hit',condition=lambda r:r['mode']==mode)
        else:
            for k in ('acquired','false_octave','missed_upper'):
                record(p,pair,k)
    for p,n in [('contracts',8282),('guards',400),('partners',500),('recorded',252),('shifted',252),('acoustic',2280)]:
        if p=='acoustic':
            left,right=REF/'bounds/v016.csv',out/'acoustic/v017.csv'
            assert json_file(right.with_suffix('.json'))['core']==core
            routes=table(right)
            assert len({r['pcm_sha256']for r in routes})==510
            assert len({(r['pcm_sha256'],r['route']) for r in routes})==570
            keys=15
        else:
            suffix='.csv.gz' if p=='contracts' else '.csv'
            left=REF/f'bounds/{p}-v016{suffix}'
            right=out/f'bounds/{p}-v017{suffix}'
            keys=12 if p=='contracts'else list(table(left)[0]).index('hit')
        pair=select(p,left,right,keys,n)
        if p=='contracts':
            assert pair[0]==pair[1]
            record(p,pair,'passes',lambda r:r['expected_exit']==r['observed_exit'] and r['expected_index']==r['observed_index'] and abs(float(r['expected_target'])-float(r['observed_target']))<1e-8)
            assert scores[-1]['replay']==n
        else:
            latency(p,pair,'third_ms')
            metrics=(('hit500','hit1000','off3','octave3','blank_only','off_n','blank_n','near_n')
                     if p=='acoustic' else ('hit','other3','suspect3','low3','blank'))
            for k in metrics:
                record(p,pair,k)
                if p=='acoustic':
                    for scene in ('varispeed','fixed_time','boundary'):
                        record(p+'/'+scene,pair,k,condition=lambda r:r['panel']==scene)
    for panel in ('main','extra','bass'):
        old=REF/'field/retention'/panel
        new=out/'retention'/panel
        meta=json_file(new/'capture.json')
        assert meta['core_sha256']==core
        assert digest(old/'inputs.csv')==digest(new/'inputs.csv')
        assert meta['frames_sha256']==digest(new/'frames.csv.gz')
        if baseline:
            assert meta['frames_sha256']==digest(old/'frames.csv.gz')
        frame_count={'main':30538,'extra':2934,'bass':19870}[panel]
        select('retention/'+panel,old/'frames.csv.gz',new/'frames.csv.gz',
               4 if panel=='bass' else 3,frame_count)
    tables=out/'retention/tables'
    for panel in ('main','extra'):
        pair=table(tables/(panel+'_pairs.csv'))
        assert len(pair)==(640 if panel=='main' else 56)
        for mode in ('standard','strong'):
            for goal in sorted({r['objective']for r in pair}):
                times=tuple([{'stable_ms':r[pre+'stable_ms']} for r in pair if r['mode']==mode and r['objective']==goal]
                            for pre in ('old_','new_'))
                latency('/'.join([panel,mode,goal]),times,'stable_ms')
                for k in ('hit','fast','late_correct','late_wrong','late_blank'):
                    left,right=([{'value':r[pre+k]} for r in pair if r['mode']==mode and r['objective']==goal]
                                for pre in ('old_','new_'))
                    record('/'.join([panel,mode,goal]),(left,right),k,lambda r:int(r['value']))
    bass=select('bass',tables/'v016-bass.csv',tables/'v017-bass.csv',5,108)
    assert table(REF/'field/retention/tables/bass16.csv')==bass[0]
    bass_delta=table(tables/'paired.csv')
    assert len(bass_delta)==332
    for prof in ('mic','pickup'):
        for mode in ('standard','strong'):
            sub=[r for r in bass_delta if r['profile']==prof and r['mode']==mode]
            series=tuple([{'stable_ms':r[which+'_ms']} for r in sub]for which in ('old','new'))
            latency('/'.join(['bass',prof,mode]),series,'stable_ms')
            for k in ('hit','endpoint','late_rival_lock','late_wrong_run'):
                record('/'.join(['bass',prof,mode]),bass,k,condition=lambda r:r['profile']==prof and r['mode']==mode and r['split']==r['group']=='all')
                row=scores[-1]
                row['rows']=len(sub)
                if k in ('hit','endpoint'):
                    up,down=('gain','loss') if k=='hit' else ('gained_end','lost_end')
                    row['added']=sum(int(r[up]) for r in sub)
                    row['removed']=sum(int(r[down]) for r in sub)
                else:
                    label='new_rival' if k=='late_rival_lock' else 'new_wrong'
                    row['added']=sum(int(r[label]) for r in sub)
                    row['removed']=row['v016']+row['added']-row['replay']
                assert row['replay']-row['v016']==row['added']-row['removed']

    ambient=table(out/'ambient/trials.csv')
    assert len(ambient)==232 and json_file(out/'ambient/builds.json')['v017']['core_sha256']==core
    a,b=ambient[:116],ambient[116:]
    inventories.append(dict(panel='ambient',rows=116,changed_rows=sum(
        x['trace_sha256']!=y['trace_sha256'] for x,y in zip(a,b,strict=True)),
        changed_tracks='',reference=digest(out/'ambient/v016.npz'),replayed=digest(out/'ambient/v017.npz')))
    assert all(x['version']=='v016'and y['version']=='v017' and x['pcm_sha256']==y['pcm_sha256']and x['mode']==y['mode']for x,y in zip(a,b))
    if baseline:assert all(x['trace_sha256']==y['trace_sha256']for x,y in zip(a,b))
    for k in ('voiced','hops'):
        record('background', (a,b),k,condition=lambda r:float(r['hz'])==0)
    record('tones',(a,b),'hit',condition=lambda r:float(r['hz'])>0 and r['scene']!='descent')
    record('descent',(a,b),'hit',condition=lambda r:r['scene']=='descent')
    report={'reference':OLD,'tested':core,'reference_rerun':baseline}
    if not baseline:
        for path in ('timing/builds.json','fourth/builds.json'):
            meta=json_file(out/path)
            for version,expected in [('v016',OLD),('v017',core)]:
                value=meta[version]
                assert (value['core_sha256'] if isinstance(value,dict) else value)==expected
        drivers=json_file(out/'fourth/builds.json')['v017']
        for panel in ('phase','energy'):
            assert drivers['binary_sha256']==json_file(out/f'field/{panel}/v017.json')['driver_sha256']
        assert drivers['driver_binary_sha256']==json_file(out/'field/synthetic/v017.json')['play_sha256']
        assert json_file(out/'fourth/rich/builds.json')==json_file(out/'fourth/builds.json')
        for name,count,nscenes in [('fourth',256,8),('fourth/rich',144,6)]:
            folder=out/name
            fourth=select(name,folder/'v016.csv',folder/'v017.csv',7,count)
            summary=table(folder/'results.csv')
            assert len(summary)==6*nscenes
            scenes=sorted({r['scene'] for r in fourth[0]})
            assert len(scenes)==nscenes
            for scene in scenes:
                for key in ('late_count','late_gaps'):
                    record(name+'/'+scene,fourth,key,condition=lambda r:r['scene']==scene)
            for row in summary:
                scene=row['scene']
                record(name+'/'+scene,fourth,row['metric'],condition=lambda r:r['scene']==scene)
                for old,k in [('n','rows'),('v016','v016'),('v017','replay'),
                              ('one_to_zero','removed'),('zero_to_one','added')]:
                    assert int(row[old])==scores[-1][k]
        raw=table(out/'timing/raw.csv')
        medians=table(out/'timing/median.csv')
        assert len(raw)==48 and len(medians)==16
        for row in medians:
            subset=[r for r in raw if all(row[k]==r[k] for k in ('order','version','scene'))]
            assert len(subset)==3
            for key in ('thread_pct','wall_pct'):
                assert statistics.median(float(r[key]) for r in subset)==float(row[key])
        data=json_file(out/'host/host/suites/results.json')
        assert data['core_lib_sha256']==core and data['suites_total']==20
        assert data['jni_portable']['passed'] and data['optional_fixture_checks_skipped']==19
        assert data['guarded_cutoff'] and data['no_fixtures']
        prior=json_file(REF/'host/host/suites/results.json')
        assert [r['suite'] for r in prior['suites']]==[r['suite'] for r in data['suites']]
        assert data['flags']==prior['flags']
        fail=[s for suite in data['suites'] for s in suite['lines'] if s.startswith('[FAIL]')]
        assert data['checks_failed']==len(fail)<=1 and all('Single-Core CPU Occupancy' in s for s in fail)
        assert data['active_checks_passed']+len(fail)==250
        report['gemini']={k:data[k] for k in ['active_checks_passed','checks_failed','optional_fixture_checks_skipped','suites_passed','suites_total']}
        report['gemini']['failures']=fail
        if (out/'host/repeat/results.json').exists():
            rerun=json_file(out/'host/repeat/results.json')
            assert rerun['core_lib_sha256']==core and len(rerun['suites'])==1
            report['gemini']['repeat']=[s for s in rerun['suites'][0]['lines']
                                        if 'Single-Core CPU Occupancy' in s]
            assert len(report['gemini']['repeat'])==1
    outputs={'latency.csv':csv_bytes(timing),'metrics.csv':csv_bytes(scores),'pairs.csv':csv_bytes(inventories),
             'identity.json':(json.dumps(report,indent=2)+'\n').encode()}
    if changes:outputs['changes.csv']=csv_bytes(changes)
    return outputs


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--baseline',action='store_true')
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    assert __debug__
    for name,content in compare(a.out.resolve(),a.baseline).items():
        path=a.out/name
        if a.write:path.write_bytes(content)
        else:assert path.read_bytes()==content,path
    print('Verified',a.out)
