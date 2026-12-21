"""Pair native MONO field replays against the frozen v0.0.14 archives."""
import argparse
import hashlib
import io
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import check_output

import numpy as np

DEV = Path(__file__).resolve().parents[3]
REF = DEV / 'validation/v014'
sys.path.insert(0, str(DEV / 'tests/release14/field'))
import capture as latest
import score as recent

# The older field scorer has its own capture module and clock offsets.
del sys.modules['capture'], sys.modules['score']
sys.path.insert(0, str(DEV / 'tests/release14/legacy'))
import records as legacy
import score as early
sys.path.insert(0, str(DEV / 'tests/release13'))
import register as old_register

read, save, digest, check = latest.read, latest.save, latest.digest, latest.check
OLD = ('2599', '2602', '2603')
NEW = ('2607', '2608')
PADS = (0, 1024, 2048, 256, 512, 768, 1280, 1536, 1792)
PCM = {'2607':'7.f32', '2608':'8.f32', '2599':'99.f32', '2602':'02.f32', '2603':'03.f32'}

def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_reference():
    latest.verify_inputs()
    legacy.verify_inputs()
    kalimba = DEV/'tests/release12/kalimba'
    for row in (kalimba/'frozen.sha256').read_text().splitlines():
        h,name = row.split()
        check(digest(kalimba/name)==h, '2599 metadata changed')
    inventory = {}
    for line in (REF/'checksums.sha256').read_text().splitlines():
        h, path = line.split('  ',1)
        inventory[DEV/path] = h
    for folder, keys in [('field',('v014-primary','v014-stress')),('legacy/raw',OLD)]:
        for key in keys:
            for suffix in ('.npz','.csv'):
                path = REF/folder/(key+suffix)
                check(digest(path)==inventory[path], 'Changed baseline ' + key)



def cases(group):
    if group == 'stable':
        return [latest.Trial('2607',mode,1792) for mode in ('prostrong','basic')]
    if group == 'tines':
        return [x for x in latest.trials('stress') if x.region in ('K20','K37')
                and x.protocol=='fresh' and x.pad in (0,1024,2048)]
    if group == 'smoke':
        return [x for x in latest.trials('stress') if x.protocol == 'aligned' and x.pad == 0]
    if group == 'cuts':
        return [x for x in latest.trials('stress')
                if x.protocol in ('fresh','aligned','trim') and x.pad in (0,1024,2048)]
    if group == 'stress':
        return list(latest.trials('stress'))
    tests = []
    for pad in PADS[:1] if group in ('quick','check') else (PADS[:3] if group=='first3' else PADS):
        if group != 'legacy':
            for clip in NEW:
                for mode in latest.MODES[:3] if group == 'quick' else latest.MODES:
                    tests.append(latest.Trial(clip,mode,pad))
        if group in ('full', 'legacy', 'check', 'first3'):
            for clip in OLD:
                for mode in legacy.MODES:
                    tests.append(legacy.Trial(clip,mode,pad))
    return tests


def reference(selected):
    recent_cases = [x for x in selected if x.clip in NEW]
    refs = {}
    if recent_cases:
        panel = 'stress' if recent_cases[0].protocol != 'full' else 'primary'
        base = REF / 'field' / ('v014-' + panel)
        index = {r['trace']: r['stdout_sha256'] for r in read(base.with_suffix('.csv'))}
        with np.load(base.with_suffix('.npz'),allow_pickle=False) as f:
            for case in recent_cases:
                data = f[case.key]
                latest.validate(case,data)
                check(sha(latest.native_bytes(data)) == index[case.key], case.key)
                refs[case] = case.clock(), data, index[case.key]
    if any(x.clip in OLD for x in selected):
        baseline = legacy.baseline()
        for clip in OLD:
            raw = REF / 'legacy/raw'
            _, restored = legacy.restore(raw, clip, baseline)
            index = {r['trace']:r['stdout_sha256'] for r in read(raw / (clip+'.csv'))}
            for case in selected:
                if case.clip == clip:
                    refs[case] = legacy.clock(case), restored[case][:,None], index[case.key]
    check(set(refs) == set(selected),'Incomplete references')
    return refs


def projection(case, data):
    if case.clip in NEW:
        return latest.native_bytes(data)
    return data[:,0].astype('<f8').tobytes()


