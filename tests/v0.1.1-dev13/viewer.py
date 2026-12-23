"""Build a self-contained reader from the three matched long panels and beat tests."""
from pathlib import Path
import sys,json,math,csv
from collections import Counter, defaultdict
import numpy as np
from audit import settle as p, ROOT, read, key
root,*arms=map(Path,sys.argv[1:])
assert len(arms)==3
def num(x):
    if x is not None and x!='' and math.isfinite(float(x)):return round(float(x),6)
def group(rows,fields):
    by=defaultdict(list)
    for x in rows:by[tuple(x[k] for k in fields)].append(x)
    return by
def label(m):
    return dict(standard='Pro Standard',prostrong='Pro Strong',basic='Basic')[m]
refs=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
manifest={key(r):r for r in read(arms[1]/'long/inputs.csv')}
cases=[]
for row in read(root/'real/paired.csv'):
    if max(int(row['departed12']),int(row['departed13']))==0:continue
    if row['departed13']=='0':group_name='avoided'
    elif row['unresolved13']=='1':group_name='priority'
    elif row['unresolved12']=='1':group_name='eased'
    else:group_name='other'
    name,path,mode=key(row)
    m=manifest[key(row)]
    frames=[]
    stop=p.CURVES[path][0][-1]
    for a in arms:
        with np.load(a/'traces'/(name+'.npz')) as f:
            t,clock,move,gain,src=f[path]
            frames.append(p.rec.as_cents(f[path+'_'+mode],float(m['nominal'])))
    ref=refs[name+'_'+('fixed' if path=='through' else 'dry')+'_'+mode]
    guide=p.c.near_at(t,ref,clock)+move
    def bounded(x,j):
        return num(x[j]) if abs(x[j]-move[j]-float(m['drift']))<=50 else None
    points=[[num(1000*(t[i]-stop))]+[bounded(x,i) for x in frames+[guide]]
            for i in np.flatnonzero((t>=stop-.15)&(t<=stop+.60))]
    end='inside' if row['terminal313']=='1' else 'outside'
    text=f"Cents from nominal pitch. Dev13 finished {end} the three-reading arrival criterion. Test window 100–600 ms after the turn. Dotted line shows the control plus the imposed motion."
    cases.append(dict(group=group_name,caption=f"{m['instrument']} · {path} · {float(m['amount']):+g} c · {label(mode)} · {name}",
                      id=name,event='Adjustment stops',note=text,data=points,marks=[]))
cases.sort(key=lambda c:('piano' not in c['id'],c['caption']))
for (pad,path,mode),block in group(read(root/'real/horn.csv'),('pad','path','mode')).items():
    points=[[num(r[k]) for k in ['ms','dev11','dev12','dev13']]+[1]for r in block]
    cases.append(dict(group='mirror',caption=f"Muted horn · {path} · start {int(pad)+1}/9 · {label(mode)}",
        id='Matched ±1-cent changes',event='Adjustment stops',marks=[],data=points,
        note='Half the difference between the two readings on the same sample. The ideal response is +1 cent. Negative values indicate a reversal.'))
beats=[group(read(root/f'safety/mirror/dev{v}-frames.csv'),('index','mirror','shape','amount'))for v in (11,12,13)]
for k in sorted(beats[0],key=lambda k:(int(k[1]),-float(k[3]),int(k[0]))):
    idx,mirror,shape,amount=k
    points=[]
    line='lo' if mirror=='0' else 'hi'
    for a,b,c in zip(*(v[k]for v in beats),strict=True):
        assert a['time']==b['time']==c['time']
        points.append([num(1000*float(a['time'])),num(a['pitch']),num(b['pitch']),num(c['pitch']),num(c[line])])
    kind='Lower' if mirror=='0' else 'Upper'
    cases.append(dict(group=dict(fixed='beat',all='common',one='solo',upper='upper')[shape],
       caption=f"{kind} dominant · start {idx} · {float(amount):+g} c",id='Two beating tones',data=points,marks=[],
       event='Reference time' if shape=='fixed' else 'Motion begins',
       note=f"Cents relative to the original center. The dotted line follows the {kind.lower()} component. It is a reference for comparison only. Two distinct frequencies can be present."))
def table_row(title,amounts):
    return '<tr><td>'+title+'</td>'+''.join(f'<td>{v}</td>' for v in amounts)+'</tr>'
s=[r for r in read(root/'real/summary.csv')if r['family']=='real']
h=[r for r in read(root/'real/horn-summary.csv')if r['pad']=='all']
table=''.join(table_row(title,[r[k]for r in s])for k,title in [
 ('eligible_after','Eligible after arrival'),('departed','Departures'),('over1_run','Runs beyond 1 c'),
 ('unresolved','Beyond 1 c without confirmed return'),('terminal3','Inside at the end · 3 readings'),('hold','Continuous holds')])
table+=table_row('Horn · reversed readings / 2,835',[r['opposite']for r in h])
table+=table_row('Horn · mirrored error (c)',[format(float(r['mae']),'.4f') for r in h])
table+=table_row('Common motion · mirrored error at 100–240 ms (c)',[format(float(r['mae']),'.4f')for r in read(root/'safety/mirror/contrast.csv') if r['mirror']=='0' and r['shape']=='all' and r['start_ms']=='100'])
print(len(cases),Counter(c['group'] for c in cases))
pack=json.dumps(cases,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',chr(92)+'u003c')
template=Path(__file__).with_name('viewer.html.in').read_text()
(root/'index.html').write_text(template.replace('@@TRACES@@',pack).replace('@@ROWS@@',table))
