"""Offline audit of the archived comparisons. Does not require a compiler or instrument audio."""
import csv,gzip,json,sys,hashlib
from pathlib import Path
import numpy as np
j=Path(__file__).resolve().parent
d=j.parents[1]
k=d/'validation/v0.1.1-dev3'
h=k.parent/'v0.1.1-dev2'
def rows(f):
    p=k/f
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as fp:
        return list(csv.DictReader(fp))
def total(r,f):return sum(int(x[f]) for x in r)
def equal_fields(r):
    for x in r:
        for col,a in x.items():
            if col.endswith('_dev2'):assert a==x[col[:-1]+'3'],(col,x)

def continuity():
    w=rows('continuity/streams.csv')
    assert len(w)==612 and total(w,'frames')==46512
    dif=[q for q in w if q['dev2']!=q['dev3']]
    assert len(dif)==24 and all(z['scene']=='waver' for z in dif)
    assert len(rows('continuity/changed.csv'))==667
    assert all(z['dev2']==z['dev3'] for z in rows('continuity/controls.csv'))
    for v in ['dev2','dev3']:
        data=rows('observer/'+v+'.csv')
        assert len(data)==31818 and total([z for z in rows('observer/summary.csv') if z['engine']==v],'calls')==len(data)
    a=rows('curves/cut.csv')
    assert len(a)==432 and all(r['dev2_'+s]==r['dev3_'+s] for r in a for s in ['ms','miss','over5'])
    for sumrow in rows('curves/slow/summary.csv'):
        data=[r for r in rows('curves/slow/panel.csv') if r['engine']==sumrow['engine']]
        assert len(data)==36 and total(data,'n')==1980 and total(data,'pairs')==1944
        for s in ['jump5','conflict','step_error','fixed_n']:
            assert total(data,s)==int(sumrow[s])
        assert abs(sum(float(r['abs_c'])for r in data)/1980-float(sumrow['abs_c']))<=.00000051
    print('Continuity, observer, active interruptions, frozen slow panel OK')

def curves():
    a,b=[rows('curves/'+v+'.csv') for v in ['dev2','dev3']]
    assert len(a)==len(b)==1377
    assert all(x[p]==y[p]for x,y in zip(a,b) for p in ['pcm','control','frames','missing','n'])
    x,y=[np.load(k/'curves'/(v+'.npz'))['native'] for v in ['dev2','dev3']]
    assert len(x)==len(y)==total(a,'frames')==140454
    assert np.array_equal(x[:,[0,1,3]],y[:,[0,1,3]])
    assert sum(x[:,2]!=y[:,2])==len(rows('curves/frames.csv'))
    assert sum(t['stream']!=u['stream'] for t,u in zip(a,b))==len(rows('curves/changes.csv'))
    steps=rows('curves/step.csv')
    assert len(steps)==648
    for m,n in zip(steps[::2],steps[1::2]):
        assert m['pcm']==n['pcm'] and m['mode']==n['mode'] and m['engine']=='dev2' and n['engine']=='dev3'
        assert m['hold1']==n['hold1'] and m['hold5']==n['hold5']=='1'
        assert float(n['arrival_ms'])<=float(m['arrival_ms'])
    z=rows('curves/confirm.csv')
    c=np.load(k/'curves/confirm.npz')['native']
    assert len(z)==729 and total(z,'frames')==len(c) and len(set(r['pcm'] for r in z))==243
    at=0
    for r in z:
        n=int(r['frames'])
        t,y,before,after=c[at:at+n].T
        at+=n
        assert np.array_equal(np.isfinite(before),np.isfinite(after))
        changed=np.isfinite(before)&(before!=after)
        late=(t>=float(r['stop'])+.1)&(t<float(r['stop'])+.6)
        early=(t>=float(r['start']))&(t<float(r['stop'])+.1)
        for tag,value in [('dev2',before),('dev3',after)]:
            for limit in [1,5]:
                assert int(r[f'hold{limit}_'+tag])==int(np.all(abs(value[late]-y[late])<=limit))
        assert sum(changed&early)==int(r['early']) and sum(changed&late)==int(r['late'])
    print('Expanded oscillators, post-cycle steps and random-phase confirmation OK')