def capture(args,selected,refs):
    play = args.play.resolve()
    before = digest(play)
    sources = {}
    for clip in {c.clip for c in selected}:
        x = args.pcm / PCM[clip]
        expect = latest.SOURCES[clip]['pcm_sha256'] if clip in NEW else legacy.INPUTS[clip][1]
        check(digest(x) == expect, 'PCM mismatch ' + clip)
        sources[clip] = np.memmap(x, dtype='<f4',mode='r')
    cache = args.cache / before
    cache.mkdir(exist_ok=True,parents=True)

    def run(case):
        t, old, base_id = refs[case]
        file = cache / (case.key+'.csv')
        if not file.exists():
            audio = sources[case.clip]
            start, stop, pad = (0,len(audio),case.pad) if case.clip in OLD else case.samples
            mode = 'basic' if case.mode == 'strong' else case.mode
            part = audio[start:stop]
            if case.db:
                part = part * np.float32(10 ** (case.db / 20))
            with tempfile.NamedTemporaryFile(suffix='.f32') as pcm:
                pcm.write(bytes(4 * pad))
                pcm.write(part.tobytes())
                pcm.flush()
                raw = check_output([play, '48000', mode, pcm.name])
            with tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
                tmp.write(raw)
            Path(tmp.name).replace(file)
        raw = file.read_bytes()
        y = np.loadtxt(io.BytesIO(raw), delimiter=',',skiprows=1)
        check(y.shape == (len(t),10) and np.isfinite(y).all(), case.key)
        check(np.array_equal(y[:,0],1144*np.arange(1,len(t)+1)),case.key)
        check(np.array_equal(y[:,1], y[:,2]>0) and (y[:,2]>=0).all(), case.key)
        check(latest.native_bytes(y) == raw,case.key)
        # Legacy streams stored six-field hashes and a pitch-only archive.
        if case.clip in OLD:
            output = legacy.native_bytes(y[:,:6])
            new = y[:,2:3]
        else:
            output = raw
            new = y
        idx = np.flatnonzero((old != new).any(axis=1))
        check(sha(output) != base_id or not len(idx), 'Inconsistent baseline')
        rec = dict(trace=case.key,hops=len(t),columns=new.shape[1],changed_rows=len(idx),
                   original_sha256=base_id,observed_sha256=sha(output),same_csv=int(sha(output)==base_id),
                   retained_sha256=sha(projection(case,new)),driver_sha256=before)
        if case.clip == '2608' and case.protocol == 'full':
            h = next(w for w in recent.WINDOWS if w['window']=='H134')
            measures = [recent.window(recent.region_status(t,z,h))['suspect'] for z in [old,new]]
            print(case.key,'changed',len(idx),'H134',*measures, flush=True)
        elif case.clip == '2607' and case.protocol == 'full':
            f = [sum(recent.strike(t,z,i)['strict'] for i,r in enumerate(recent.LABELS)
                     if int(r['certain']) and not int(r['repeat'])) for z in [old,new]]
            print(case.key,'changed',len(idx),'hits',*f, flush=True)
        elif len(idx) or case.clip in OLD:
            print(case.key,'changed',len(idx),flush=True)
        return rec, np.column_stack([idx,new[idx]])

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(run,selected))
    check(digest(play)==before, 'Driver changed during capture')
    args.out.mkdir(parents=True,exist_ok=True)
    save(args.out/'streams.csv',[r[0] for r in results])
    np.savez_compressed(args.out/'changes.npz',**{r['trace']:z for r,z in results})


def restore(root,selected,refs):
    rows = read(root/'streams.csv')
    check([r['trace'] for r in rows] == [c.key for c in selected],'Manifest order')
    check(len({r['driver_sha256'] for r in rows}) == 1,'Multiple drivers')
    pairs = {}
    with np.load(root/'changes.npz',allow_pickle=False) as f:
        check(f.files==[x.key for x in selected],'Archive inventory')
        for case,r in zip(selected,rows):
            t, a, ref_id = refs[case]
            check(ref_id == r['original_sha256'] and a.shape == (int(r['hops']), int(r['columns'])),case.key)
            b = a.copy()
            patch = f[case.key]
            check(patch.shape==(int(r['changed_rows']),a.shape[1]+1),case.key)
            b[patch[:,0].astype(int)] = patch[:,1:]
            check(np.array_equal(np.flatnonzero((a!=b).any(axis=1)),patch[:,0]),case.key)
            check(np.isfinite(b).all() and sha(projection(case,b)) == r['retained_sha256'],case.key)
            if case.clip in NEW:
                latest.validate(case,b)
                check(r['observed_sha256']==r['retained_sha256'],case.key)
            check(int(r['same_csv'])==int(ref_id == r['observed_sha256']),case.key)
            pairs[case] = (t,a,b)
    return pairs


