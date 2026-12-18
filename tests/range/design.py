"""Deterministic, source-only selection and design of paired pitch trials."""
from controlled import REFERENCES,SHIFTS
from native import DEV
from prepare import write
from summarize import read,reason
from collections import defaultdict, Counter
import argparse
from pathlib import Path
import math,hashlib,random

FAMILIES={
 'Piano':'Piano FeltUpright KawaiUpright',
 'Bowed':'CelloArco DoubleBassArco ViolinArco ViolaArco PsalteryArco',
 'Plucked':'ClassicalGuitar ElectricBass ElectricGuitar Ukulele Harp CelloPizz DoubleBassPizz ViolinPizz ViolaPizz Guitar DanTranh Harpsichord PsalteryPluck Strumstick',
 'Woodwind':'Bassoon Clarinet Flute FluteNonVibrato FluteVibrato Oboe Piccolo Bagpipe Ocarina AltoFlute AltoSaxVibrato BassClarinet BassFlute BbClarinet EbClarinet SopranoSaxNonVibrato AltoRecorder BassRecorder Saxello SopranoRecorder TenorRecorder TenorSaxophone',
 'Brass':'Tuba Horn Trombone Trumpet BbTrumpetNonVibrato BassTrombone TenorTrombone',
 'Pitched percussion':'Glockenspiel Hang Marimba Timpani TubularBells WaterGlass Xylophone BellsPlastic MarimbaYarn VibraphoneSustain XylophoneRosewood Balafon HandChimes Kalimba Mbira',
 'Free reed':'ButtonAccordion ChromaticHarmonica DiatonicHarmonica',
 'Organ':'PipeOrgan RenaissanceOrgan'
}
MAPPING={name:fam for fam,names in FAMILIES.items() for name in names.split()}
# Count an instrument once even if more than one method of excitation is represented.
NAME={}
for name,group in {
    'Piano':'FeltUpright KawaiUpright Piano','Flute':'Flute FluteNonVibrato FluteVibrato',
    'AcousticGuitar':'ClassicalGuitar Guitar','Marimba':'MarimbaYarn Marimba',
    'Xylophone':'Xylophone XylophoneRosewood','Trumpet':'Trumpet BbTrumpetNonVibrato',
    'Clarinet':'BbClarinet Clarinet','Trombone':'Trombone TenorTrombone',
    'Harmonica':'ChromaticHarmonica DiatonicHarmonica','Organ':'PipeOrgan RenaissanceOrgan',
    'Glockenspiel':'Glockenspiel BellsPlastic','ThumbPiano':'Mbira Kalimba'
}.items():
    for x in group.split():NAME[x]=name
for s in ['Violin','Viola','Cello','DoubleBass','Psaltery']:
    for a in ['Arco','Pizz','Pluck']:NAME[s+a]=s

def category(c):
    name=c['instrument']
    key=int(c['midi'])
    band=('Below A0' if key<21 else 'A0-B1' if key<36 else 'C2-B5' if key<84 else
          'C6-B6' if key<96 else 'C7-C8' if key<=108 else 'Above C8')
    flag=reason(c)
    if key<12 or key>108:flag=(flag+' | outside C0-C8').strip(' |')
    if c['id'].startswith('orch_') and name=='TubularBells':flag=(flag+' | ambiguous strike octave').strip(' |')
    return dict(family=MAPPING[name],kind=NAME.get(name,name),band=band,review=flag)

def case(suite,c,ref=440,shift=0,lock=0,rate=48000,level=0,delay=0,tail=None,taildb='',number=None):
    tag=str(number) if number is not None else f"{c['id']}_{ref}_{shift}_{lock}_{rate}"
    return dict(case=('raw' if suite=='native' else suite)+'_'+tag,suite=suite,id=c['id'],rate=rate,a4=ref,shift=shift,lock=lock,level_db=level,delay_ms=delay,
       tail_id=tail['id'] if tail else '',tail_clip=tail['clip'] if tail else '',tail_hash=tail['clip_sha256'] if tail else '',tail_db=taildb)

def design(clips):
    groups=defaultdict(list)
    R=random.Random(110006)
    population=defaultdict(list)
    chosen=[]
    for c in sorted(clips,key=lambda c:c['id']):
        if c['review'] or float(c['available_ms'])<650:continue
        if int(c['midi'])<=105:
            population[c['family']].append(c)
        if 24<=int(c['midi'])<=105:groups[c['instrument']].append(c)
    for name,g in sorted(groups.items()):
        # Favor a plausible nominal label, with no access to the engine's output.
        eligible=[c for c in g if abs(float(c['ref_delta_c']))<=12] or g
        chosen.append(R.choice(eligible))
    for c in sorted(clips,key=lambda x:x['id']):
        if c['id'].startswith(('meta_092_','meta_104_')) and c not in chosen:chosen.append(c)
    for c in chosen:
        for x in REFERENCES:yield case('reference',c,ref=x)
        for s in SHIFTS:
            if s:yield case('detune',c,shift=s)
        for s in (-200,-100,-51,51,100,200):yield case('locked',c,shift=s,lock=1)
        for rate in [44100]:
            for x in [390,440,490]:yield case('rate',c,ref=x,rate=rate)
    # Each random background is paired to an identical single-note trial.
    for i in range(384):
        family=sorted(population)[i%len(population)]
        c=R.choice(population[family])
        ref=R.randint(390,490)
        cents=round(R.uniform(-150,150),3)
        rate=R.choice([44100,48000])
        kwargs=dict(ref=ref,shift=cents,rate=rate,level=round(R.uniform(-30,0),2),
                    delay=round(R.uniform(0,24),3),number=i)
        yield case('random',c,**kwargs)
        if i%3==0:
            tail=R.choice(population[R.choice(sorted(population))])
            while abs(int(tail['midi'])-int(c['midi']))<3:
                tail=R.choice(population[R.choice(sorted(population))])
            yield case('tail',c,**kwargs,tail=tail,taildb=R.choice([-12,-18,-24]))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    clips=[dict(x,**category(x)) for x in read(a.audio/'clips.csv')]
    write(a.out/'catalog.csv',clips)
    write(a.out/'native.csv',[case('native',c,number=c['id']) for c in clips])
    probes=list(design(clips))
    write(a.out/'probes.csv',probes)
    print('instruments',len(set(x['kind'] for x in clips)),len(set(x['instrument'] for x in clips)),'labels')
    print(Counter(x['family'] for x in clips),Counter(x['suite'] for x in probes))
    selected={p['id'] for p in probes if p['suite']=='reference'}
    print('No static shifts for',set(x['instrument'] for x in clips)-{x['instrument'] for x in clips if x['id'] in selected})
