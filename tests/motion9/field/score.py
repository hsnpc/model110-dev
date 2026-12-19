"""Score selected independent references. Preserve original time order and state."""
import csv
import numpy as np
from inspect_audio import data,offset
def rows(n):
    path='piano/piano.csv' if n==85 else 'harps/anchors.csv'
    with open(path) as src:return [r for r in csv.DictReader(src) if int(r.get('clip','85'))==n]
def compare(t,y,a,b,f):
    cut=(t>=a)&(t<b)
    times=t[cut];v=y[cut]
    ok=(v>=f*2**(-1/24))&(v<=f*2**(1/24))
    hit=np.flatnonzero(ok[:-2]&ok[1:-1]&ok[2:])
    return [int(bool(hit.size)),round((times[hit[0]]-a)*1e3) if hit.size else '',len(v),int(ok.sum()),int((v>0).sum()),round(float(np.median(v[v>0])),2) if np.any(v>0) else '']
def main():
    with open('events.csv','w',newline='') as out:
        w=csv.writer(out)
        modes=['ui',7,8]
        w.writerow(['clip','part','note','onset_video_s','hz','end_video_s','confidence','preexisting_ui_match']+[f'{k}_{s}' for k in modes for s in ('hit','first_ms','frames','near','positive','median_positive_hz')])
        for n in [41,84,85]:
            src=rows(n)
            streams=[data(n,k) for k in modes]
            for i,r in enumerate(src):
                if r['confidence']!='high':continue
                a=float(r['onset_s'])+offset[n]; f=float(r['hz'])
                nxt=float(src[i+1]['onset_s'])+offset[n] if i<len(src)-1 else a+2
                b=min(a+(.5 if n==85 else .75),nxt+.10)
                prior=compare(*streams[0],a-.1,a,f)[0]
                w.writerow([n,r.get('section','plucks'),r.get('note',''),round(a,6),f,round(b,6),r['confidence'],prior]+sum([compare(*d,a,b,f) for d in streams],[]))
    with open('events.csv') as g: s=list(csv.DictReader(g))
    with open('summary.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['group','n','matching_before_onset_ui','ui','v007','v008','v008_gained','v008_lost'])
        for name,subset in [(str(n),[r for r in s if int(r['clip'])==n]) for n in (41,84,85)]+[(p,[r for r in s if r['part']==p]) for p in ('up','down','extra')]+[(name,[r for r in s if r['clip']=='85' and l<=float(r['hz'])<h]) for name,l,h in [('piano below C2',0,64),('piano C2-B5',64,1020),('piano C6-E7',1020,2730),('piano F7-C8',2730,5000)]]:
            M=np.array([[int(r[k]) for k in ('preexisting_ui_match','ui_hit','7_hit','8_hit')] for r in subset])
            line=[name,len(subset),*M.sum(axis=0).tolist(),int((M[:,3]>M[:,2]).sum()),int((M[:,3]<M[:,2]).sum())]
            w.writerow(line);print(*line)
if __name__=='__main__':main()
