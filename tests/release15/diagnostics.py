"""Grouped transitions and harmonic availability on the frozen 2594 windows."""
from piano import load, dump, meta, profiles, s, events, HERE
import re,io,gzip,numpy as np,sys
from pathlib import Path

def count(pairs,folder):
    bytime={r['onset_s']:r for r in events}
    streams={}
    for r in pairs:
        m,pad=r['mode'],r['pad']
        if (m,pad) not in streams:
            streams[m,pad]=[np.loadtxt(io.BytesIO(gzip.decompress((folder/'raw'/f'v0{v}-{m}-{pad}.csv.gz').read_bytes())),
                                     delimiter=',',skiprows=1) for v in (14,15)]
    output=[]
    notes=[]
    for m in profiles:
        traces=[r for r in pairs if r['mode']==m]
        for e in events:
            group=[r for r in traces if r['onset_s']==e['onset_s']]
            assert len(group)==9
            row={k:group[0][k]for k in ['mode','group','seq','note','onset_s']}
            for col in ('strict','grace','gap','near','held','blank','other'):
                for v in ('14','15'):
                    row[col+'_'+v]=sum(int(r[col+'_'+v])for r in group)
            row['gains']=sum(r['strict_14']<r['strict_15']for r in group)
            row['losses']=sum(r['strict_14']>r['strict_15']for r in group)
            row['gain_pads']=' '.join(r['pad']for r in group if r['strict_14']<r['strict_15'])
            row['loss_pads']=' '.join(r['pad']for r in group if r['strict_14']>r['strict_15'])
            notes.append(row)
        for g in ['C6-B6','C7-C8','c8_louder','c8_weaker','other']:
            changed=[]
            cnt={k:0 for k in ['late_prior_14','late_prior_15','any_return_14','any_return_15','return_after_three_14','return_after_three_15','flashes_14','flashes_15','two_hops_14','two_hops_15']}
            for r in traces:
                if r['group']!=g: continue
                x,y=streams[m,r['pad']]
                a=float(r['onset_s'])
                t=float(meta['94']['audio_start_s'])+(x[:,0]-int(r['pad']))/48000
                sl=s.region(t,a,min(a+.5,float(bytime[r['onset_s']]['next_s'])))
                a1,a2=x[sl],y[sl]
                c1,c2=r['classes_14'],r['classes_15']
                assert len(a1)==len(a2)==len(c1)==len(c2)
                for i in np.flatnonzero(a1[:,2]!=a2[:,2]):
                    changed.append((a1[i],a2[i],c1[i],c2[i]))
                for v,c in [('14',c1),('15',c2)]:
                    cnt['late_prior_'+v]+=sum(j=='P' and k>=a+.1 for j,k in zip(c,t[sl]))
                    cnt['any_return_'+v]+=int('T'in c and 'P'in c.split('T',1)[-1])
                    cnt['return_after_three_'+v]+=int('TTT'in c and 'P'in c.split('TTT',1)[-1])
                    for run in re.findall('[^PT-]+',c):
                        cnt['flashes_'+v]+=int(len(run)==1)
                        cnt['two_hops_'+v]+=int(len(run)==2)
            base=dict(mode=m,group=g,changed=len(changed),gained_target=sum(a!='T'and b=='T'for _,_,a,b in changed),
                      displaced_target=sum(a=='T'and b!='T'for _,_,a,b in changed),
                      to_prior=sum(b=='P'for _,_,a,b in changed),to_other=sum(b not in '-TP'for _,_,a,b in changed))
            for i,v in enumerate(('14','15')):
                for k in range(4):base[f'h{k+1}_{v}']=sum(int(r[i][6+k]>0)for r in changed)
            output.append(dict(**base,**cnt))
    return output,notes

if __name__=='__main__':
    p=Path(sys.argv[1])
    for name,data in zip(('changes_by_frame.csv','strikes.csv'),count(load(p/'paired.csv.gz'),p)):
        if '--verify' in sys.argv:
            assert [{k:str(v)for k,v in r.items()}for r in data]==load(p/name)
        else:dump(p/name,data)
