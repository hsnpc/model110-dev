"""Match raw replays with archived observations and record how each arm was obtained."""
import csv, gzip, json, sys
from pathlib import Path
from hashlib import sha256
from collections import defaultdict

D=Path(__file__).resolve().parents[3]
V=D/'validation/v0.1.1-dev10/safety'
PANELS=dict(beats=2640,expanded=1152,trough=1728,deep=432,reversals=6354,short=738,
            boundary=1044,focus=729,gaps=648,limit=992,continuity=612,valley=192,drift=80,
            stress=540,blind=540,confirm=729,neighbor=192,cancel=147,step=324,extended=112,sweep=1377,slow=36)
def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return list(csv.DictReader(f))

def save(p,records):
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('w') as f:
        w=csv.DictWriter(f,list(records[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(records)

def digest(seq):
    return sha256(''.join(s+'\n' for s in seq).encode()).hexdigest()

def file_hash(p):return sha256(p.read_bytes()).hexdigest()

def unpack(temp,arm,panel,baseline=False):
    name='dev'+str(arm) if baseline else 'dev10'
    d=temp/name
    label='stream'
    key='pcm'
    if panel=='beats':
        z=read(d/'results/beats/manifest.csv')
        key='pcm_sha256'
        label='stream_sha256'
        assert sum(int(r['frames']) for r in z)==207120
        assert json.loads((d/'results/beats/identity.json').read_text())['core']==file_hash(d/'native/core.a')
    elif panel=='expanded':
        z=[r for r in read(d/'expanded.csv') if r['window']=='full']
        label='sha'
    elif panel in ('boundary','trough','deep'):
        z=read(temp/panel/(name+'.csv'))
    elif panel in ('gaps','focus'):
        home=(V if baseline else temp/'report')/panel
        z=read(home/(name+'-dry.csv'))+[r for r in read(home/(name+'-turns.csv')) if r['guide']=='control']
    elif panel=='reversals':
        z=[]
        for subset in ('','transfer','confirm','confirm/transfer'):
            folder=d/'reversals/new'/subset
            assert read(folder/'build.csv')[0]['core']==file_hash(d/'native/core.a')
            z.extend(read(folder/'streams.csv'))
        assert sum(r['sign']!='0' for r in z)==4956
    elif panel=='short':
        h=d/'results/short'
        assert json.loads((h/'run.json').read_text())['play_sha256']==file_hash(d/'native/play')
        z=read(h/'trials.csv')
        f=read(h/'frames.csv.gz')
        assert len(f)==23616
        key='pcm_sha256'
        label='channels'
        blocks=defaultdict(list)
        for q in f:blocks[q["id"],q["mode"],q["path"]].append(q)
        for r in z:
            block=blocks[r["id"],r["mode"],r["path"]]
            assert block
            assert all((r['id'],r['mode'],r['path'])==(q['id'],q['mode'],q['path']) for q in block)
            r[label]=digest(','.join(q.values()) for q in block)
        if baseline:
            for q in read(V/'short/channels.csv'):
                assert digest(r[q['field']] for r in f)==q[name]
    elif panel=='continuity':
        z=read(d/'results/continuity/candidate.csv')
        for fn in ('interrupt.csv','reset-dev2.csv'):
            assert read(d/'results/continuity'/fn)==read(temp.parent/'base/dev10/results/continuity'/fn)
    elif panel=='slow':
        z=[r for r in read(d/'slow/panel.csv') if r['engine']=='dev7']
        key='seed'
        label='scores'
        for r in z:r[label]=digest(r.values())
    else:
        filename=dict(limit='curves/limit',stress='curves/stress',blind='curves/blind',
          confirm='curves/confirm',extended='long-note',sweep='curves/dev7').get(panel,panel)
        z=read(d/(filename+'.csv'))
        if panel=='step':z=[r for r in z if r['engine']=='dev6']
        label=dict(neighbor='dev6',cancel='dev7_stream',extended='stream_dev6',confirm='stream_dev6').get(panel,'stream')
    assert len(z)==PANELS[panel],(temp,arm,panel,len(z))
    return [(r[key],r[label]) for r in z]

def expanded(work,out):
    tables={
        'dev9':read(work/'base/dev9/expanded.csv'),
        'dev10':read(work/'base/dev10/expanded.csv'),
        'dev11':read(work/'final/dev10/expanded.csv'),
    }
    individual=read(out/'stationary/summary.csv')
    changed=[]
    for i,versions in enumerate(zip(*tables.values(),strict=True)):
        for key in ['pcm','mode','shape','index','window','positions','pairs','labels','rings']:
            assert len({r[key]for r in versions})==1
        if len({r['sha'] for r in versions})==1:continue
        r=versions[-1]
        assert (r['index'],r['shape'],r['mode'])==('14','fixed','standard')
        for arm,x in zip(tables,versions):
            known=next(q for q in individual if q['arm']==arm and q['window']==x['window'])
            assert all(known[k]==x[k] for k in x)
        changed.append(r['window'])
    assert sorted(changed)==['after','full','late','trough']
    grouped=defaultdict(list)
    for arm,table in tables.items():
        for r in table:
            for shape in ['all',r['shape']]:
                grouped[arm,r['window'],shape].append(r)
    summary=[]
    for (arm,window,shape),rows in sorted(grouped.items()):
        z=dict(arm=arm,window=window,shape=shape,n=len(rows))
        for key in ('positions','missing','over1','over5','over50','pairs','step1','step5','held1'):
            z[key]=sum(int(r[key]) for r in rows)
        for key in ('loss','variation'):
            z[key]=sum(float(r[key]) for r in rows)
        for key in ('sha','labels','rings'):
            z[key]=digest(r[key] for r in rows)
        summary.append(z)
    save(out/'expanded.csv',summary)

def validate_arm(temp,name):
    native=temp/name/'native'
    h=(native.parent/'native.sha256').read_text()
    for line in h.splitlines():
        sig,fn=line.split()
        assert file_hash(native/fn)==sig
    return h

def audit(work,out,phase):
    hist=[r for fn in ('identity.csv','extra-identity.csv') for r in read(V/fn)]
    old={(r['panel'],r['group']):r for r in hist}
    engines={}
    for i in ('dev9','dev10'):
        engines[i]=validate_arm(work/'base',i)
        assert engines[i]==(V/(i+'-native.sha256')).read_text()
    for arm in ['observer','final']:
        if (work/arm/'build.done').exists() and phase!='base':
            engines[arm]=validate_arm(work/arm,'dev10')
    table=[]
    for panel,n in PANELS.items():
        result=dict(panel=panel,n=n,comparison={'short':'per-trial frame table','slow':'per-trial metrics'}.get(panel,'ordered stream digests'))
        inputs=None
        banks={}
        for previous in (9,10):
            arm='dev'+str(previous)
            z=unpack(work/'base',previous,panel,True)
            if inputs is None:inputs=[a for a,b in z]
            assert inputs==[a for a,b in z]
            result[arm]=digest(b for a,b in z)
            banks[arm]=z
            if panel in ('trough','deep','boundary'):
                file=V/panel/(arm+'.csv' if panel!='boundary' else 'streams.csv')
                assert [(r['pcm'],r['stream' if panel!='boundary' else arm]) for r in read(file)]==z
            elif panel in ('focus','gaps'):
                assert result[arm]==next(q['ordered_digest'] for q in read(V/('restored-'+arm+'.csv')) if q['panel']==panel and q['arm']==arm)
            elif panel not in ('short','slow'):
                assert result[arm]==old['expanded-full' if panel=='expanded' else panel,
                          'complete' if panel in ('beats','reversals','continuity') else 'all'][arm],panel
        result['inputs']=digest(inputs)
        result['changed_9_to_10']=sum(a!=b for a,b in zip(*banks.values(),strict=True))
        assert result['changed_9_to_10']==int(panel=='expanded')
        has=lambda arm:(work/arm/(panel+'.done')).exists()
        count=''
        if phase!='base' and has('observer'):
            sig=unpack(work/'observer',10,panel)
            assert sig==banks['dev10'],(panel,'observer failed to reproduce dev10')
            count=len((work/'observer/counts'/(panel+'.csv')).read_text().splitlines())
        result['dev10_proposals']=count
        if phase!='base' and has('final'):
            fresh=unpack(work/'final',11,panel)
            assert [a for a,b in fresh]==inputs
            result.update(method='native',dev11=digest(b for a,b in fresh),
                          changed_10_to_11=sum(a!=b for a,b in zip(banks['dev10'],fresh,strict=True)),
                          changed_9_to_11=sum(a!=b for a,b in zip(banks['dev9'],fresh,strict=True)))
            if phase=='release':
                if panel=='expanded':
                    expanded(work,out)
                if panel=='short':
                    for ver in ('dev9','dev10'):
                        assert read(work/'base'/ver/'results/short/trials.csv')==read(work/'final/dev10/results/short/trials.csv')
                assert result['changed_10_to_11']==result['changed_9_to_11']==int(panel=='expanded'),panel
        elif phase=='release':
            raise AssertionError((panel,'native run required'))
        else:
            result.update(method='',dev11='',changed_10_to_11='',changed_9_to_11='')
        table.append(result)
        print(panel,n,count,result['method'],result['changed_10_to_11'],flush=True)
    if phase=='release':
        for q in read(V/'continuity/controls.csv'):
            path=work/'final/dev10/results/continuity'/q['file']
            assert len(read(path))==int(q['rows']) and file_hash(path)==q['dev10']==q['dev9']
        for arm,n in [('trough',1728),('deep',432)]:
            rows=read(work/'final'/arm/'dev10.csv')
            assert len(rows)==n
            assert all(all(old[k]==row[k] for k in row) for row,old in zip(rows,read(V/arm/'dev10.csv'),strict=True))
        if 'observer' in engines:
            proposals=[]
            for q in table:
                if q['dev10_proposals']:
                    with (work/'observer/counts'/(q['panel']+'.csv')).open() as f:
                        for end,hz,prior,split in csv.reader(f):
                            proposals.append(dict(panel=q['panel'],sample=end,estimate_hz=hz,carrier_hz=prior,split=split))
            if proposals:save(out/'observer.csv',proposals)
    save(out/'inventory.csv',table)
    save(out/'builds.csv',[dict(engine=tag,sha256=line.split()[0],binary=line.split()[1]) for tag,h in engines.items() for line in h.splitlines()])

if __name__=='__main__':
    audit(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
