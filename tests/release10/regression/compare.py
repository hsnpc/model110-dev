"""Pair release outputs to frozen reference records by trial and sample."""
import argparse
from collections import defaultdict
import csv
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

DEV=Path(__file__).resolve().parents[3]
TEST=DEV/'tests'
# Default to the original release-10 comparison. Later releases can replay the
# same scoring rules against an expanded reference in a scratch directory.
PREVIOUS=int(os.environ.get('REGRESSION_REFERENCE', '9'))
BEFORE,AFTER=(f'{v:03}' for v in (PREVIOUS,PREVIOUS+1))
REF,CAND='v'+BEFORE,'v'+AFTER
BASE=Path(os.environ.get('REGRESSION_BASE', DEV/'validation'/REF/'regression'))
SUPPLEMENT=BASE.parent/'supplementary' if PREVIOUS==9 else BASE
APP=Path(os.environ['APP'])
BIN=Path(os.environ['BIN'])
OLD=Path(os.environ['OLD_BIN'])
OUT=Path(os.environ['OUT'])
JOBS=int(os.environ.get('JOBS','1'))
sys.path.insert(0,str(TEST/'release8'))
from guards import rows, digest
from check_guards import PANELS, summarize

def load(path):
    spec=importlib.util.spec_from_file_location(path.stem,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def save(path,values):
    path.write_text(json.dumps(values,indent=2)+'\n')

def write(path,records,header=None):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=header or list(records[0]))
        w.writeheader();w.writerows(records)

