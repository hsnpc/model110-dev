#!/usr/bin/env python3
"""Freeze a diagnostic MONO panel, compare a candidate, or run targeted source-copy experiments."""
from pathlib import Path
import csv,json,os,hashlib,subprocess,tempfile,sys,argparse,itertools,collections
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[3] if HERE.parents[1].name == "tests" else HERE.parents[1]
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def save(p,records):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def inputs(dev):
    ref=dev/'validation/v007'
    base=dev/'validation/range'
    changed={r['id'] for r in read(ref/'attribution.csv')}
    both={r['id'] for r in read(ref/'real/decay-trials.csv') if r['v006_any_octave']!=r['v007_any_octave']}
    catalog={r['id']:r for r in read(base/'catalog.csv')}
    targets=changed|both
    # Fixed additions protect the whole screened top octave and retain a small
    # deterministic reference set from each family outside known changes.
    targets |= {k for k,c in catalog.items() if not c['review'] and c['band']=='C7-C8'}
    for family in sorted({c['family'] for c in catalog.values()}):
        eligible=[k for k,c in catalog.items() if not c['review'] and c['family']==family and k not in targets]
        targets.update(sorted(eligible,key=lambda k:catalog[k]['clip_sha256'])[:5])
    native=[p for p in read(base/'native.csv') if p['id'] in targets]
    alignment=[]
    for r in read(ref/'real/alignment.csv'):
        if r['mode']!='standard':continue
        name='align_{}_{}_{}'.format(r['id'],r['rate'],r['extra_silence_ms'])
        alignment.append(dict(native[0],case=name,id=r['id'],suite='alignment',rate=r['rate'],delay_ms=r['extra_silence_ms']))
    probes=[r for r in read(base/'probes.csv') if r['id']=='orch_glockenspiel_084_single_635f89' and (r['suite']=='detune' or (r['suite']=='reference' and float(r['a4'])==440))]
    assert len(probes)==39 and len(alignment)==192 and len(changed)==274
    return native+alignment+probes,catalog

# Only non-shipping objects are linked. The original archive supplies the other units.
MODS={
    'alternate_rate':('dsp/front_end.cpp','factor_ = std::max(1, sampleRate / 12000);','factor_ = sampleRate == 48000 ? 3 : (sampleRate == 44100 ? 4 : std::max(1, sampleRate / 12000));'),
    'no_strong_boot':('mono/mono_engine.cpp','if (settlingMic && ctx_.config_.stringCount == 0','if (settlingMic && !upperOnly && ctx_.config_.stringCount == 0'),
    'inherit_floor':('mono/treble.cpp','const bool freshProbe = hop.chromaticMode','const bool freshProbe = false && hop.chromaticMode'),
    'no_extra_line':('mono/treble.cpp','const bool firstUpper = !allowConfirm','const bool firstUpper = false && !allowConfirm'),
    'no_resonance':('mono/scoring.cpp','const bool resonantLine = isMic','const bool resonantLine = false && isMic'),
    'no_attack':('mono/scoring.cpp','const bool periodicAttack = isMic','const bool periodicAttack = false && isMic'),
    'no_extra_seed':('mono/candidates.cpp','else rawPool[rawCnt++] = f;','else return;'),
}

def variant(tag,cpp,build,tmp):
    src,before,after=MODS[tag]
    s=(cpp/src).read_text()
    if s.count(before)!=1:raise RuntimeError('Expected the exact 0.0.7 source for '+tag)
    patched=tmp/(tag+'.cpp')
    patched.write_text(s.replace(before,after))
    exe=tmp/tag
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp),
                     build/'jobs.cpp',patched,build/'core.a','-lm','-pthread','-o',exe],check=True)
    return exe

def longest(seq):
    return max((len(list(it)) for v,it in itertools.groupby(seq) if v),default=0)

