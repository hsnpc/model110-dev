"""Pair each recording and start, then group by instrument, sensitivity and register."""
from collections import defaultdict, Counter
from reference import read, ident, write
from compare import suite


def timing(row):
    labels=suite.whole(row)
    j=labels.find('+++')
    if j<0:
        assert not row['first_ms']
        return None
    rate=int(row['rate'])
    hop=1050 if rate==44100 else 1144
    start=rate//2+int(row['pad'])
    end=((start+hop-1)//hop+j+2)*hop
    t=round(1000*(end-start)/rate,4)
    assert t==float(row['first_ms'])
    return t


def lock_followup(row):
    labels=suite.whole(row)
    j=labels.find('+++')
    if j<0 or len(labels)<j+6:
        return None
    return labels[j+3:]


def groups(a,b):
    left, right=timing(a),timing(b)
    x, y=suite.whole(a), suite.whole(b)
    assert len(x)==len(y)
    hits=Counter(starts=1,frames=len(x),edited_streams=int(a['sha']!=b['sha']),
                 changed_sequences=int(x!=y),
                 earlier=int(left is not None and right is not None and right<left),
                 later=int(left is not None and right is not None and right>left),
                 lost_lock=int(left is not None and right is None),
                 new_lock=int(left is None and right is not None))
    for version,labels,time in (('dev9',x,left),('dev10',y,right)):
        stats=suite.tally(labels)
        for key in ('lock','empty','bad_run','oct_run'):
            hits[version+'_'+key]=stats[key]
        for deadline in (150,250,500):
            hits[version+'_by_'+str(deadline)]=int(time is not None and time<=deadline)
    tail=lock_followup(a)
    if tail:
        hits['fixed_followup']=1
        for version,labels in (('dev9',tail),('dev10',y[-len(tail):])):
            stats=suite.tally(labels)
            hits[version+'_continuous_note']=int(all(c=='+' for c in labels))
            hits[version+'_late_wrong_run']=stats['bad_run']
            hits[version+'_late_octave_run']=stats['oct_run']
            hits[version+'_late_blank_run']=int('---' in labels)
    return hits


def compare(base,out,dest):
    totals=defaultdict(Counter)
    clips=defaultdict(set)
    keys=set()
    for left,right in zip(read(base/'runs.csv.gz'),read(out/'runs.csv.gz'),strict=True):
        k=ident(left)
        assert k not in keys and ident(right)==k
        keys.add(k)
        details=groups(left,right)
        for field in ('family','band','mode','instrument','id'):
            assert left[field]==right[field]
        family=left['family']
        axes = [('total','All','All'),('family',family,'All'),
                ('instrument',family,left['instrument']),('mode',family,left['mode']),
                ('band',family,left['band'])]
        for g in axes:
            totals[g].update(details)
            clips[g].add(left['id'])
    assert len(keys)==69390
    rows=[dict(axis=axis,family=family,value=value,clips=len(clips[axis,family,value]),**stats)
          for (axis,family,value),stats in sorted(totals.items())]
    head=next(r for r in rows if r['axis']=='total')
    assert (head['frames'],head['dev9_lock'],head['clips'])==(3416735,60126,3247)
    write(dest/'instrument-pairs.csv',[{k:r.get(k,0) for k in head} for r in rows])
    print('All instruments',head,flush=True)
