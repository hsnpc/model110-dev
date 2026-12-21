"""Upper neighbors, balanced transitions and octave controls on the portable MONO core."""
import argparse
import csv
import hashlib
import io
import tempfile
import json
import math
import os
import subprocess as sp
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

DEV = Path(__file__).resolve().parents[3]
TEST = DEV / 'tests'
OLD = DEV / 'validation/v015'
MODES = ['standard','prostrong','basic']
# Two fixed voices per catalog family, six physically recorded notes each.
# Each starting MIDI is chosen before looking at the measured tracks.
VOICES = [
    ('DoubleBassArco','v3',28), ('ViolinArco','v1',69),
    ('Tuba','mf',36), ('BbTrumpetNonVibrato','pp',61),
    ('ButtonAccordion','unknown',47), ('DiatonicHarmonica','soft',60),
    ('PipeOrgan','loud',36), ('RenaissanceOrgan','unspecified',72),
    ('Piano','mf',43), ('FeltUpright','pp',87),
    ('VibraphoneSustain','mf',60), ('XylophoneRosewood','pp',84),
    ('ElectricBass','unknown',28), ('ClassicalGuitar','unknown',57),
    ('BassClarinet','mf',47), ('FluteVibrato','pp',72),
]
CONDITIONS = [(403,44100,34.25),(479,48000,-46.75)]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    with p.open(newline='') as f:
        return list(csv.DictReader(f))


def save(p, rows):
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def balanced(nb, args, build, tag):
    cat = read(DEV / 'validation/range/catalog.csv')
    driver, meta = nb.link(build, args.app, args.work)
    lines = []
    for instrument,dynamic,base in VOICES:
        bynote = {}
        for c in sorted(cat,key=lambda x:x['id']):
            m = int(c['midi'])
            if (c['instrument']==instrument and c['dynamic']==dynamic and not c['review']
                    and m>=base and float(c['available_ms'])>=500 and abs(float(c['ref_delta_c']))<=20
                    and abs(1200*math.log2(float(c['line_hz'])/440)-100*(m-69)) < 30):
                bynote.setdefault(m,c)
        group = [bynote[m] for m in sorted(bynote)[:6]]
        assert len(group)==6, instrument
        for a4,rate,shift in CONDITIONS:
            for direction,items in [('up',group), ('down',group[::-1])]:
                raw,notes = nb.render_line(items,a4,rate,shift)
                f = args.work/f'balanced-{len(lines)}.f32'
                raw.tofile(f)
                case = dict(family=items[0]['family'],instrument=instrument,dynamic=dynamic,
                            a4=a4,rate=rate,shift_c=shift,direction=direction,pcm_sha256=sha(f))
                lines.append((case,notes,f))

    def run(line):
        case,notes,f = line
        jobs = ''.join(f"{i} {case['rate']} {case['a4']} 0\t{f}\n" for i in range(3))
        raw = sp.check_output([driver],input=jobs,text=True)
        blocks = raw.strip().split('\n\n')
        return [r for mode,block in zip(MODES,blocks,strict=True)
                for r in nb.score(case,list(csv.DictReader(io.StringIO(block))),notes,mode)]

    with ThreadPoolExecutor(args.jobs) as pool:
        rows = [r for group in pool.map(run,lines) for r in group]
    assert len(rows)==960 and len({r['family'] for r in rows})==8
    assert len({r['id'] for r in rows})==96
    dest = args.out/'balanced'
    dest.mkdir(exist_ok=True)
    save(dest/f'{tag}.csv',rows)
    meta.update(lines=len(lines),driver_algorithm=sha(Path(nb.__file__)),script=sha(Path(__file__)))
    (dest/f'{tag}.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Balanced hits',[(mode,sum(x['acquired'] for x in rows if x['mode']==mode)) for mode in MODES], flush=True)


def compile_drivers(args):
    cpp = args.app/'app/src/main/cpp'
    w = args.work
    w.mkdir(parents=True,exist_ok=True)
    core = w/'core.a'
    if core.is_symlink():
        core.unlink()
    core.symlink_to(args.core)
    sp.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I',cpp,
            TEST/'real/play.cpp',core,'-pthread','-o',w/'play'],check=True)
    build = w/'build'
    sp.run([sys.executable,TEST/'release15/range/link.py',args.app,w,build],check=True)
    reference = json.loads((OLD/'range/range/native/run.json').read_text())
    assert sha(build/'jobs.cpp')==reference['batch_driver_sha256']
    return build


def controls(args,build):
    tag = args.tag
    r = TEST/'release15/range'
    os.environ.update(BIN=str(build),APP=str(args.app),AUDIO=str(args.audio),
                      REGRESSION_BASE=str(DEV/'validation'),OUT=str(args.out),JOBS=str(args.jobs))
    sys.path.insert(0,str(r))
    import neighbors as nb
    import descending
    balanced(nb,args,build,tag)
    if args.balanced_only:
        return
    nb.replay(tag)
    descending.replay(tag)
    sys.path.insert(0,str(TEST/'release15/octave'))
    import phase,energy
    sys.path.insert(0,str(TEST/'release13/octave'))
    import check as synth
    for name in ['synthetic','energy','phase','pairs']:
        (args.out/name).mkdir(exist_ok=True)
    synth.replay(build/'play',args.out/'synthetic',tag)
    phase.capture(build/'jobs',args.out/'phase'/f'{tag}.csv')
    phase.capture(build/'jobs',args.out/'energy'/f'{tag}.csv',energy.cases,energy.render)
    sp.run([sys.executable, TEST/'release15/octave/pairs.py','--audio',args.audio,
            '--cpp',args.app/'app/src/main/cpp','--jobs-cpp',build/'jobs.cpp','--build',build,
            '--out',args.out/'pairs'/f'{tag}.csv'],check=True)


