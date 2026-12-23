"""Recompare both signs on exactly the same callbacks. Also track steps straddling turn onset."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"v0.1.1-dev11/transfer"))
from measure import read, save, Path, sys, np, aligned, pitch, PROFILES
from collections import defaultdict

def extract(work,out):
    builds=('dev10','dev11','dev12')
    plan=read(out/'plan.csv')
    groups=defaultdict(dict)
    for i,r in enumerate(plan):
        groups[r['id'],r['delay'],r['align'],r['ref']][int(r['sign'])]=i
    rows=[]
    steps=[]
    controls=[]
    for (label,delay,align,ref),idx in groups.items():
        data={}
        for v in builds:
            for sign,n in idx.items():
                with np.load(work/v/(str(n)+'.npz')) as f:data[v,sign]=dict(f)
        meta=plan[idx[0]]
        grid=float(meta['grid'])
        for mode in PROFILES:
            control=data['dev10',0][mode]
            source=control[:,31]
            event=float(meta['event'])
            end=float(meta['end'])
            ms=1000*(control[:,30]-event)
            before_end=control[:,30]<end-.016
            base=dict(id=label,delay=delay,align=align,ref=ref,size=meta['size'],mode=mode)
            errors={}
            for v in builds:
                left,right=[aligned(data[v,s][mode],grid,source)for s in (-1,1)]
                errors[v]=.5*(right-left)
            for phase,in_window in [('early',(ms>=0)&(ms<100)),('late',(ms>=100)&(ms<240))]:
                axis=in_window&before_end
                common=axis&np.logical_and.reduce([np.isfinite(z) for z in errors.values()])
                cells=dict(**base,phase=phase,n=sum(axis),valid=sum(common))
                for v,z in errors.items():
                    valid=axis&np.isfinite(z)
                    cells[v+'_valid']=sum(valid)
                    cells[v+'_sum']=sum(abs(z[common]))
                    cells[v+'_above5']=sum(abs(z[common])>5)
                for v in builds[:2]:
                    dif=abs(errors['dev12'])-abs(errors[v])
                    cells[v+'_better']=sum(common&(dif< -1e-6))
                    cells[v+'_worse']=sum(common&(dif>1e-6))
                    cells[v+'_better01']=sum(common&(dif< -.1))
                    cells[v+'_worse01']=sum(common&(dif>.1))
                rows.append(cells)
            for sign in (0,-1,1):
                deltas={};masks={};errors={}
                for v in builds:
                    x=data[v,sign][mode]
                    y=pitch(x,grid)
                    valid=abs(y-x[:,32])<=50.
                    masks[v]=valid[1:]&valid[:-1]&(x[:-1,3]==x[1:,3])
                    deltas[v]=np.diff(y)
                t=ms[1:]
                edge=1000*(control[1:,30]-end)
                exams=[('core',(t>=0)&(t<240)&before_end[1:]),
                       ('extended',(t>=-115)&(t<240)&before_end[1:]),
                       ('tail',(edge>=-20)&(edge<=110))]
                for phase,axis in exams:
                    common=axis&np.logical_and.reduce(list(masks.values()))
                    cells=dict(**base,phase=phase,sign=sign,n=sum(axis),valid=sum(common))
                    for v,z in deltas.items():
                        cells[v+'_valid']=sum(axis&masks[v])
                        cells[v+'_jumps5']=sum(abs(z[common])>5)
                        cells[v+'_opposite']=sum(sign*z[common]< -1)
                        cells[v+'_max']=max(abs(z[common]),default=0)
                    for v in builds[:2]:
                        cells[v+'_new5']=sum(common&(abs(deltas[v])<=5)&(abs(deltas['dev12'])>5))
                        cells[v+'_gone5']=sum(common&(abs(deltas[v])>5)&(abs(deltas['dev12'])<=5))
                        cells[v+'_newopposite']=sum(common&(sign*deltas[v]>= -1)&(sign*deltas['dev12']< -1))
                        cells[v+'_goneopposite']=sum(common&(sign*deltas[v]< -1)&(sign*deltas['dev12']>= -1))
                    if sign:
                        steps.append(cells)
                    else:
                        # A control has neither a second turn nor a requested direction.
                        cells={k:w for k,w in cells.items() if 'opposite' not in k and k!='sign'}
                        for v,z in deltas.items():
                            cells[v+'_jumps1']=sum(abs(z[common])>1)
                        controls.append(cells)
    for group,items in [('support',rows),('steps',steps),('controls',controls)]:
        save(out/(group+'.csv.gz'),items)
        summary=[]
        for label in sorted(set(r['id']for r in items)):
            for phase in sorted(set(r['phase']for r in items)):
                take=[r for r in items if r['phase']==phase and r['id']==label]
                for key in ('all','delay','size','sign','ref','align','mode'):
                    if key!='all' and key not in take[0]:continue
                    for value in sorted(set(r.get(key,'all')for r in take)):
                        block=[r for r in take if r.get(key,'all')==value]
                        r=dict(id=label,phase=phase,axis=key,point=value,trials=len(block))
                        attrs=list(block[0])
                        for k in attrs[attrs.index('n'):]:
                            r[k]=(max if k.endswith('_max') else sum)(z[k]for z in block)
                        if group=='support':
                            for v in builds:
                                r[v+'_mae']=r[v+'_sum']/r['valid'] if r['valid'] else ''
                        summary.append(r)
                        if key=='all':print(r)
        save(out/(group+'-summary.csv'),summary)
if __name__=='__main__':extract(*map(Path,sys.argv[1:]))
