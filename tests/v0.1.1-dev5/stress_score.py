"""Paired arrivals and uninterrupted endpoint counts at three follow-up lengths."""
import csv,sys
from pathlib import Path
def load(path):return list(csv.DictReader(path.open()))
def run(root):
    scores=[]
    for suite in ('stress','blind'):
        cases=list(zip(*[load((Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev4/curves' if v=='4' else root)/(suite+v+'.csv')) for v in '45'],strict=True))
        assert len(cases)==540
        for a,b in cases:
            assert all(a[k]==b[k] for k in tuple(a)[:9]+('control','frames','voiced','blank'))
        for name in ['all','turns']+sorted({a['scene'] for a,b in cases}):
            rows=[(a,b) for a,b in cases if name in ('all',a['scene']) or
                  (name=='turns' and a['scene'] not in ('irregular','constant_pair'))]
            q=dict(panel=suite,scene=name,n=len(rows),changed=sum(a['stream']!=b['stream'] for a,b in rows))
            for k in ('opposite','step5','blank','voiced','over5','errors',*[f'hold{c}_{n}' for c in (1,5) for n in (500,1000,2000)]):
                for j,z in enumerate(zip(*rows)):
                    val=sum(float(v[k]) for v in z)
                    q[k+'_'+str(j+4)]=round(val/q['voiced_'+str(j+4)],6) if k=='errors' else int(val)
                if k.startswith('hold'):
                    q[k+'_gain']=sum(int(b[k])>int(a[k]) for a,b in rows)
                    q[k+'_loss']=sum(int(b[k])<int(a[k]) for a,b in rows)
            for k in ('hit1','hit5'):
                both=[(float(a[k]),float(b[k])) for a,b in rows if a[k] and b[k]]
                q[k+'_earlier']=sum(a>b for a,b in both)
                q[k+'_later']=sum(a<b for a,b in both)
                q[k+'_gain']=sum(bool(b[k]) and not a[k] for a,b in rows)
                q[k+'_loss']=sum(bool(a[k]) and not b[k] for a,b in rows)
            scores.append(q)
            if q['changed']:print(name,*[q[k]for k in ('changed','opposite_4','opposite_5','step5_4','step5_5',
               'hold1_2000_gain','hold1_2000_loss','hold5_2000_gain','hold5_2000_loss','hit1_earlier','hit1_later')])
    with (root/'stress-summary.csv').open('w') as f:
        w=csv.DictWriter(f,scores[0],lineterminator='\n')
        w.writeheader();w.writerows(scores)
if __name__=='__main__':run(Path(sys.argv[1]))
