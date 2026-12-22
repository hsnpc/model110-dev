"""Secondary sensitivity analysis using each release's own unturned control."""
from settle import *
from collections import defaultdict


def collect(scratch,out):
    result=[]
    inputs=rec.read(out/'inputs.csv')
    frozen={(r['id'],r['mode'],r['path']):r for r in rec.read(out/'trials.csv')}
    for z in rec.read(out/'panel.csv'):
        if z['split']=='calibrated':continue
        k=z['id']
        chosen=[v for v in inputs if v['id']==k]
        with np.load(scratch/(k+'.npz'),allow_pickle=False)as archive:
            data=dict(archive)
        refs={}
        for r in chosen:
            if r['path'] in ('dry','fixed'):
                name=r['path']+'_'+r['mode']
                refs[k+'_'+name]=rec.as_cents(data[name],float(r['nominal']))
            if r['path']=='dry':continue
            pair=score(r,data,refs,None)
            left=frozen[k,r['mode'],r['path']]
            m={s:r[s]for s in ('id','split','family','mode','path')}
            for name in ('end_reference','crossed','hit3','held','held_1','held_5','end_ok','end_paired',
                         'end_over5','end_error','back5','low_paired','low_over5'):
                m['frozen_'+name]=float(left[name])
                m['local_'+name]=pair[name]
            result.append(m)
    rec.csv_write(out/'sensitivity.csv',result)
    sums=defaultdict(list)
    for r in result:
        scene='static' if r['path']=='fixed' else 'movement'
        for f in ('all',r['split']):
            sums[scene,f].append(r)
    groups=[]
    for (scene,name),rows in sums.items():
        summary=dict(scene=scene,split=name,n=len(rows))
        for k in list(rows[0])[5:]:
            summary[k]=num(sum(r[k]for r in rows))
        for metric in ('held','held_1','held_5'):
            summary['coefficients_changed_'+metric]=sum(r['frozen_'+metric]!=r['local_'+metric]for r in rows)
        groups.append(summary)
        print(scene,name,{k:v for k,v in summary.items()if k.endswith('held')or k.endswith('held_1')or k.endswith('held_5')})
    rec.csv_write(out/'sensitivity-summary.csv',groups)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scratch',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    collect(args.scratch,args.out)
