"""Compare measurements on the remaining historical panels, including changed controls."""
import sys
from pathlib import Path
from math import isfinite
from legacy import read,save,ROOT,PANELS
DIRECT={
    'stress':('curves/stress','frames'),
    'blind':('curves/blind','frames'),
    'sweep':('curves/dev7','frames'),
    'limit':('curves/limit','arrived'),
    'continuity':('results/continuity/candidate','rows'),
    'step':('step','missing'),
    'cancel':('cancel','dev7_voiced'),
    'valley':('valley','frames'),
    'drift':('drift','missing'),
    'confirm':('curves/confirm','n'),
    'neighbor':('neighbor','window_frames'),
    'extended':('long-note','quiet_bad_dev6')
}

def measured(root,section):
    if section in DIRECT:
        name,field=DIRECT[section]
        data=read(root/'dev10'/(name+'.csv'))
        if section=='step':data=[r for r in data if r['engine']=='dev6']
        fields=[k for k in list(data[0])[list(data[0]).index(field):] if not k.endswith('_dev5')]
        if section=='step':fields=[k for k in fields if not k.startswith('changed')]
        if section=='neighbor':fields=[k for k in fields if not k.endswith('_changed')]
        return data,fields
    if section in ('focus','gaps'):
        files=root/'report'/section
        dry=read(files/'dev10-dry.csv')
        turns=[r for r in read(files/'dev10-turns.csv')if r['guide']=='control']
        fields=list(turns[0])[list(turns[0]).index('guide')+1:]
        return dry+turns,fields
    if section in ('trough','deep'):
        import trough_scores
        z=trough_scores.score(root/section,'dev10')
        return z,list(z[0])[list(z[0]).index('scheduled'):]
    if section=='boundary':
        import numpy as np
        from evaluate import estimate
        z=read(root/'boundary/dev10.csv')
        with np.load(root/'boundary/dev10.npz')as raw:
            for j,r in enumerate(z):
                for ref in (('dry','spectrum') if r['scene']=='recorded'else ('component',)):
                    q,_=estimate(r,raw['arr_'+str(j)],ref)
                    r.update({ref+'_'+k:v for k,v in q.items()})
        fields=sorted({k for r in z for k in list(r)[list(r).index('rings')+1:]})
        return z,fields
    raise KeyError(section)

def numbers(items):
    try:
        return [float(x)for x in items if x!='' and isfinite(float(x))]
    except (TypeError,ValueError):
        return []

def compare(folder,previous,current,panels):
    sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev10/safety'))
    output=[]
    changes=[]
    for section in panels:
        a,fields=measured(previous,section)
        b,columns=measured(current,section)
        assert len(a)==len(b)==PANELS[section] and fields==columns
        for j,(x,y) in enumerate(zip(a,b,strict=True)):
            assert x['pcm']==y['pcm']
            for k in sorted(set(x)|set(y)):
                if str(x.get(k,''))==str(y.get(k,'')):continue
                changes.append(dict(panel=section,index=j,pcm=x['pcm'],mode=x.get('mode',''),key=k,
                    scored=int(k in fields),dev11=x.get(k,''),dev12=y.get(k,'')))
        for k in fields:
            row=dict(panel=section,key=k,changed=sum(str(x.get(k,''))!=str(y.get(k,''))for x,y in zip(a,b)))
            for v,z in [('dev11',a),('dev12',b)]:
                vals=numbers([x.get(k,'')for x in z])
                row[v+'_n']=len(vals)
                row[v+'_sum']=sum(vals) if vals else ''
            output.append(row)
        print('Supplement',section,len(a),sum(q['changed']for q in output if q['panel']==section),flush=True)
    save(folder/'measurements.csv',output)
    if changes:save(folder/'measurement-changes.csv',changes)

AVAILABLE=(*DIRECT,'focus','gaps','trough','deep','boundary')
if __name__=='__main__':
    prev,cur,out=map(Path,sys.argv[1:4])
    compare(out,prev/'final',cur/'final',sys.argv[4:]or AVAILABLE)
