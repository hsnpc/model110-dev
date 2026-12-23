"""Package only numeric traces and public instrument labels into the offline reader."""
from pathlib import Path
import csv,sys,json,math,gzip
from collections import defaultdict,Counter
root=Path(sys.argv[1])
old=Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev10'
def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return list(csv.DictReader(f))
def num(v):
    if v and math.isfinite(float(v)):return round(float(v),5)
def group(items,keys):
    out=defaultdict(list)
    for x in items:out[tuple(x[k]for k in keys)].append(x)
    return out
def label(m):
    return dict(standard='Pro Standard',prostrong='Pro Strong',basic='Basic')[m]
keys=('pcm','mode')
edges=group(read(root/'response/release-edges.csv'),keys)
cases=[]
for k,rows in group(read(root/'response/pitch.csv'),keys).items():
    r=rows[0]
    group_name=r['group']
    instrument='Button accordion' if group_name.startswith('accordion') else 'Bass harp'
    if r['kind']=='turn':
        cue=f"{float(r['turn']):+g} c · {r['delay']} ms · start {int(r['pad'])+1}/9"
        event='Second adjustment'
    else:
        cue=f"{r['path']} · "+r['kind'].replace('_',' ')
        event='Tail begins'
    feats=[[num(x[t])for t in ('ms','c10','c11','c12')]for x in rows]
    markers=[(num(x['ms']),int(x['version']))for x in edges[k] if x['tracked_target']=='1']
    cases.append(dict(group=group_name,caption=f"{instrument} · {cue} · {label(r['mode'])}",event=event,
                      note=f"Relative to the selected target of {float(r['target']):.3f} Hz. Gray gaps mark loss of this target. Ticks above the plot show observed exits on the same note.",
                      id=r['id'],marks=markers,data=feats))
def order(q):
    a=q['data']
    return (q['group'], -max([abs(x[2]-y[2])-abs(x[3]-y[3])for x,y in zip(a,a[1:]) if x[0]>=0 and all(z is not None for z in (*x,*y))]or [0]),q['caption'])
cases.sort(key=order)
assert len(cases)==120
stable=group(read(root/'safety/stationary/frames.csv'),('arm',))
ref=stable['dev10',]
plot=[[num(q['time_ms'])]+[num(stable[v,][i]['pitch'])for v in ('dev10','dev11','dev12')]for i,q in enumerate(ref)]
cases.append(dict(group='beat',caption='Stationary pair · 478 Hz · Pro Standard',id='Two fixed tones',event='After onset',
                  note='Cents relative to the center frequency of two stationary lines. Look at 371 ms, then inspect the finer motion across the whole note.',data=plot,marks=[]))
traces=[group(read(folder/'observer.csv.gz'),('id','path','mode')) for folder in (old/'real',old.parent/'v0.1.1-dev11/real',root/'real')]
for shape,group_name in [('all','common'),('one','solo')]:
    builds=[group(read(root/f'safety/turns/dev{v}-frames.csv'),('index','shape','amount')) for v in ('10','11','12')]
    for k in sorted(builds[0],key=lambda a: (-float(a[2]),int(a[0]))):
        if k[1]!=shape:continue
        rows=[b[k]for b in builds]
        plot=[]
        for a,b,c in zip(*rows,strict=True):
            assert a['time']==b['time']==c['time']
            plot.append([1000*num(a['time']),num(a['pitch']),num(b['pitch']),num(c['pitch']),num(c['lo'])])
        cases.append(dict(group=group_name,id='Two-tone turn',caption=f"Start {k[0]} · {float(k[2]):+g} c",
            event='Motion begins',marks=[],data=plot,note='The dotted line tracks the lower component of the pair. Values are in cents from the original center. Choose opposite signs to compare raising and lowering the pitch.'))
remaining=read(root/'real/remaining.csv')
was=read(old.parent/'v0.1.1-dev11/real/remaining.csv')
idx=lambda r:(r['id'],r['path'],r['mode'])
resolved=[dict(r,ending='avoided') for r in was if idx(r) not in set(map(idx,remaining))]
for row in sorted(remaining+resolved,key=lambda x:(-float(x['peak_abs_c']),x['family'],x['id'])):
    key=tuple(row[k]for k in ('id','path','mode'))
    g=[m[key]for m in traces]
    plot=[]
    for a,b,c in zip(*g,strict=True):
        assert a['ms']==b['ms']==c['ms']
        if float(a['ms'])< -110:continue
        plot.append([num(a['ms']),num(a['public']),num(b['public']),num(c['public']),num(a['guide'])])
    cases.append(dict(group=row['ending'],caption=f"{row['family']} · {row['path']} · {float(row['step']):+g} c · {label(row['mode'])} · {row['id']}",id=row['id'],event='Adjustment stops',
                      note=('The dev11 departure was absent in dev12. Times and peak below refer to dev11. ' if row['ending']=='avoided' else '')+f"Cents from the nominal pitch. The guide includes programmed change and drift from a fixed control. Arrival {float(row['arrival_ms']):.1f} ms, departure {float(row['departure_ms']):.1f} ms. Peak error {float(row['peak_abs_c']):.2f} c.",
                      data=plot,marks=[]))
assert len(cases)==333
# The dev10 and dev11 mirror inputs yielded identical output bytes for all alignments.
assert all(r['stream10']==r['stream11']for r in read(root/'real/alignment.csv'))
paired=group(read(root/'real/horn-mirror.csv'),('pad','path','mode'))
def mirror_order(item):
    key,rows=item
    peak=max(abs(float(x['dev12'])-float(x['dev11']))for x in rows)
    return (-peak,key)
for (pad,path,mode),rows in sorted(paired.items(),key=mirror_order):
    plot=[[num(r['ms']),num(r['dev11']),num(r['dev11']),num(r['dev12']),1]for r in rows]
    cases.append(dict(group='mirror',caption=f"Muted horn · {path} · start {int(pad)+1}/9 · {label(mode)}",
        id='Opposite 1-cent changes',event='Adjustment stops',marks=[],data=plot,
        note='Half the difference between raising and lowering the same sample. A value near 1 cent follows the imposed shift. A value below zero indicates a reversal. Equal drifts in both directions cancel. The earlier builds gave identical readings.'))
assert len(cases)==468
pack=json.dumps(cases,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
template=Path(__file__).with_name('viewer.html.in').read_text()
(root/'index.html').write_text(template.replace('@@TRACES@@',pack))
print('Viewer',len(cases),dict(Counter(row['group'] for row in cases)))