def payload(path):
    if path.suffix!='.gz':return digest(path)
    with gzip.open(path,'rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1<<20),b''):
            h.update(b)
        return h.hexdigest()

def fingerprints(before,after,names):
    out={}
    for name in names:
        a,b=payload(before/name),payload(after/name)
        out[name]={REF:a,CAND:b,'same':a==b}
    return out

def high_groups(info):
    midi=int(info['midi'])
    yield 'screened'
    if 84<=midi<=108:
        yield 'C6-C8'
        yield 'C6-E7' if midi<=100 else 'F7-C8'
        if midi in (84,85):yield 'C6-C#6'
        if midi in (92,104):yield 'G#6' if midi==92 else 'G#7'
        if info['instrument'] in ('Piano','KawaiUpright','FeltUpright'):
            yield 'piano C6-C8'
    if 60<=midi<=70:yield 'C4-Bb4'
    if 12<=midi<36:yield 'below C2'
    yield 'family/'+info['family']
    yield 'band/'+info['band']
    yield 'instrument/'+info['instrument']

def third_flags(folder,data):
    # Flags relative to the existing rendered target. Never infer a correct pitch
    # from the output being evaluated, including on overlapping notes.
    for row in data.values():
        row.update(third_up=0,third_down=0)
    with gzip.open(folder/'frames.csv.gz','rt') as inp:
        for frame in csv.DictReader(inp):
            if frame['status']!='x':continue
            row=data[frame['case'],frame['mode']]
            ratio=float(frame['hz'])/float(row['aim_hz'])
            if abs(1200*math.log2(ratio/3.0))<50:row['third_up']+=1
            if abs(1200*math.log2(ratio*3.0))<50:row['third_down']+=1

def metrics(before,after):
    before,after=list(before),list(after)
    values={}
    for version,records in [(BEFORE,before),(AFTER,after)]:
        for flag in ['stable','clean','no_output','wrong_only','any_wrong','octave','held3','oct3','late_full']:
            values[flag+'_'+version]=sum(int(r[flag]) for r in records)
        for flag in ('third_up','third_down'):
            values[flag+'_cases_'+version]=sum(r[flag]>0 for r in records)
            values[flag+'_frames_'+version]=sum(r[flag] for r in records)
        frames=''.join(r['track'] for r in records)
        values['frames_'+version]=len(frames)
        values['missing_'+version]=frames.count('-')
        values['wrong_'+version]=len(frames)-frames.count('-')-frames.count('+')
        values['correct_'+version]=frames.count('+')
        times=[float(r['first_hit_ms']) for r in records if r['first_hit_ms']]
        values['first_hit_p50_ms_'+version]=round(statistics.median(times),3) if times else ''
        values['first_hit_p95_ms_'+version]=round(statistics.quantiles(times,n=20,method='inclusive')[-1],3) if len(times)>1 else ''
    pairs=list(zip(before,after,strict=True))
    for field in ('stable','clean','no_output','held3','octave','wrong_only'):
        values[field+'_added']=sum(int(b[field])<int(c[field]) for b,c in pairs)
        values[field+'_removed']=sum(int(b[field])>int(c[field]) for b,c in pairs)
    for field in ('third_up','third_down'):
        values[field+'_added']=sum(b[field]==0 and c[field]>0 for b,c in pairs)
        values[field+'_removed']=sum(b[field]>0 and c[field]==0 for b,c in pairs)
    values['changed_trace']=sum(b['track']!=c['track'] for b,c in pairs)
    values['wrong_to_blank']=sum(i not in '+-' and j=='-' for b,c in pairs for i,j in zip(b['track'],c['track'],strict=True))
    values['correct_to_blank']=sum(i=='+' and j=='-' for b,c in pairs for i,j in zip(b['track'],c['track'],strict=True))
    values['correct_to_wrong']=sum(i=='+' and j not in '+-' for b,c in pairs for i,j in zip(b['track'],c['track'],strict=True))
    if PREVIOUS>=10:
        def transitions(old,new):
            return sum(old(p) and new(q) for b,c in pairs for p,q in zip(b['track'],c['track'],strict=True))
        wrong=lambda x:x not in '+-'
        blank=lambda x:x=='-'
        correct=lambda x:x=='+'
        values.update(blank_to_wrong=transitions(blank,wrong),blank_to_correct=transitions(blank,correct),
                      wrong_to_correct=transitions(wrong,correct))
        for field in ('any_wrong','oct3','late_full'):
            values[field+'_added']=sum(int(b[field])<int(c[field]) for b,c in pairs)
            values[field+'_removed']=sum(int(b[field])>int(c[field]) for b,c in pairs)
    return values

def frame_changes(before,after,part):
    with gzip.open(before/'frames.csv.gz','rt') as old, gzip.open(after/'frames.csv.gz','rt') as current:
        previous=csv.DictReader(old)
        candidate=csv.DictReader(current)
        assert previous.fieldnames==candidate.fieldnames
        keys=['case','mode','ms']
        values=['status','hz','target_hz']
        fields=keys+[key+'_'+tag for key in values for tag in (BEFORE,AFTER)]
        changed=[]
        for b,a in zip(previous,candidate,strict=True):
            if b==a:continue
            assert all(b[k]==a[k] for k in keys)
            item={k:b[k] for k in keys}
            for k in values:
                item[k+'_'+BEFORE]=b[k]
                item[k+'_'+AFTER]=a[k]
            changed.append(item)
    write(OUT/(part+'-changed-frames.csv'),changed,fields)

def compare_range(part):
    cmp=load(TEST/'range8/compare.py')
    baseline=BASE/'range'/part
    current=OUT/'range'/part
    clips={c['id']:c for c in rows(BASE/'range/catalog.csv')}
    if part in ('native','probes'):
        assert digest(BASE/'range'/(part+'.csv'))==digest(OUT/'range'/(part+'.csv'))
        assert json.loads((current/'run.json').read_text())['core_sha256']==digest(BIN/'core.a')
    old,new=cmp.measured(baseline),cmp.measured(current)
    assert set(old)==set(new)
    third_flags(baseline,old)
    third_flags(current,new)
    groups=defaultdict(list)
    changed=[]
    for k,b in old.items():
        a=new[k]
        assert b['frame_ms']==a['frame_ms']
        assert all(b[f]==a[f] for f in cmp.browser.INPUT_FIELDS)
        group=['raw']
        if part=='native' and not clips[b['id']]['review']:
            group.extend(high_groups(clips[b['id']]))
        if part=='probes':
            group.append(b['suite'])
            if 84<=int(clips[b['id']]['midi'])<=108:group.append('C6-C8 nominal')
        if part=='controlled':group.append('locked' if int(b['lock']) else 'auto')
        for item in group:groups[item,b['mode']].append((b,a))
        if a!=b:
            changed.append({'case':b['case'],'mode':b['mode'],'note':b['note'],'instrument':b['instrument'],
                            'track'+BEFORE:b['track'],'track'+AFTER:a['track'],
                            'acquired'+BEFORE:b['stable'],'acquired'+AFTER:a['stable']})
    summary=[]
    for (group,mode),pairs in sorted(groups.items()):
        result=dict(group=group,mode=mode,n=len(pairs),**metrics(*zip(*pairs)))
        summary.append(result)
        if group in ('raw','screened','C6-C8','piano C6-C8','C6-C#6','F7-C8','C6-C8 nominal'):
            print(group,mode,len(pairs),'acquired',result['stable_'+BEFORE],result['stable_'+AFTER],'losses',result['stable_removed'],
                  'new octaves',result['octave_added'],'new blanks',result['no_output_added'],'changed tracks',result['changed_trace'])
    write(OUT/(part+'-summary.csv'),summary)
    write(OUT/(part+'-changes.csv'),changed,['case','mode','note','instrument','track'+BEFORE,'track'+AFTER,'acquired'+BEFORE,'acquired'+AFTER])
    print('changed rows',len(changed))
    frame_changes(baseline,current,part)
    save(current/'comparison.json',fingerprints(baseline,current,['trials.csv','frames.csv.gz']))

def edges():
    edge=load(TEST/'edges/edge.py')
    records=[{k:v for k,v in r.items() if k!='variant'} for r in
             rows(BASE/'edges/trials.csv') if r['variant']==REF]
    with tempfile.TemporaryDirectory() as t:
        work=Path(t)
        baseline,current=work/'stock',work/CAND
        baseline.mkdir();current.mkdir()
        offset=0
        for group,count in edge.GROUPS.items():
            edge.write(baseline/(group+'.csv'),records[offset:offset+count])
            offset+=count
        assert offset==len(records)
        (current/'src').symlink_to(APP/'app/src/main/cpp')
        (current/'core.a').symlink_to(BIN/'core.a')
        exe=edge.link(current)
        def test(group):
            with (current/(group+'.csv')).open('w') as f:
                subprocess.run([exe,group],stdout=f,check=True)
            print('Finished',group,flush=True)
        with ThreadPoolExecutor(JOBS) as pool:list(pool.map(test,edge.GROUPS))
        edge.BUILDS=['stock',CAND]
        out=OUT/'edges'
        edge.compare(work,out,{REF:dict(trials=digest(BASE/'edges/trials.csv')),
                               CAND:dict(archive=digest(BIN/'core.a'))})
        for name in ('trials.csv','summary.csv'):
            p=out/name
            data=rows(p)
            for r in data:
                if r['variant']=='stock':r['variant']=REF
            write(p,data)

def poly():
    parity=load(TEST/'parity/compare.py')
    out=OUT/'poly';out.mkdir(exist_ok=True)
    cxx=os.getenv('CXX','g++')
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp)
        obj=work/'frames.o'
        subprocess.run([cxx,'-std=c++17','-O3','-Wall','-Wextra','-Werror',
                        '-I'+str(APP/'app/src/main/cpp'),
                        TEST/'parity/frames.cpp','-c','-o',obj],check=True)
        fields,old,b=parity.run(cxx,obj,OLD/'core.a',REF,work,work)
        f,new,n=parity.run(cxx,obj,BIN/'core.a',CAND,work,work)
        assert fields==f
        old=[r for r in old if r['mode']=='1']
        new=[r for r in new if r['mode']=='1']
        delta=parity.changes(fields,old,new)
        result={REF:b,CAND:n,'poly_rows_before':len(old),'poly_rows_after':len(new),**delta}
        result['passed']=bool(len(old)==len(new)==232 and not delta['different_rows'] and not b['errors'] and not n['errors'])
        for name,data in [(REF,old),(CAND,new)]:
            with (out/(name+'.tsv')).open('w',newline='') as fp:
                w=csv.DictWriter(fp,fieldnames=fields,delimiter='\t')
                w.writeheader();w.writerows(data)
        save(out/'summary.json',result)
        print('Identical POLY',result['passed'])
        assert result['passed']