def write(out,name,rows,first=13):
    if rows:
        tags = {'_'+str(first):'_14','_'+str(first+1):'_15'}
        fmt = lambda k: k[:-3]+tags.get(k[-3:],k[-3:])
        save(out / (name+'.csv'),[{fmt(k):v for k,v in r.items()} for r in rows])


def changed(rows,first=13):
    a,b = '_'+str(first),'_'+str(first+1)
    return [r for r in rows if any(r[k]!=r[k[:-3]+b] for k in r if k.endswith(a))]


def latest_score(out,pairs):
    p = {c:v for c,v in pairs.items() if c.clip in NEW}
    old = {c:(t,a) for c,(t,a,b) in p.items()}
    new = {c:(t,b) for c,(t,a,b) in p.items()}
    sc = recent.scores(old,new)
    for key, method, src in [('register',recent.register,'register_detail'),
                             ('attacks',recent.attacks,'strikes'),('tuning',recent.tuning,'motions'),
                             ('bands',recent.bands,'windows'),('strobe',recent.strobe,'harmonics')]:
        write(out,key,method(sc[src]))
    for name in ('register_detail','strikes','motions','windows','harmonics'):
        write(out,name+'_changed',changed(sc[name]))
    write(out,'substitutions',[r for r in sc['substitutions'] if r['source']!=r['result']])
    clear = [r for r in sc['strikes'] if r['certain'] and not r['repeat']]
    labels = recent.attacks(clear,True)
    write(out,'labels',labels)
    consistency = []
    for info,part in recent.groups(labels):
        result = dict(**info,strikes=len(part))
        for v in ('_13','_14'):
            result['all'+v] = sum(r['strict'+v]==r['trials'] for r in part)
            result['none'+v] = sum(r['strict'+v]==0 for r in part)
        consistency.append(result)
    write(out,'consistency',consistency)
    if any(c.protocol == 'full' for c in p):
        print('Recent clear hits', [(r['mode'],r['strict_13'],r['strict_14']) for r in recent.attacks(clear)
                              if r['subset']=='clear' and r['protocol']=='full'])
        print('Timely turns',[(r['mode'],r['timely_13'],r['timely_14']) for r in recent.tuning(sc['motions'])
                         if r['protocol']=='full'])
    else:
        print('Changed rows', sum(r['changed'] for r in sc['differences']))


def older_score(out,pairs):
    old = {c:(t,a[:,0]) for c,(t,a,b) in pairs.items() if c.clip in ('2602','2603')}
    new = {c:(t,b[:,0]) for c,(t,a,b) in pairs.items() if c.clip in ('2602','2603')}
    a,b,c = early.scores(old)
    x,y,z = early.scores(new)
    for key, rows, method in [('attacks',early.pair(a,x,'strict'),early.strikes_summary),
                              ('tuning',early.pair(b,y,'crossed'),early.turns_summary),
                              ('windows',early.pair(c,z,'frames'),early.windows_summary)]:
        write(out,'legacy_'+key,method(rows),12)
        write(out,'legacy_'+key+'_changed',changed(rows,12),12)
    totals = []
    review = []
    for clip,labels in [('2602',early.LABELS),('2599',read(DEV/'tests/release12/kalimba/attacks.csv'))]:
        for mode in legacy.MODES:
            data = []
            for case,(t,a,b) in pairs.items():
                if case.clip!=clip or case.mode!=mode:
                    continue
                prior = []
                for r in labels:
                    start,stop,f = (float(r[k]) for k in ('onset_s','next_s','guide_hz'))
                    left,right = np.searchsorted(t,[start,min(stop,start+.5)])
                    x,y = [old_register.evidence(h[left:right,0],f,prior) for h in (a,b)]
                    for field,value in zip((x,y),(a,b)):
                        ok = recent.near(value[left:right,0],f)
                        _,hit = recent.runs(ok)
                        field['time'] = round((t[left+hit[0]+2]-start)*1000,4) if len(hit) else ''
                    info = dict(clip=clip,mode=mode,pad=case.pad,onset_s=start,note=r['note'],
                                hops=int(right-left))
                    row = recent.pair(info,x,y)
                    if x != y:
                        review.append(row)
                    data.append(row)
                    prior = [f,*prior[:2]]
            row = dict(clip=clip,mode=mode,trials=len(data),hops=sum(r['hops'] for r in data),
                       **recent.stats(data,[k for k in x if k!='time']))
            for key in ('strict','sustained_octave','sustained_divisor'):
                for change,number in recent.changed(data,key).items():
                    row[key+'_'+change] = number
            row.update(recent.distribution(data,'time','strict'))
            totals.append(row)
    write(out,'legacy_register',totals)
    write(out,'legacy_register_changed',review)
    print('Older strict hits',[(r['clip'],r['mode'],r['strict_13'],r['strict_14']) for r in totals])


