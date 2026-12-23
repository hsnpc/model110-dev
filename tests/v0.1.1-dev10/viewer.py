"""Pack observer callbacks and labels into a self-contained offline chart."""
from pathlib import Path
import json,sys,math,csv,collections,gzip

def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return list(csv.DictReader(f))

def k(r):return r['id'],r['path'],r['mode']
def number(v):
    if v and math.isfinite(float(v)):return round(float(v),5)
def build(root):
    real=root/'real'
    index={k(r):r for r in read(real/'stage-cases.csv')}
    flags={k(r):r for r in read(real/'departure-ledger.csv')}
    status=collections.defaultdict(list)
    for a,b in zip(read(root/'baseline/observer.csv.gz'),read(real/'observer.csv.gz'),strict=True):
        assert k(a)==k(b) and a['ms']==b['ms']
        if -110<=float(a['ms'])<=610:
            values=[a[q] for q in ('ms','guide','src','raw','median','pll','fused','filtered','pre','public')]+[b['public']]
            status[k(a)].append([number(v) for v in values])
    data=[]
    for (name,path,mode),r in index.items():
        key=name,path,mode
        f=flags.get(key,{})
        state='Control' if r['dev9_loss']=='0' else 'Recovered' if r['dev10_loss']=='0' else 'Open'
        bucket='Above 5' if f.get('dev9_over5_run')=='1' else 'Above 1' if f.get('dev9_over1_run')=='1' else 'Narrow'
        data.append(dict(name=name,mode=mode,path=path,family=r['family'],state=state,bucket=bucket,amount=float(r['amount']),
                         peak=number(r['dev9_peak_ms']),arrival=number(f.get('arrival_ms')),frames=status[key],
                         final=int(f.get('dev10_terminal3','0')),edits=int(r['edited'])))
    info=collections.Counter(z['state'] for z in data)
    assert info['Recovered']+info['Open']==88 and info['Control']==32
    rank=['Recovered','Open','Control']
    data.sort(key=lambda r:(rank.index(r['state']),r['bucket']!='Above 5',r['family'],r['name'],r['path'],r['mode']))
    tmpl=Path(__file__).with_name('viewer.html.in').read_text()
    page=tmpl.replace('/*ROWS*/[]',json.dumps(data,separators=(',',':'),allow_nan=False).replace('</','<\\/'))
    (root/'index.html').write_text(page)
    print('Exported',len(data),'traces',dict(info))
if __name__=='__main__':build(Path(sys.argv[1]))