def legacy():
    cmp=load(TEST/'range8/legacy.py')
    decay=load(TEST/'release/decay.py')
    old=BASE/'real'
    new=OUT/'real'
    cmp.BASE=old
    def rename(k):
        return k[:-2]+'_'+BEFORE if k.endswith('_7') else k[:-2]+'_'+AFTER if k.endswith('_8') else k
    write(new/'changes.csv',[{rename(k):v for k,v in row.items()} for part in ('trials','alignment','handoff') for row in cmp.grouped(new,part)])
    keep={r['id'] for r in rows(DEV/'validation/real/clips.csv') if float(r['available_ms'])>=1000}
    keep-={r['id'] for r in rows(old/'review.csv')}
    before,after=decay.results(old,keep),decay.results(new,keep)
    assert before.keys()==after.keys() and len(before)==8*len(keep)==5016
    groups=defaultdict(list)
    trials=[]
    for k in sorted(before):
        assert [r[0] for r in before[k]]==[r[0] for r in after[k]]
        row=dict(zip(('stage','rate','mode','id'),k),frames=len(before[k]))
        for tag,data in [(REF,before),(CAND,after)]:
            seq=[r[1] for r in data[k]]
            assert set(seq)<=set(decay.CODES)
            row.update({tag+'_correct':seq.count('correct'),tag+'_missing':seq.count('missing'),
                        tag+'_wrong':len(seq)-seq.count('correct')-seq.count('missing'),
                        tag+'_octave':sum(v in decay.CODES[2:6] for v in seq),
                        tag+'_all_correct':int(len(seq)==seq.count('correct'))})
        trials.append(row);groups[k[:3]].append(row)
    totals=[]
    for k,group in groups.items():
        rec=dict(stage=k[0],rate=k[1],mode=k[2],clips=len(group))
        for f in list(group[0])[4:]:
            rec[f]=sum(r[f] for r in group)
        totals.append(rec)
    write(new/'decay-trials.csv',trials)
    write(new/'decay.csv',totals)
    save(new/'exact.json',fingerprints(old,new,['trials.csv','frames.csv.gz','alignment.csv','handoff.csv','handoff-frames.csv','review.csv','continuity-trials.csv']))