def metrics(row,frames):
    seq=row['track']
    # Requiring the same wrong target separates a held wrong note from a series of different ones.
    wrong=[m not in '-+' for m in seq]
    def lock(late):
        return longest([float(t) if m not in '-+' and ms>=late and float(t)>0 else 0 for ms,m,h,t in frames])
    peak=longest(wrong)
    return dict(bad3=int(peak>=3),held3=int(lock(0)>=3),late_held3=int(lock(200)>=3),
        oct3=int(longest([m if m in 'dDuU' else '' for m in seq])>=3),max_bad=peak,held=lock(0))

def archived(dev):
    ref=dev/'validation/v007'
    data={}
    for name in ['native','probes']:
        for r in read(ref/'range'/name/'trials.csv'):
            data[r['case'],r['mode']]={k:r[k] for k in ['stable','any_wrong','octave','no_output','track','first_hit_ms','late_full']}
    for r in read(ref/'real/alignment.csv'):
        k='align_{}_{}_{}'.format(r['id'],r['rate'],r['extra_silence_ms'])
        data[k,r['mode']]=dict(stable=r['stable'],any_wrong=r['any_wrong'],octave=r['any_octave'],
            no_output=r['no_output'],first_hit_ms=r['first_ok_ms'])
    return data

def execute(a):
    # Import the archived renderer and scorer directly to preserve their timing and tolerance rules.
    sys.path.insert(0,str(a.dev/'tests/range'))
    from run import batch
    plan,catalog=inputs(a.dev)
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    save(out/'plan.csv',plan)
    info=json.loads((a.build/'build.json').read_text())
    assert info['core_sha256']==sha(a.build/'core.a') and info['binary_sha256']==sha(a.build/'jobs')
    if not a.candidate:
        assert all(sha(a.app/name[2:])==digest for digest,name in (x.split('  ',1) for x in (a.dev/'validation/v007/app-files.sha256').read_text().splitlines()) if name.startswith('./app/src/main/cpp/'))
    arch=archived(a.dev)
    tags=['candidate' if a.candidate else 'stock']
    if a.experiments: tags+=list(MODS)
    meta=dict(core=info['core_sha256'],plan=sha(out/'plan.csv'),trials_per_run=2*len(plan),runs={},matching_reference=0)
    with tempfile.TemporaryDirectory() as t,ThreadPoolExecutor(a.jobs) as workers:
        for tag in tags:
            binary=a.build/'jobs' if tag in ['stock','candidate'] else variant(tag,a.app/'app/src/main/cpp',a.build,Path(t))
            dest=out/(tag+'.csv')
            rec=[]
            groups=[plan[i:i+5] for i in range(0,len(plan),5)]
            for chunk in workers.map(lambda g:batch(g,catalog,a.audio,binary),groups):
                for r,frames in chunk:
                    s=r['suite']
                    panel=s if s in ('native','alignment') else 'glock'
                    k=(r['case'],r['mode'])
                    if tag=='stock':
                        for field,val in arch[k].items():
                            if str(r[field])!=val:
                                raise ValueError((k,field,r[field],val))
                        meta['matching_reference']+=1
                    rec.append(dict(panel=panel,**{k:r[k] for k in ('case','id','instrument','note','dynamic','rate','mode','delay_ms','a4','shift','stable','no_output','any_wrong','octave','clean','late_full','first_hit_ms','third_ms','track')},**metrics(r,frames)))
            assert len(rec)==len(set((r['case'],r['mode']) for r in rec))==2*len(plan)
            save(dest,rec)
            meta['runs'][tag]=dict(binary=sha(binary),results=sha(dest))
            (out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
            print(tag,len(rec),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dev',type=Path,default=BASE/'InstrumentTuner110_Dev')
    p.add_argument('--app',type=Path,default=BASE/'InstrumentTuner110_Android')
    p.add_argument('--audio',type=Path,default=BASE/'InstrumentTuner110_RealAudio')
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--experiments',action='store_true')
    g.add_argument('--candidate',action='store_true')
    a=p.parse_args()
    if (a.out/'run.json').exists() or (a.out/'plan.csv').exists():p.error('Choose a fresh output directory')
    execute(a)
