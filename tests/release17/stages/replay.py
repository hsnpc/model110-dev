"""Trace the four preceding hops and first blank in each preselected release 16 event."""
from pathlib import Path
import argparse
import subprocess
import csv
import os
import sys
import json
import math
import gzip
import hashlib
from collections import Counter, defaultdict

DEV = Path(__file__).resolve().parents[3]
PILOT = DEV / 'validation/v017/pilot'
SOURCES = DEV / 'tests/release17/pilot'
CORE = DEV / 'validation/v016'
sys.dont_write_bytecode = True


def load(p):
    with p.open(newline='') as f:
        return list(csv.DictReader(f))


def save(p, rows):
    with p.open('w', newline='') as f:
        wr = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        wr.writeheader()
        wr.writerows(rows)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def insert(text, key, code):
    assert text.count(key) == 1, key
    return text.replace(key, code + '\n' + key)


def instrument(cpp, work, frozen):
    inventory = load(DEV / 'validation/v015/gates/coverage.csv')
    lines = (cpp / 'mono/scoring.cpp').read_text().splitlines(True)
    reasons = {}
    for row in inventory:
        n = int(row['line'])
        k = n + (26 if n >= 1252 else 14 if n > 985 else 12 if n == 983 else 14 if n == 985 else 0)
        reasons[k] = row['reason']
        f = 'seedF' if n == 143 else 'refinedHz'
        assert lines[k-1].count('continue;') == 1, k
        lines[k-1] = lines[k-1].replace('continue;', '{ traceSeed('+str(k)+', '+f+'); continue; }')
    assert len(reasons) == 43
    for k, line in enumerate(lines, 1):
        if 'dominatedByUpperFundamental = true;' in line:
            div = 'subM' if k == 524 else 'divM' if k in (622,638) else '0'
            lines[k-1] = line.replace('dominatedByUpperFundamental = true;',
                                      '{ dominatedByUpperFundamental = true; branch='+str(k)+'; divisor='+div+'; }')
    text = insert(''.join(lines), '    if (peaks.spectralRms <= 1e-9) return;', r'''
    const int debugSlot = std::atoi(std::getenv("STATE"));
    const double guide = 440.0 * std::exp2((debugSlot+7-69)/12.0);
    std::fprintf(stderr,"pass,%.8f,%.9g,%.5f,%.5f,%d\n",peaks.bin,peaks.spectralRms,lowerHz,upperHz,int(onsetActive));''')
    text = insert(text, '    double bestMultiHarmLowScore = 0.0;', r'''
    std::fprintf(stderr,"count,%zu\n",rawCnt);''')
    text = insert(text, '        const bool has1fSeed =', r'''
        int branch = 0, divisor = 0;
        auto traceSeed = [&](int code, double refined) {
            const bool nearSeed = std::abs(cents(seedF,guide)) < 50.0;
            const bool nearRefined = std::abs(cents(refined,guide)) < 50.0;
            if (!(nearSeed || nearRefined)) {
                std::fprintf(stderr,"other\n");
                return;
            }
            const auto* root = initialFit.peaks[0];
            std::fprintf(stderr,"seed,%zu,%d,%.7f,%.7f,%d,%d,%d,%d,%.5f,%d,%d\n",
                         idx, code, seedF, refined, int(nearSeed), int(nearRefined), branch, divisor,
                         root ? root->snr : 0.0, int(initialFit.snrCount), int(initialFit.coherentCount));
        };''')
    text = insert(text, '        const int stateIdx = resolveHmmStateIndex(refinedHz, matchedStr);',
                  '        traceSeed(0, refinedHz);')
    text = insert(text, '}\n\n}  // namespace model110::detail', r'''
    std::fprintf(stderr,"left,%d\n",int(outStates[debugSlot].valid));''')
    text = '#include <cstdio>\n#include <cstdlib>\n' + text
    paths = {'scoring':text}
    for i in range(4):
        text = (frozen / f'stage-{i}.cpp').read_text()
        if i == 1:
            text = insert(text, '    analyseMidrange(hop, nsdf);', r'''
    std::fprintf(stderr,"memory,%u,%d,%d,%d,%u,%.6f\n",hmm_.voicedHops_,int(hop.inAttackBlank),
                int(hop.pllSteppedPreHmm),int(lockIn_.hasPartialSurge()),pllCoastHops_,
                hmm_.logPost_[dbg]-hmm_.logPost_[0]);''')
            for stmt, label in [('mergeShortWindow(hop, bootShort);','mid'),
                                ('mergeLongWindow(hop, result, nsdf);','short'),
                                ('mergeSubBass(hop);','long')]:
                text = insert(text, '    '+stmt, '    std::fprintf(stderr,"'+label+',%d\\n",int(hop.stateObs[dbg].valid));')
        if i == 2:
            text = insert(text, '    if (!win.valid) {', r'''
    int debugSlot=std::atoi(std::getenv("STATE"));
    const auto& active=hop.stateObs[debugSlot];
    int rival=0;
    for(int k=1;k<=hop.nActiveVoices;k++){
        const auto& x=hop.stateObs[k];
        if(k!=debugSlot && x.valid && (rival==0 || x.score>hop.stateObs[rival].score))rival=k;
    }
    std::fprintf(stderr,"evidence,%.6f,%.6f,%.6f,%.6f\n",
                 hmm_.logPost_[debugSlot]-hmm_.logPost_[0],active.valid?active.score:0.0,
                 rival?hop.stateObs[rival].hz:0.0, rival?hop.stateObs[rival].score:0.0);''')
        paths[f'stage-{i}'] = text
    text = (cpp/'mono/persistence.cpp').read_text()
    text = insert(text,'    if (hmm_.isVoiced() && hmm_.voicedHops_ >= 4 && !hop.inAttackBlank', r'''
    std::fprintf(stderr,"coast,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",
                 int(hmm_.isVoiced()),int(hmm_.voicedHops_>=4),int(!hop.inAttackBlank),int(!hop.hardPluckOnset),
                 int(!hop.onsetActive),int(hop.pllSteppedPreHmm),int(hop.prePllConf >= (hop.strongMode?0.46:0.50)),
                 int(hop.prePllF0>=hop.lowerHz && hop.prePllF0<=hop.upperHz),
                 int(!lockIn_.hasPartialSurge() && pllCoastHops_<maxPllCoastHops));''')
    text = insert(text, '        if (!strongCompetingNewNote) {', r'''
        std::fprintf(stderr,"rival,%d\n",int(strongCompetingNewNote));''')
    paths['persistence'] = '#include <cstdio>\n' + text
    flags = ['g++','-std=c++17','-O3','-Werror','-Wall','-Wextra','-I'+str(cpp)]
    objects = []
    for name,text in paths.items():
        path = work / (name+'.cpp')
        obj = path.with_suffix('.o')
        path.write_text(text)
        subprocess.run(flags+['-c',path,'-o',obj],check=True)
        objects.append(obj)
    for exe,src in [('stage', DEV / 'tests/real/play.cpp'),('stage-pro', frozen / 'pro.cpp')]:
        subprocess.run(flags + [src, *objects, frozen/'core.a','-pthread','-o',work/exe], check=True)
    return reasons