def prior():
    z=rows('short/paired.csv')
    equal_fields(z)
    assert len(z)==738 and total(z,'held_dev2')==91 and total(z,'held_5_dev3')==220
    b=rows('beats/streams.csv')
    assert len(b)==2640 and total(b,'frames')==207120 and sum(r['path']=='fixed'for r in b)==792
    a=rows('reversals/streams.csv')
    assert len(a)==6354 and all(r['dev2']==r['dev3'] for r in a+b)
    w=rows('reversals/paired.csv')
    assert sum(r['label']=='fixed' for r in w)==4956
    equal_fields(w)
    z=rows('beats/rings.csv')
    assert total(z,'ring_updates')==2285580
    assert not any(total(z,key) for key in ['changed_first','changed_tracked','changed_fallback'])
    a=rows('continuity/affected-rings.csv')
    assert not total(a,'changed_first') and not any(int(x['changed_tracked'])+int(x['changed_fallback'])for x in a if x['mode']=='basic')
    print('Short, beat, strobe and multi-leg comparisons OK')

def recordings():
    z=rows('holdout/stream-comparisons.csv.gz')
    assert len(z)==2646 and total(z,'frames')==151026
    assert not any(total(z,key)for key in ['target','gained','lost','new_coarse','old_coarse'])
    assert total(z,'changed')==len(rows('holdout/changed-frames.csv'))
    assert rows('holdout/dev3-build.csv')[0]['core']==json.loads((k/'build/build.json').read_text())['core_sha256']
    print('Holdout conditions, paired support and candidate identity OK')

def coverage():
    a=rows('bank/families.csv')
    assert len(a)==8 and total(a,'clips')==3247 and total(a,'trials')==69390
    assert total(a,'frames')==3416735
    assert all(z['dev2_'+field]==z['dev3_'+field] for field in ['lock','empty','bad_run','oct_run','blank','off'] for z in a)
    assert not sum(total(a,field)for field in ['changed_labels','changed_onsets','changed_ticks'])
    assert total(a,'pitch_edits')==len(rows('bank/local.csv'))
    assert total(a,'gaps')==306 and total(a,'upper_runs')==37
    t=rows('bank/controls.csv')
    assert all(z['dev2']==z['dev3'] and not int(z['changed_sequences'])for z in t)
    assert sum({z['test']:int(z['trials']) for z in t}.values())==24693
    assert all(z['dev2']==z['dev3'] for z in rows('bank/control-hashes.csv'))
    assert all(z['dev2']==z['dev3'] for z in rows('bank/paired-hashes.csv')if z['table']!='runs.csv.gz')
    b=rows('motion/field-streams.csv')
    assert len(b)==81 and total(b,'hops')==405906
    assert not sum(total(b,field)for field in ['detection_changed','target_changed','harmonics_changed'])
    assert total(rows('motion/identity.csv'),'streams')==6939
    guard=rows('motion/guards.csv')
    assert len(guard)==51 and all(z['passed']==z['historical']=='1' for z in guard)
    print('Natural labels, controls, field captures and motion guards OK')

def host():
    build=k/'build'
    assert (build/'debug.csv').read_bytes()==(build/'transitions.csv').read_bytes()
    assert len(rows('build/transitions.csv'))==36
    r=json.loads((build/'suites.json').read_text())
    assert len(r['suites'])==20 and all(x['passed'] for x in r['suites'])
    assert (r['active_checks_passed'],r['optional_fixture_checks_skipped'],r['checks_failed'])==(250,19,0)
    assert len(rows('build/benchmark.csv'))==84
    assert len(set(r['checksum'] for r in rows('build/benchmark.csv') if r['scene']=='cycle'))==2
    assert json.loads((k/'short/run.json').read_text())['play_sha256']==(build/'native.sha256').read_text().splitlines()[1].split()[0]
    print('Host checks, debug parity, historical suite and driver identity OK')

def inventory():
    for line in (k/'checksums.sha256').read_text().splitlines():
        digest,name=line.split('  ',1)
        f=(d/name).resolve()
        assert f.is_relative_to(d) and hashlib.sha256(f.read_bytes()).hexdigest()==digest,name
    for line in (h/'checksums.sha256').read_text().splitlines():
        digest,name=line.split('  ',1)
        old_names={'README.md':'root.txt','docs/README.md':'docs.txt'}
        f=d/'docs/inventories/v0.1.1-dev2'/old_names[name] if name in old_names else d/name
        assert f.resolve().is_relative_to(d) and hashlib.sha256(f.read_bytes()).hexdigest()==digest,name
    print('Packaged release manifest and previous release inventory OK')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions are required')
    tests=(continuity,curves,prior,recordings,coverage,host,inventory)
    for fn in tests:
        if len(sys.argv)==1 or fn.__name__ in sys.argv[1:]:fn()
