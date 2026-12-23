"""Validate derived outputs without requiring any native executables or recording bank."""
from pathlib import Path
import sys,csv,math


def read(f):
    with f.open(newline='')as fh:return list(csv.DictReader(fh))

def select(rows,**kw):return [q for q in rows if all(q[k]==v for k,v in kw.items())]

def verify(folder):
    names=['dev13','dev14','dev15']
    core={q['arm']:q['core']for q in read(folder/'beats/identity.csv')}
    assert list(core)==names and len(set(core.values()))==3
    audit=read(folder/'inventory.csv')
    assert len(audit)==36
    for tag in names:
        rows=select(audit,arm=tag)
        assert len(rows)==12 and sum(int(r['playbacks'])for r in rows)==9694
        assert {r['core']for r in rows}=={core[tag]}
        for row in rows:
            armset=select(audit,panel=row['panel'])
            assert len(armset)==3 and len({q['pcm']for q in armset})==1
            for base in names[:2]:
                ref,=select(armset,arm=base)
                edited=int(row['changed_vs_'+base])
                assert 0<=edited<=int(row['playbacks'])
                assert (edited==0)==(row['output']==ref['output'])
            if row['panel'] in ('recorded','deep','late','trough','expanded','unisons'):
                expected,=select(read(folder/(row['panel']+'-identity.csv')),arm=tag)
                assert expected['pcm']==row['pcm'] and expected['stream']==row['output']
    direct=read(folder/'beats/direct.csv')
    for ref in names[:2]:
        for tag in names:
            if tag==ref:continue
            subset=select(direct,baseline=ref,arm=tag)
            if ref=='dev13':
                z,=select(read(folder/'beats/identity.csv'),arm=tag)
                assert int(z['vs13_streams'])==len(subset)
                for k in ('pitch','harmonics','nonpitch'):
                    reading={'pitch':'pitch_change','harmonics':'harmonic_change','nonpitch':'other_change'}[k]
                    assert int(z['vs13_'+k])==sum(int(q[reading])for q in subset)
            group=[q for q in subset if q['path']=='fixed' and int(q['strings'])>=2]
            steps=select(read(folder/'beats/steps.csv'),shape='fixed',window='tail')
            base,=select(steps,arm=ref)
            after,=select(steps,arm=tag)
            if not sum(int(q['tracked_change'])for q in group):
                for suffix in ('01','1','5'):
                    actual=sum(int(q['added'+suffix])-int(q['removed'+suffix])for q in group)
                    assert int(after['step'+suffix])-int(base['step'+suffix])==actual
            for panel in ('held','mirror'):
                table=read(folder/panel/'signed-response.csv')
                for r in select(read(folder/panel/'matched.csv'),baseline=ref,arm=tag):
                    block=select(table,**{k:r[k]for k in ('mirror','shape','direction')})
                    refrow,=select(block,arm=ref)
                    target,=select(block,arm=tag)
                    assert int(refrow['midpoint_hits'])==int(r['retained'])+int(r['lost'])
                    assert int(target['midpoint_hits'])==int(r['retained'])+int(r['gained'])
                    for m in ('negative01','active_back01','stop_back01','stop_back1'):
                        assert int(target[m])-int(refrow[m])==int(r[m+'_net'])
    for tag in names:
        rows=read(folder/'modulation'/(tag+'.csv'))
        assert len(rows)==720 and len({r['pcm']for r in rows})==240
        assert {q['core']for q in rows}=={core[tag]}
        assert {q['kind']for q in rows}=={'crossfade','trough','vibrato'}
        assert {int(q['amount'])for q in rows}=={0,-2,2,-5,5}
        assert {q['mode']for q in rows}=={'standard','prostrong'}
        for a,b in zip(rows,read(folder/'modulation/dev13.csv'),strict=True):
            assert (a['pcm'],a['n'],a['window'])==(b['pcm'],b['n'],b['window'])
            assert 0<=int(a['support'])<=int(a['n'])-int(a['miss'])
        stats=select(read(folder/'modulation/summary.csv'),arm=tag,kind='all')
        for v in stats:
            mask=select(rows,window=v['window'])
            bucket={'up':lambda x:x>0,'down':lambda x:x<0,
                    'control':lambda x:x==0,'moving':lambda x:x!=0}[v['direction']]
            part=[r for r in mask if bucket(int(r['amount']))]
            assert len(part)==int(v['trials'])
            for metric in list(v)[list(v).index('n'):list(v).index('mae')]:
                assert math.isclose(sum(float(r[metric])for r in part),float(v[metric]))
            if int(v['support']):
                assert math.isclose(float(v['mae']),float(v['abs_error'])/int(v['support']))
        if tag in names[:2]:
            expected=folder.parent.parent/'v0.1.1-dev14/safety'
            if expected.exists():
                for k in ('modulation','fixed','mirror','held','recorded','late','unisons'):
                    for f in (folder/k).glob(tag+'*.csv'):
                        assert read(f)==read(expected/k/f.name)
        for part,count in [('fixed',810),('mirror',400),('held',312),('unisons',864)]:
            rows=read(folder/part/(tag+'.csv'))
            assert len(rows)==count and {q['core']for q in rows}=={core[tag]}
            if part not in ('mirror','held'):continue
            assert len({r['pcm']for r in rows})==count
            assert len(read(folder/part/(tag+'-frames.csv')))==sum(int(r['n'])for r in rows)
            summary=select(read(folder/part/'summary.csv'),arm=tag)
            assert len(summary)==8 and sum(int(r['runs'])for r in summary)==count
            windows=select(read(folder/part/'bounds.csv'),arm=tag)
            signed=select(read(folder/part/'signed-response.csv'),arm=tag,direction='both')
            assert len(windows)==48 and len(signed)==6
            for q in summary:
                if q['shape']=='fixed':continue
                key=dict(shape=q['shape'],mirror=q['mirror'])
                g=select(windows,**key)
                assert int(q['n'])==sum(int(r['requested'])for r in g)
                assert int(q['n'])-int(q['missing'])==sum(int(r['tracked'])for r in g)
                assert int(q['outside1'])==sum(int(r['below1'])+int(r['above1'])for r in g)
                assert int(q['outside5'])==sum(int(r['outside5'])for r in g)
                z,=select(signed,**key)
                assert int(z['n'])==sum(int(r['requested'])for r in g if int(r['start_ms'])<240)
                assert int(z['pairs'])==int(z['active_pairs'])+int(z['stop_pairs'])
                assert int(z['opposite_step01'])==int(z['active_back01'])+int(z['stop_back01'])
        summary=select(read(folder/'fixed/summary.csv'),arm=tag,axis='all')
        assert len(summary)==3
        for row in summary:
            selected=select(read(folder/'fixed'/(tag+'.csv')),window=row['window'])
            assert len(selected)==270
            for f in ('n','missing','pairs','step005','step01','step025','step05','step1','step5','tv','peak'):
                assert math.isclose(float(row[f]),(max if f=='peak' else sum)(float(r[f])for r in selected))
        tabs=select(read(folder/'beats/tables.csv'),arm=tag)
        assert len(tabs)==5
        assert {q['table']:int(q['rows'])for q in tabs}['strobe.csv']==10560
        beat,=select(read(folder/'beats/identity.csv'),arm=tag)
        assert int(beat['frames'])==207120 and int(beat['trials'])==2640
        assert int(beat['vs13_pitch'])<=len(select(read(folder/'beats/changes.csv'),arm=tag))
        for panel,n in [('recorded',864),('late',120),('expanded',1152),('deep',432),('trough',1728),('unisons',864)]:
            data=read(folder/(panel+'-identity.csv'))
            assert len({r['pcm']for r in data})==1 and len(data)==3
            q,=select(data,arm=tag)
            assert int(q['n'])==n
            if panel in ('recorded','deep','trough'):
                micro=select(read(folder/panel/'microsteps.csv'),arm=tag,family='all')
                assert len(micro)==6
                for window in ('minimum','recovery','late'):
                    subset=select(micro,window=window)
                    assert sum(int(m['trials'])for m in subset)=={'recorded':144,'deep':216,'trough':432}[panel]
                    for m in subset:
                        counts=[int(m[k]) for k in ('scheduled','pairs','over005','over01','over025','over1','over5')]
                        assert counts==sorted(counts,reverse=True)
        print('Verified',tag,'12 panels, 9694 playbacks',core[tag])
    import hashlib
    def digest(rows,key):
        return hashlib.sha256(''.join(q[key]+'\n'for q in rows).encode()).hexdigest()
    for tag in names:
        panel=read(folder/'reversal'/(tag+'.csv'))
        assert len(panel)==672 and len({p['pcm']for p in panel})==672
        ref,=select(audit,arm=tag,panel='reversal')
        assert digest(panel,'pcm')==ref['pcm'] and digest(panel,'stream')==ref['output']
        assert {p['core']for p in panel}=={core[tag]}
        v=read(folder/'vibrato'/(tag+'.csv'))
        assert len(v)==576 and {p['core']for p in v}=={core[tag]}
        for shape in ('vibrato','release'):
            expanded,=select(read(folder/'expanded.csv'),arm=tag,shape=shape,window='full')
            phases=select(v,shape=shape,section='steady')
            assert len(phases)==144 and digest(phases,'stream')==expanded['sha']
            for section in ('steady','handoff'):
                rows=select(v,shape=shape,section=section)
                ref,=select(read(folder/'vibrato/summary.csv'),arm=tag,shape=shape,section=section,axis='all')
                for k in list(v[0])[list(v[0]).index('scheduled'):list(v[0]).index('amplitude')]:
                    assert math.isclose(sum(float(r[k])for r in rows),float(ref[k]))
        print('Verified',tag,'vibrato and release identities against expanded panel')
    from reversal_score import verify as verify_reversal
    verify_reversal(folder/'reversal',names)

    if (folder/'unisons/fixed-step-changes.csv').exists():
        differences=read(folder/'unisons/fixed-step-changes.csv')
        samples={tag:select(read(folder/f'unisons/{tag}.csv'),shape='fixed')for tag in names[1:]}
        for a,b in zip(samples['dev14'],samples['dev15'],strict=True):
            actual=select(differences,scene=a['scene'],mode=a['mode'])
            assert sum(int(z['crossing_delta']) for z in actual)==int(b['full_step1'])-int(a['full_step1'])
            for z in actual:
                for arm in ('14','15'):
                    change=float(z[f'current{arm}_c'])-float(z[f'previous{arm}_c'])
                    assert math.isclose(change,float(z[f'step{arm}_c']))
                assert int(z['crossing_delta'])==int(abs(float(z['step15_c']))>1)-int(abs(float(z['step14_c']))>1)
        print('Verified',len(differences),'changed stationary unison steps')

if __name__=='__main__':verify(Path(sys.argv[1]))
