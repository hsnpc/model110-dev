"""Audit threshold crossings in the ocarina and muted trumpet alignment panels."""
from pathlib import Path
from collections import defaultdict
import math
import os
import tempfile

from reference import read, write, rings
from recapture import PAST,TAGS
import limits


def stream(study,row):
    return ((row.get('id') or 'plk_oca_073_002'),row['rate'],row.get('route','direct'),
            row['mode'],row['align'],row['pad'])


def changes(folder):
    folders = {**PAST, 'dev15':folder}
    for study in ('ocarina','muted'):
        all_steps = {}
        streams = {}
        for tag,source in folders.items():
            suffix = '_sha' if study=='ocarina' else '_mono'
            for r in read(source/(study+'-streams.csv')):
                key = stream(study,r)
                point = streams.setdefault(key, dict(pcm=r['pcm'],strobe=r['strobe']))
                assert point['pcm']==r['pcm'] and point['strobe']==r['strobe']
                point[tag] = r[tag+suffix]
            table,metric = ('ocarina-frames.csv.gz','_excursion') if study=='ocarina' else ('muted-changes.csv','_excursion_c')
            for r in read(source/table):
                key = (stream(study,r),int(r['sample']))
                base = (float(r['dev9'+metric]),float(r['dev9_hz']))
                slot = all_steps.setdefault(key,dict.fromkeys((*TAGS,'dev9'),base))
                assert slot['dev9']==base
                slot[tag] = (float(r[tag+metric]),float(r[tag+'_hz']))
        results=defaultdict(list)
        for (key,sample),steps in sorted(all_steps.items()):
            x,y,z=[steps[t][0]for t in TAGS]
            if (y>1)==(z>1) and (y>3)==(z>3):continue
            event={'study':study,'sample':sample}
            for tag in TAGS:
                event[tag+'_excursion_c'],event[tag+'_hz']=steps[tag]
            results[key].append(event)
        for key,events in results.items():
            yield key, streams[key], events


def run(root,players):
    dest=root/'compact'
    report=[]
    for key,hashes,events in changes(dest):
        ident,rate,route,mode,align,pad=key
        metadata=dict(id=ident,rate=rate,route=route,mode=mode,align=align,pad=pad)
        data=bytes(4*int(pad))+(root/'lab/pcm'/f'{ident}-{rate}-{route}').read_bytes()
        assert rings.sha(data)==hashes['pcm']
        with tempfile.TemporaryDirectory(dir=root) as work:
            file=Path(work)/'input'
            file.write_bytes(data)
            left,previous,a=limits.trace(players[0],file,metadata,hashes['dev14'])
            right,current,b=limits.trace(players[1],file,metadata,hashes['dev15'])
            assert left==right and a==b
        hop=1050 if rate=='44100' else 1144
        for row in events:
            s=row['sample']
            t=1000*((s-int(pad))/int(rate)-.5)
            change=1200*math.log2(row['dev15_hz']/row['dev14_hz'])
            record=metadata|row|dict(ms=t,delta_c=change,center_raw_c=left[s]['raw_c'],
                                     shared_filtered_c=left[s]['filtered_c'])
            for side,label in [(previous,'dev14'),(current,'dev15')]:
                for point,n in [('prior',s-hop),('center',s),('next',s+hop)]:
                    record[label+'_'+point]=side[n]
            report.append(record)
    write(dest/'alignment-crossings.csv',report,None if report else ['id','rate','mode','align','pad','study','sample'])
    print('Alignment tests',len(report),'crossings vs dev14. All input, strobe and shared measurements matched.',flush=True)


if __name__=='__main__':
    path=Path(os.environ['SCRATCH'])/'next'
    run(path,limits.drivers(path))
