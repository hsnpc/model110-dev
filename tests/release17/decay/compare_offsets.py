"""Score nine onset phases on all clips and the dense ten-condition panel."""
from report17 import *
def main():
    results=[]
    changes=[]
    upright=[]
    seen=set()
    for prefix in ('offset','balanced'):
        mixed=[]
        for mat in matrix:
            a=read(out/(prefix+'-'+name(*mat)+'.csv'))
            keys={r['id']for r in a}
            assert len(a)==8*len(keys) and len({(r['id'],r['pad'])for r in a})==len(a)
            if prefix=='balanced':assert not keys&seen
            else:assert len(keys)==152
            seen.update(keys)
            a.extend({**r,'pad':'0'} for r in native(mat)if r['id'] in keys)
            assert len(a)==9*len(keys)
            for k in ('early','late','whole'):
                results.append(paired(a,prefix+'-'+name(*mat),k))
            for r in a:
                r['review']=byid[r['id']]['review']
                r['available_ms']=byid[r['id']]['available_ms']
                if r['id']=='meta_049_3':
                    upright.append({k:r[k]for k in ['rate','route','mode','pad','early16','early17','late16','late17','end16','end17']})
                if track(r,'16')!=track(r,'17'):
                    d={k:r[k]for k in 'id family rate route mode pad review'.split()}
                    changes.append(dict(**d,old=track(r,'16'),new=track(r,'17')))
            mixed+=a
        for group,s in [('all',mixed),('primary',[r for r in mixed if primary(r)])]:
            for k in ('early','late','end','whole'):
                results.append(paired(s,prefix+'-'+group,k))
    assert seen==set(byid) and len(upright)==90
    write(out/'start-summary.csv',results)
    write(out/'start-changes.csv',changes)
    write(out/'upright.csv',upright)
    for m in ('standard','strong'):
        z=[r for r in upright if r['rate']=='48000'and r['mode']==m and r['route']=='direct']
        print(m,len(z),[sum(r['late'+v].count('+') for r in z)for v in versions])
        assert len(z)==9 and sum(r['late17'].count('+')for r in z)==189
if __name__=='__main__':main()