def compare(root,tag,verify=False):
    report=[]
    baseline_core=json.loads((OLD/'range/range/native/run.json').read_text())['core_sha256']
    meta=[json.loads((root/'balanced'/f'{v}.json').read_text()) for v in ['v015',tag]]
    assert meta[0]['core']==baseline_core
    assert meta[0]['driver_algorithm']==meta[1]['driver_algorithm']
    assert all(m['script']==sha(Path(__file__)) for m in meta)
    assert all(m['lines']==64 for m in meta)
    assert all(json.loads((root/panel/f'{tag}.json').read_text())['core']==meta[1]['core']
               for panel in ['neighbors','descending'])
    assert json.loads((root/'pairs'/f'{tag}.json').read_text())['core_sha256']==meta[1]['core']
    for panel,n in [('balanced',960),('neighbors',1062),('descending',108),('synthetic',96),
                    ('phase',180),('energy',72),('pairs',80)]:
        folder = root if panel=='balanced' else OLD/('range' if panel in ('neighbors','descending') else 'octave')
        base,obs = read(folder/panel/'v015.csv'),read(root/panel/(tag+'.csv'))
        assert len(base)==len(obs)==n
        if tag=='v015':
            assert base==obs,panel
        if panel in ('phase','energy','pairs'):
            assert sha(root/panel/(tag+'.csv')) == json.loads((root/panel/(tag+'.json')).read_text())['table_sha256']
        summary=defaultdict(list)
        for a,b in zip(base,obs,strict=True):
            common = list(a)[:list(a).index('track')]
            if panel=='synthetic':common.remove('prior')
            if panel=='pairs':common.remove('previous')
            if panel=='descending':common.remove('established')
            assert all(a[k]==b[k] for k in common), (panel,a,b)
            stream = [a['mode']] if panel in ('balanced','neighbors','descending') else [a.get('scenario',a.get('expected','pairs'))]
            if panel=='balanced':
                stream.append(a['mode']+'/'+a['family'])
                stream.append(a['mode']+'/'+a['family']+'/'+a['instrument'])
            if panel=='pairs': stream.append(a['mode'])
            for key in stream: summary[key].append((a,b))
        for key,rows in summary.items():
            row=dict(panel=panel,group=key,n=len(rows),changed=sum(a['track']!=b['track'] for a,b in rows))
            good = '+' if panel in ('balanced','neighbors','descending') else 'H'
            for name,flag in [('three',lambda t:good*3 in t),
                              ('other3',lambda t:'XXX' in t.replace('U','X').replace('D','X').replace('T','X')),
                              ('blank',lambda t:t.count('-')), ('prior_or_lower',lambda t:t.count('P')+t.count('L')),
                              ('correct_or_upper',lambda t:t.count(good))]:
                x,y=np.array([(int(flag(a['track'])),int(flag(b['track']))) for a,b in rows]).T
                row.update({name+'_15':sum(x),name+'_new':sum(y),name+'_added':sum(np.maximum(0,y-x)),
                            name+'_removed':sum(np.maximum(0,x-y))})
            times=[float(b['stable_ms'])-float(a['stable_ms']) for a,b in rows if a.get('stable_ms') and b.get('stable_ms')]
            row.update(shared_timed=len(times),earlier=sum(t<0 for t in times),later=sum(t>0 for t in times))
            report.append(row)
    summary=root/'control_summary.csv'
    if verify:
        with tempfile.TemporaryDirectory() as d:
            temp=Path(d)/'control_summary.csv'
            save(temp,report)
            assert temp.read_bytes()==summary.read_bytes()
    else:
        save(summary,report)
        if tag=='v015':
            tables=[]
            for name in ('neighbors','descending','synthetic','phase','energy','pairs'):
                old=OLD/('range' if name in ('neighbors','descending') else 'octave')/name/'v015.csv'
                tables.append(dict(panel=name, archived=sha(old),replayed=sha(root/name/'v015.csv'),
                                   rows=len(read(old))))
            save(root/'v015_replay.csv',tables)
    print('Controls verified',tag,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['app','core','audio','work','out']:
        p.add_argument('--'+k,type=lambda x:Path(x).resolve(),required=k=='out')
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--tag',choices=['v015','v016'],required=True)
    p.add_argument('--balanced-only',action='store_true')
    p.add_argument('--verify',action='store_true')
    a=p.parse_args()
    assert __debug__
    a.out.mkdir(parents=True,exist_ok=True)
    if not a.verify: controls(a,compile_drivers(a))
    if not a.balanced_only: compare(a.out,a.tag,a.verify)


if __name__ == '__main__':
    main()
