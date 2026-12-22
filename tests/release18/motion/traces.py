"""Export non-identical observations to check individual latency and settling trade-offs."""
from panel import *
from audit import key
import gzip


def export(old,current,raw17,raw18):
    old_rows=rec.read(old/'inputs.csv')
    new_rows=rec.read(current/'inputs.csv')
    changes={}
    for x,y in zip(old_rows,new_rows,strict=True):
        assert key(x)==key(y) and x['pcm_sha256']==y['pcm_sha256']
        if x['stream_sha256']!=y['stream_sha256']:
            changes.setdefault(x['id'],[]).append(x)
    with np.load(old/'controls.npz',allow_pickle=False)as bundle:
        refs=dict(bundle)
    counts=0
    with gzip.open(current/'trace-changes.csv.gz','wt',newline='')as target:
        writer=csv.writer(target,lineterminator='\n')
        cols='id split path mode t_ms from_stop_ms signal_hz imposed_c reference_c independent_c hz17 hz18 target17 target18 err17 err18'.split()
        # Reject untracked values instead of treating sentinels as phase evidence.
        for tag in ('17','18'):
            for order in range(1,5):
                cols+=['h'+str(order)+'_'+v+'_'+tag for v in ('valid','frequency','amplitude','phase')]
        writer.writerow(cols)
        for name,items in changes.items():
            with np.load(raw17/(name+'.npz'),allow_pickle=False)as a,np.load(raw18/(name+'.npz'),allow_pickle=False)as b:
                for z in items:
                    k,path,mode=name,z['path'],z['mode']
                    ref=float(z['nominal'])
                    t,clock,guide,am,source=a[path]
                    np.testing.assert_array_equal(a[path],b[path])
                    left=a[path+'_'+mode]
                    right=b[path+'_'+mode]
                    np.testing.assert_array_equal(left[:,0],right[:,0])
                    origin='fixed'if path=='through'else 'dry'
                    base=c.near_at(t,refs[k+'_'+origin+'_'+mode],clock)
                    if z['split']=='calibrated':base=np.zeros_like(t)
                    old_e=rec.as_cents(left,ref)-guide-base
                    new_e=rec.as_cents(right,ref)-guide-base
                    for i in np.flatnonzero((left!=right).any(axis=1)):
                        values=[k,z['split'],path,mode,c.num(t[i]*1000),c.num((t[i]-CURVES[path][0][-1])*1000),
                                ref,c.num(guide[i]),c.num(base[i]),c.num(source[i]),left[i,2],right[i,2],
                                left[i,3],right[i,3],c.num(old_e[i]),c.num(new_e[i])]
                        for array in (left,right):
                            for order in range(1,5):
                                j=order*6
                                h=array[i,j:j+6]
                                values.extend([int(h[0]),h[1],h[3],h[5]]if h[0]else [0,'','',''])
                        assert len(values)==len(cols)
                        writer.writerow(values)
                        counts+=1
    print('Changed observations',counts,'on',len(changes),'sources')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('baseline','candidate','raw17','raw18'):
        parser.add_argument('--'+k,type=Path,required=True)
    args=parser.parse_args()
    export(args.baseline,args.candidate,args.raw17,args.raw18)
