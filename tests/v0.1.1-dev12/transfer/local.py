"""Compare immediate neighbors of changed multi-turn callbacks in the published frequency."""
from timbre import np,Path,sys,save,read
from measure import load,pitch

def assess(work,out):
    dest=out/'series'
    edits=dest/'changes.csv.gz'
    plan=read(dest/'plan.csv')
    changes=load(edits) if edits.is_file() else []
    rows=[]
    for row in changes:
        if row['build']!='dev12':continue
        item=plan[int(row['key'])]
        j=int(row['j'])
        sign=int(row['sign'])
        series=row['sign']+'_'+row['mode']
        entry={k:row[k]for k in ('key','id','mode','sign','j','ms')}
        for version in ('dev11','dev12'):
            with np.load(work/'series'/version/(row['key']+'.npz')) as z:
                x=z[series]
                assert x[j,2]==float(row['hz11' if version=='dev11' else 'hz'])
                p=pitch(x,float(item['grid']))
                t=1000*x[:,30]-float(item['onset'])
                active=(abs(p-x[:,32])<=50)
                for label,k in [('entry',j),('exit',j+1)]:
                    valid=(0<k<len(x) and active[k] and active[k-1] and x[k,3]==x[k-1,3] and 0<=t[k]<240)
                    entry[version+'_'+label]=(p[k]-p[k-1]) if valid else ''
                    entry[version+'_'+label+'_opposite']=int(valid and sign*(p[k]-p[k-1])< -1)
        rows.append(entry)
    save(dest/'neighbors.csv',rows)
if __name__=='__main__':assess(*map(Path,sys.argv[1:]))