def score(path, pairs):
    path.mkdir(exist_ok=True,parents=True)
    if any(c.clip in NEW for c in pairs):
        latest_score(path,pairs)
    if any(c.clip in OLD for c in pairs):
        older_score(path,pairs)


def protections(out):
    """Compare predeclared thresholds after pairing and identifying the release columns."""
    tables = {name:read(out/(name+'.csv')) for name in
              ('attacks','consistency','register','tuning','bands','legacy_register','legacy_tuning')}
    checks = []
    for mode in latest.MODES[:3]:
        def find(name, **filters):
            row, = [r for r in tables[name] if r['mode']==mode and
                    all(r[k]==v for k,v in filters.items())]
            return row

        def test(label, old, new, op, allowance=0):
            low = float(old)
            score = float(new)
            met = score + allowance >= low if op=='>=' else score - allowance <= low
            checks.append(dict(mode=mode,check=label,baseline=old,observed=new,
                               direction=op,allowance=allowance,met=int(met)))

        def pair(row,label,field,op,allowance=0):
            test(label,row[field+'_14'],row[field+'_15'],op,allowance)

        clear = find('attacks',subset='clear')
        pair(clear,'2607 strict','strict','>=')
        pair(clear,'2607 previous returns','reverted','<=')
        pair(clear,'2607 blank windows','blank_only','<=')
        pair(clear,'2607 joint median (ms)','paired_median_ms','<=',recent.HOP_MS)
        pair(clear,'2607 joint p90 (ms)','paired_p90_ms','<=',recent.HOP_MS)
        pair(find('consistency'),'2607 all starts','all','>=')
        pair(find('consistency'),'2607 no starts','none','<=')
        for key in ('octave','divisor'):
            test('2607 added '+key,0,find('register')['added_'+key],'<=')
        for field in ('suspect','reference','worst_run','blank'):
            pair(find('bands',window='H134'),'H134 '+field,field,'>=' if field=='reference' else '<=')
        for field in ('timely','early','crossed'):
            pair(find('tuning'),'2608 '+field,field,'<=' if field=='early' else '>=')
        pair(find('tuning'),'2608 joint p90 (ms)','paired_p90_ms','<=',recent.HOP_MS)
        if mode == 'prostrong':
            continue
        legacy_mode = 'standard' if mode=='standard' else 'strong'
        for row in tables['legacy_register']:
            if row['mode']==legacy_mode:
                pair(row,row['clip']+' strict','strict','>=')
                for key in ('sustained_octave','sustained_divisor'):
                    test(row['clip']+' added '+key,0,row[key+'_gained'],'<=')
        row, = [r for r in tables['legacy_tuning'] if r['mode']==legacy_mode]
        pair(row,'2603 timely','timely','>=')
        pair(row,'2603 joint p90 (ms)','paired_p90_ms','<=',recent.HOP_MS)
    save(out/'protections.csv',checks)
    print('Protections passed',sum(x['met'] for x in checks),'of',len(checks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--play',type=Path)
    parser.add_argument('--pcm',type=Path)
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--jobs',type=int,default=3)
    parser.add_argument('--group',choices=['smoke','quick','latest','legacy','stress','full','check','cuts','first3','tines','stable'],default='full')
    parser.add_argument('--verify',action='store_true')
    args = parser.parse_args()
    verify_reference()
    selected = cases(args.group)
    refs = reference(selected)
    if not args.verify:
        check(args.play and args.pcm and args.cache,'Provide --play, --pcm and --cache')
        check(not (args.out/'tables').exists(), 'Use a fresh output directory')
        capture(args,selected,refs)
    pairs = restore(args.out,selected,refs)
    tables = args.out/'tables'
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) if args.verify else tables
        score(dest,pairs)
        if args.group == 'full':
            protections(dest)
        if args.verify:
            files = lambda p: {x.name:digest(x) for x in p.glob('*.csv')}
            check(files(dest)==files(tables),'Paired tables differ')
            print('Verified',len(selected),'streams and',len(files(dest)),'tables')


if __name__ == '__main__':
    main()