def settings():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app',required=True,type=Path,help='Unmodified v0.0.16 Android project')
    p.add_argument('--cache',required=True,type=Path,help='Completed pilot scratch W')
    p.add_argument('--work',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    return p.parse_args()


def prepare():
    a = settings()
    for k, v in vars(a).items():
        setattr(a,k,v.resolve())
    a.work.mkdir(parents=True,exist_ok=True)
    a.out.mkdir(parents=True,exist_ok=True)
    cpp = a.app / 'app/src/main/cpp'
    frozen = a.cache / '16'
    for k, h in json.loads((PILOT/'run.json').read_text())['16'].items():
        assert sha((frozen/k).read_bytes()) == h
    for row in (CORE/'app-files.sha256').read_text().splitlines():
        digest,file = row.split('  ',1)
        if file.startswith('app/src/main/cpp/'):
            assert sha((a.app/file).read_bytes())==digest,file
    os.environ.update(W=str(a.cache),D=str(DEV),C=str(cpp),V=str(CORE),R=str(a.cache),RESULTS=str(a.work))
    sys.path[:0] = [str(SOURCES), str(DEV/'tests/release16')]
    import stage
    reasons = instrument(cpp,a.work,frozen)
    return a,stage,reasons


def capture(a, stage, r, index):
    c = stage.byid[r['id']]
    rate, mode, route = int(r['rate']), r['mode'], r['route']
    exe = 'stage-pro' if mode=='prostrong' else 'stage'
    profile = 'standard' if mode=='standard' else 'strong'
    args = [str(rate),profile,stage.pcm(c,rate,route),route]
    p = subprocess.run([a.work/exe,*args], check=True, capture_output=True,
                       env={**os.environ,'STATE':str(int(c['midi'])-7)})
    key = index[c['id']]
    prefix = f"{rate}-{route}-{mode}-{key//10*10:04}-16.gz"
    with gzip.open(a.cache/'streams'/prefix, 'rb') as f:
        expected = f.read().split(b'\n\n')[key%10] + b'\n'
    assert expected==p.stdout, (r['id'],expected[:160],p.stdout[:160])
    raw={int(z['sample']):z for z in csv.DictReader(p.stdout.decode().splitlines())}
    grid=sorted(raw)
    h=grid[1]-grid[0]
    center=int(r['sample'])
    assert abs(float(r['start_ms'])-1000*(center/rate-.5))<0.001
    columns = dict(stage.columns,
                   memory='voiced_hops attack_blank stepped surge coast_hops margin_in',
                   mid='after_mid',short='after_short',long='after_long',
                   evidence='margin_out own_score rival_hz rival_score',
                   coast='voiced established clear_attack clear_impact clear_onset phase_ready enough_conf in_range fresh',
                   rival='coast_rival')
    fields = ' '.join(columns.values()).split()
    frames = {}
    spectra = defaultdict(list)
    for row in csv.reader(p.stderr.decode().splitlines()):
        kind=row[0]
        if kind=='start':
            sample=int(row[1])
            cur=dict.fromkeys(fields,'')
            frames[sample]=cur
        if kind=='pass':
            spec=dict(zip('bin_hz spectral_rms lower_hz upper_hz active_onset'.split(),row[1:],strict=True))
            spec.update(considered=0,unrelated=0,survived=0,seed_rows=[])
            spectra[sample].append(spec)
        elif kind=='count':
            spec['considered']=int(row[1])
        elif kind=='other':
            spec['unrelated']+=1
        elif kind=='left':
            spec['survived']=int(row[1])
        elif kind=='seed':
            keys='seed_index exit_line seed_hz refined_hz seed_near refined_near branch multiple root_snr snr_count coherent_count'
            spec['seed_rows'].append(dict(zip(keys.split(),row[1:],strict=True)))
        else:
            cur.update(zip(columns[kind].split(),row[1:],strict=True))
    first=frames[center]
    for k in stage.fields:
        assert first[k]==r[k],(k,first[k],r[k])
    assert stage.phase(first)==r['phase']
    event={k:r[k]for k in 'id family note rate route mode start_ms phase'.split()}
    measurements=[]; passes=[]; seeds=[]
    for dh in range(-4,1):
        sample=center+dh*h
        x=frames[sample]
        measured=raw[sample]
        e=dict(event,hop=dh,ms=round(1000*(sample/rate-.5),4))
        aim=440*2**((int(c['midi'])-69)/12)
        hz=float(measured['hz'])
        close=bool(int(measured['tracked'])) and abs(1200*math.log2(hz/aim))<50.0
        if -3<=dh<=-1: assert close
        if dh==0: assert not int(measured['tracked'])
        matched=[]
        for j,s in enumerate(spectra[sample]):
            sig=dict(e,slot=j+1)
            ss=s['seed_rows']
            assert s['considered']==s['unrelated']+len(ss), (s,e)
            passes.append(dict(**sig, **{k:v for k,v in s.items() if k!='seed_rows'},matching=len(ss)))
            for row in ss:
                seeds.append(dict(**sig,**row))
                if row['refined_near']=='1':matched.append(row)
        codes=Counter(y['exit_line'] for y in matched)
        route_codes=' '.join(f'{k}:{v}'for k,v in sorted(codes.items()))
        no_obs=sum(z['survived'] for z in spectra[sample])
        status='skip'
        if x['merged']:
            if x['merged']=='1':status='merged'
            elif no_obs:status='scored_unmerged'
            elif '0'in codes:status='scored_filtered'
            elif codes:status='scoring_exit'
            elif not any(z['considered']for z in spectra[sample]):status='empty_pool'
            elif any(z['seed_rows'] for z in spectra[sample]):status='refined_away'
            else:status='no_seed'
        measurements.append(dict(**e,tracked=measured['tracked'],measured_hz=measured['hz'],near=int(close),
                                 status=status,pass_count=len(spectra[sample]),pass_with_candidate=no_obs,
                                 exits=route_codes,**x))
    return measurements,passes,seeds


def capture_all(a,stage,reasons):
    events=load(PILOT/'stages.csv')
    assert len(events)==300
    index={c['id']:i for i,c in enumerate(stage.catalog)}
    assert len(index)==3247
    marks=[]; passes=[]; seeds=[]
    for number,event in enumerate(events,1):
        m,p,s=capture(a,stage,event,index)
        marks.extend(dict(event=number,**r)for r in m)
        passes.extend(dict(event=number,**r)for r in p)
        seeds.extend(dict(event=number,**r)for r in s)
        if number%50==0:
            print('Verified',number,'events',flush=True)
    save(a.out/'history.csv',marks)
    save(a.out/'passes.csv',passes)
    save(a.out/'seeds.csv',seeds)
    save(a.out/'codes.csv',[dict(line=k,reason=v)for k,v in reasons.items()])
    assert len(marks)==1500
    print(Counter(r['status']for r in marks if r['hop']==0 and r['phase']=='no_candidate'))


if __name__ == '__main__':
    capture_all(*prepare())
