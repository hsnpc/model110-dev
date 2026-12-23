"""Inspect both controls at the first large re-departure in each extra half-second trial."""
from pathlib import Path
import sys
import numpy as np

from compact import data, save


def inspect(work,out):
    results=[]
    plans={(r['schedule'],r['id']):r for r in data(out/'plans.csv')}
    for row in data(out/'paired.csv.gz'):
        label=row['schedule']
        if (not label.startswith('extra') or row['follow']!='0.5' or row['guide']!='fixed'
                or (row['departure5_dev9']=='0' and row['departure5_dev10']=='0')):
            continue
        meta=plans[label,row['id']]
        key=row['key']+'_'+row['mode']+'_'
        route='turn' if row['path']=='turn' else 'shapedturn'
        base='dry' if route=='turn' else 'shaped'
        folder=work/label
        with np.load(folder/'dev9/traces.npz') as x, np.load(folder/'dev10/traces.npz') as y:
            a=x[key+route]
            b=y[key+route]
            control=x[key+base]
        mapped=np.where(abs(control[1]-control[6])<=50,control[1],np.nan)
        fixed=np.interp(a[3],control[3],mapped,left=np.nan,right=np.nan)+a[5]
        partial=a[4]+a[5]+a[6]
        clock=a[0]-float(meta['stop'])
        v='dev9' if row['departure5_dev9']=='1' else 'dev10'
        start=int(np.argmin(abs(clock*1000-float(row['arrival_ms_'+v]))))
        err=abs((a if v=='dev9' else b)[1]-fixed)
        after=(np.arange(len(a[0]))>start)&(clock<=.5)
        large=after&(err>5)&(err<=50)
        i=np.flatnonzero(large[2:]&large[1:-1]&large[:-2])[0]
        for j in range(i,i+3):
            item={k:row[k] for k in ['schedule','id','family','path','mode','amp']}
            item.update(nominal_hz=meta['hz'],anchor=v,ms=1000*clock[j],dev9=a[1,j],dev10=b[1,j],
                        fixed=fixed[j],partial=partial[j] if np.isfinite(partial[j]) else '')
            results.append(item)
    save(out/'large-returns.csv',results)


if __name__=='__main__':
    inspect(*map(Path,sys.argv[1:]))
