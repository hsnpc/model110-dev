"""Deterministic examples and an independent direct calculation of short retreats."""
import math
from random import Random
from span import windows


def block(data):
    lines=[b'header']
    for sample,pair in enumerate(data):
        if pair is None:
            lines.append(f'{sample},0,0,0'.encode())
        else:
            note,cents=pair
            lines.append(f'{sample},1,{note*2**(cents/1200):.17g},{note}'.encode())
    return b'\n'.join(lines)


def direct(values):
    out={}
    for k,point in enumerate(values):
        if point is None:continue
        root,cents=point
        def interval(width):
            if k<width:return
            readings=values[k-width:k+1]
            if not all(r and r[0]==root for r in readings):return
            return [p for _,p in readings]
        def retreat(hops):
            local=interval(hops+1)
            if not local:return
            x,y=local[0],local[1]
            z=local[-1]
            return max(0,y-max(x,z),min(x,z)-y)
        def opposing(hops):
            local=interval(hops)
            if not local:return
            steps=[b-a for a,b in zip(local,local[1:])]
            return min(sum(abs(x)for x in steps if x>0),sum(abs(x)for x in steps if x<0))
        if interval(2):
            out[k]=[retreat(h)for h in (1,2,3,4)]+[opposing(h)for h in (2,3,4)]
    return out


def verify(data):
    expected=direct(data)
    observed={int(s):z for s,z in windows(block(data))}
    assert observed.keys()==expected.keys()
    for sample,row in expected.items():
        for x,y in zip(observed[sample],row,strict=True):
            if y is None:
                assert x is None
            else:assert math.isclose(x,y,abs_tol=1e-9)


if __name__=='__main__':
    for trace in [[0,3,2.2,1.4,.6,-.2],[0,-4,-3,-2,-1,0,0,1,2],[0,4,1,4,0],[0]*8]:
        verify([(493.81,x)for x in trace])
    random=Random(15)
    for _ in range(500):
        data=[]
        root=440
        for k in range(75):
            if random.random()<.07:root=random.choice([17.8,53,495,1244,4510])
            data.append((root,random.uniform(-46,46))if random.random()>.075 else None)
        verify(data)
    print('All 504 reversal and cumulative-travel traces matched the direct calculation.')