def summary():
    report={REF:summarize(BASE),CAND:summarize(OUT),'paired':{}}
    details=[]
    for panel,(count,n) in PANELS.items():
        def indexed(root):
            data=rows(root/(panel+'.csv'))
            rec={tuple(r.values())[:count]:r for r in data}
            assert len(rec)==len(data)==n
            return rec
        before,after=indexed(BASE),indexed(OUT)
        assert before.keys()==after.keys()
        report['paired'][panel]=dict(rows=n,changed=sum(before[k]!=after[k] for k in before))
        for k,b in before.items():
            assert b.keys()==after[k].keys()
            for field,v in b.items():
                if v!=after[k][field]:
                    details.append({'panel':panel,'trial':'|'.join(k),'field':field,REF:v,CAND:after[k][field]})
    write(OUT/'guard-changes.csv',details,['panel','trial','field',REF,CAND])
    sha=digest(BIN/'core.a')
    assert report[CAND]['core_sha256']==sha
    assert json.loads((OUT/'edges/run.json').read_text())['builds'][CAND]['archive']==sha
    assert json.loads((OUT/'dynamics/run.json').read_text())['core_archive_sha256']==sha
    ref,new=[{tuple(r[k] for k in ('group','rate','ref','midi','detune','shape','route','seed','mode','input_hz')):
                {k:v for k,v in r.items() if k not in ('variant','cpu_ms')}
                for r in rows(OUT/'edges/trials.csv') if r['variant']==ver} for ver in (REF,CAND)]
    assert ref.keys()==new.keys() and len(ref)==1432
    report['paired']['edges']=dict(rows=len(ref),changed=sum(ref[k]!=new[k] for k in ref))
    old=rows(SUPPLEMENT/f'overtones{BEFORE}.csv')
    current=rows(OUT/f'overtones{AFTER}.csv')
    assert len(old)==len(current)==128
    report['paired']['overtones']=dict(rows=len(old),changed=sum(b!=a for b,a in zip(old,current)))
    trials=rows(OUT/'strikes.csv')
    prior=rows(SUPPLEMENT/'strikes.csv')
    assert len(trials)==len(prior)==108
    for b,a in zip(prior,trials):
        assert all(b[f]==a[f] for f in ('rate','index','scene','mode','hz')) and b['candidate_track']==a['base_track']
    report['paired']['strikes']=dict(rows=len(trials),changed=sum(r['base_track']!=r['candidate_track'] for r in trials))
    report['supplementary']={}
    for tag,table,tr in [(REF,old,'base_track'),(CAND,current,'candidate_track')]:
        report['supplementary'][tag]=dict(
            upper_attacks=sum(int(r['acquired']) for r in table if r['scenario']=='upper_attack'),
            false_upper=sum(int(r['any_high']) for r in table if r['scenario']!='upper_attack'),
            strikes=sum('+++' in r[tr] for r in trials if r['scene']=='strike'),
            false_clicks=sum('x' in r[tr] for r in trials if r['scene']=='click'),
            lower_acquired=sum('+++' in r[tr] for r in trials if r['scene']=='partial'))
    parity=json.loads((OUT/'poly/summary.json').read_text())
    assert parity[CAND]['archive_sha256']==sha
    report['poly_passed']=parity['passed']
    save(OUT/'guard-summary.json',report)
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=('poly','edges','summary','native','probes','controlled','legacy'))
    stage=p.parse_args().stage
    if OUT==BASE or BASE in OUT.parents:raise ValueError('Keep baseline immutable')
    for folder in [OLD,BIN]:
        meta=json.loads((folder/'build.json').read_text())
        assert digest(folder/'core.a')==meta['core_sha256']
        assert digest(folder/'jobs')==meta['binary_sha256']
    if stage in ('native','probes','controlled'):compare_range(stage)
    else:{'poly':poly,'edges':edges,'summary':summary,'legacy':legacy}[stage]()
