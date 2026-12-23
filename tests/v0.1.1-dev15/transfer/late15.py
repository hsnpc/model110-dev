"""Extend the original 240 ms net response screen for reversals with changed status."""
from hold15 import *
from plateau15 import load

def run():
    root=out.parent
    changes=read(out/'time-changes.csv')
    late=[]
    for item in changes:
        if item['previous']!='dev14' or item['metric']!='net_correct' or item['arm']=='paired':continue
        name=item['id'];mode=item['mode'];arm=item['arm']
        for v in ('13','14','15'):
            main=Path(os.environ['PRIMARY'+v])
            f=main/'long/inputs.csv'if arm=='primary'else work/'mirror'/('dev'+v)/'inputs.csv'
            folder=main/'traces'if arm=='primary'else f.parent
            r=next(z for z in read(f)if key(z)==(name,'reverse',mode))
            with np.load(folder/(name+'.npz')) as pack:
                t=pack['dry'][0]
                y=aligned(pack,'reverse',mode,float(r['nominal']),float(r['drift']),t)[0]
                k=np.flatnonzero(t<start)[-1]
                u=(y-y[k])*np.sign(float(r['amount']))
                latency=confirmed(t,(t>=start)&(t<start+.480)&(u>.1))
                for j in np.flatnonzero((t>=start)&(t<start+.480)):
                    late.append(dict(build='dev'+v,id=name,mode=mode,arm=arm,ms=(t[j]-start)*1000,
                                     directed=u[j],latency_ms=latency,within240=int(latency!=''and latency<240)))
    save(out/'late-net.csv',late)
if __name__=='__main__':run()
