"""Compare natural pitch movement at fixed callbacks across dev11, dev12 and dev13."""
from collections import Counter, defaultdict
import gzip
import math
from pathlib import Path
from statistics import mean
import sys
from reference import REF, batches, ident, read, rings, write
import microsteps
from stability import restore

SOURCE=REF.parents[1]/'v0.1.1-dev12/bank'

def combine(root):
    dest=root/'compact'
    candidate=root/'microsteps-dev13.csv'
    microsteps.measure(root,candidate)
    merged=[]
    for old,new in zip(read(SOURCE/'microsteps.csv'),read(candidate),strict=True):
        fields=('axis','family','value','pairs','triples','starts')
        assert all(old[k]==new[k] for k in fields)
        row={k:v for k,v in old.items() if not k.startswith('dev10_')}
        for k in microsteps.COLUMNS[2:]:
            row['dev13_'+k]=new[k]
        merged.append(row)
    assert len(merged)==80
    write(dest/'microsteps.csv',merged)

def fixed_errors(root):
    dest=root/'compact'
    first={ident(r)+(r['sample'],):r for r in read(SOURCE/'local.csv')}
    second={ident(r)+(r['sample'],):r for r in read(dest/'local.csv')} if (dest/'local.csv').is_file() else {}
    events=[]
    for key in sorted(first.keys()|second.keys()):
        m=first.get(key,second.get(key))
        a=first.get(key,m); b=second.get(key,m)
        assert a['dev9_hz']==b['dev9_hz']
        h11=float(m['dev9_hz'])
        h12=float(a['dev12_hz']) if key in first else h11
        h13=float(b['dev13_hz']) if key in second else h11
        if h12==h13:continue
        event={k:m[k] for k in (*rings.KEY,'family','band','note','sample','ms','target_hz')}
        event.update(dev11_hz=h11,dev12_hz=h12,dev13_hz=h13,change_c=1200*math.log2(h13/h12))
        for method in ['long','short','center_long','center_short']:
            column=method+'_hz'
            assert a[column]==b[column]
            f=a[column]
            event[column]=f
            for v,hz in [('11',h11),('12',h12),('13',h13)]:
                event[method+'_dev'+v]=1200*math.log2(hz/float(f)) if f else ''
        events.append(event)
    if events:write(dest/'since-dev12.csv',events)
    groups=defaultdict(list)
    for item in events:
        for axis in ['total','family','mode','id']:
            value=item[axis] if axis!='total' else 'all'
            groups[axis,value].append(item)
    summary=[]
    for (axis,value),subset in sorted(groups.items()):
        for method in ['long','short','center_long','center_short']:
            keep=[e for e in subset if e[method+'_hz']]
            out=dict(axis=axis,value=value,method=method,changed=len(subset),supported=len(keep))
            series=[]
            for v in ['dev11','dev12','dev13']:
                abs_err=[abs(e[method+'_'+v]) for e in keep]
                series.append(abs_err)
                out[v+'_mae']=mean(abs_err) if keep else ''
                out[v+'_in1']=sum(e<=1 for e in abs_err)
                out[v+'_in5']=sum(e<=5 for e in abs_err)
            pairs=list(zip(*series[1:]))
            out['closer']=sum(y<x for x,y in pairs)
            out['farther']=sum(y>x for x,y in pairs)
            summary.append(out)
            if axis=='total':print(out,flush=True)
    if summary:write(dest/'since-dev12-guide.csv',summary)

def controls(root):
    dest=root/'compact'
    out=[]
    for left,right in zip(read(SOURCE/'controls.csv'),read(dest/'controls.csv'),strict=True):
        for field in ('test','trials','metric','dev9'):
            assert left[field]==right[field]
        out.append(dict(test=left['test'],trials=left['trials'],metric=left['metric'],
                        dev11=left['dev9'],dev12=left['dev12'],dev13=right['dev13'],
                        dev12_changed_sequences=left['changed_sequences'],
                        dev13_changed_sequences=right['changed_sequences']))
    write(dest/'control-versions.csv',out)
    for key,field in [('ocarina','sha'),('muted','mono')]:
        n=edits=0
        for a,b in zip(read(SOURCE/(key+'-streams.csv')),read(dest/(key+'-streams.csv')),strict=True):
            assert all(a[k]==b[k] for k in ('pcm','rate','mode','align','pad','frames','strobe','dev9_'+field))
            n+=1
            edits+=a['dev12_'+field]!=b['dev13_'+field]
        print('Changes vs dev12',key,edits,'of',n,flush=True)

if __name__=='__main__':
    root=Path(sys.argv[1])
    combine(root)
    fixed_errors(root)
    controls(root)
