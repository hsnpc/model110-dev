"""Write the paired evidence tables from audited CSV summaries."""
from pathlib import Path
import sys

from capture import read


COHORTS = {'primary':'Primary', 'extra':'Extra starts', 'transfer':'Direct transfer', 'historical':'Historical'}
PROFILES = {'standard':'Pro Standard', 'prostrong':'Pro Strong', 'basic':'Basic Strong'}


def table(lines, header, rows):
    lines.extend(['| '+' | '.join(header)+' |', '|'+ '|'.join('---' for _ in header)+'|'])
    for row in rows:
        assert len(header)==len(row)
        lines.append('| '+' | '.join(map(str,row))+' |')
    lines.append('')


def pair(row,key,counts=False):
    old,new=row[key+'_old'],row[key+'_new']
    if counts:
        return f"{old} → {new} (+{row[key+'_add']} / −{row[key+'_drop']})"
    return f'{old} → {new}' if old!=new else old


def delays(row):
    return [row['shared_arrivals'],row['earlier'],row['later'],
            ' / '.join(str(round(float(row[h]),1)) if row[h] else '–' for h in
                       ('delta_ms_min','delta_ms_p50','delta_ms_max')),
            pair(row,'p50'),pair(row,'p90')]



def details(path):
    """Per-case caution checks use the same movement keys as the headline counts."""
    grouped={}
    files=[path,path/'transfer',path/'confirm',path/'confirm/transfer']
    for folder in files:
        trials=read(folder/'trials.csv')
        for i in range(0,len(trials),5):
            a,b,own,x,y=trials[i:i+5]
            title=COHORTS[a['panel']]
            if a['split']=='confirm':
                title='Confirmation '+title.lower()
            grouped.setdefault(title,[]).append((a,b,x,y))
    lines=['## Agreement and timing tradeoffs','',
        'For every ±5-cent hold gained against the fixed control, the next table checks the same '
        'trial against the independent spectral guide. Some already passed that check in dev1. A '
        'missing guide stays unscored. An unsupported spectral guide can still have useful samples '
        'within the scoring window.','']
    counts=[]
    details=[]
    spectral_issues=[]
    for title,entries in grouped.items():
        gained=[(a,b,x,y) for a,b,x,y in entries if a['hold5']=='0' and b['hold5']=='1']
        corroborated=sum(x['hold5']=='0' and y['hold5']=='1' for _,_,x,y in gained)
        kept=sum(x['hold5']=='1' and y['hold5']=='1' for _,_,x,y in gained)
        unsupported=sum(y['supported']=='0' for _,_,x,y in gained)
        failed=len(gained)-corroborated-kept-unsupported
        counts.append([title,len(gained),len({a['id'] for a,_,_,_ in gained}),corroborated,kept,unsupported,failed])
        for a,b,x,y in entries:
            def value(v):
                return str(round(float(v),2)) if v else '–'
            if ((x['ms'] and y['ms'] and float(y['ms'])>float(x['ms'])) or
                    x['arrival']>y['arrival'] or x['strict']>y['strict'] or x['hold5']>y['hold5'] or
                    y['new_back5']=='1'):
                spectral_issues.append([title,x['id'],PROFILES[x['mode']],x['path']+' '+x['direction'],
                    value(x['ms'])+' → '+value(y['ms']),value(a['ms'])+' → '+value(b['ms']),
                    value(x['max_error'])+' → '+value(y['max_error']),x['hold5']+' → '+y['hold5']])
            events=[]
            if a['arrival']=='1' and b['arrival']=='0':
                events.append('Lost strict arrival')
            if a['strict']=='1' and b['strict']=='0':
                events.append('Lost strict hold')
            if a['hold5']=='1' and b['hold5']=='0':
                events.append('Lost ±5 c hold')
            if a['lost']!='1' and b['lost']=='1':
                events.append('Strict departure')
            if b['new_back5']=='1':
                events.append('New interruption')
            if b['ms'] and a['ms'] and float(b['ms'])>float(a['ms']):
                events.append('Later arrival')
            if events:
                details.append([title,a['id'],PROFILES[a['mode']],a['path']+' '+a['direction'],', '.join(events),
                    value(a['ms'])+' → '+value(b['ms']),value(a['max_error'])+' → '+value(b['max_error']),
                    a['hold5']+' → '+b['hold5']])
    table(lines,['Panel','Gains','Recordings','Spectral gain','Already held','No guide','Outside band'],counts)
    if details:
        lines.extend(['### Individual fixed-control cautions','',
          'Rows include a newly lost strict arrival or hold, later arrival, new departure, or '
          'new interruption. A dash means there was no arrival or no evaluable error. Peak '
          'error uses paired readings in the endpoint window. A strict departure can follow a '
          'newly successful or much earlier arrival.',''])
        table(lines,['Panel','Recording','Profile','Motion','Event','Arrival ms','Peak error c','±5 c hold'],details)
    if spectral_issues:
        lines.extend(['### Independent spectral cautions','',
          'These cases were later or lost an arrival or a hold under the independent spectral '
          'reference, or showed a newly interrupted landing. Its timing can disagree with '
          'a time-mapped stationary reference. The final two columns use the spectral guide.',''])
        table(lines,['Panel','Recording','Profile','Motion','Spectral arrival ms','Fixed arrival ms',
                     'Peak error c','±5 c hold'],spectral_issues)
    return lines


def generate(folder):
    summary=read(folder/'summary.csv')+read(folder/'transfer/summary.csv')
    index={(r['panel'],r['axis'],r['value'],r['comparison']):r for r in summary}
    assert len(summary)==len(index)
    def pick(p,axis='all',value='all',ref='fixed'):
        return index[p,axis,value,ref]
    confirm=read(folder/'confirm/summary.csv')+read(folder/'confirm/transfer/summary.csv')
    results=[r for r in confirm if r['axis']=='all' and r['comparison']!='own']
    assert len(results)==4
    lines=['# Bidirectional tuning on recorded instruments','',
           '[Replay and definitions](../../../tests/v0.1.1-dev2/reversals/README.md) · '
           '[Primary and diagnostic trials](trials.csv) · [Direct transfer](transfer/trials.csv) · '
           '[Source roster](plan.csv) · [Input hashes](streams.csv)','',
           'The primary comparison puts both builds against the same time-mapped dev1 control. '
           'Each row counts paired attempts. Repeated alignments, profiles and curves share source audio. '
           'Paired columns read dev1 → dev2. Equal values may be printed once. '
           'Parentheses show cases added and removed. For error metrics an addition is a regression.','',
           '## What changed after the last turn','']
    table(lines,['Panel','Cases','Supported','Strict arrival','Strict hold','±5 c hold','All legs and ±5 c hold'],
          [[name,r['n'],pair(r,'supported'),*(pair(r,k,True) for k in ('arrival','strict','hold5','verified5'))]
           for p,name in COHORTS.items() for r in [pick(p)]])
    lines.extend(['The primary panel uses 96 recordings across eight families. The extra panel rotates '
        'the analysis start on 16 of those recordings. Direct transfer applies the historical two-leg curve '
        'and direct input profile to all 96. Historical results cover three known problem clips at nine '
        'starts in two modes and two polarities. They are diagnostic examples with high repetition.','',
        'The strict tolerance is a quarter of final displacement capped at one cent. '
        'A hold requires at least 90% of scheduled observations and the last three in tolerance. '
        'Controls without enough valid samples stay in the denominator. The last column also requires '
        'three consecutive observations past half of each signed destination on the way there. '
        'A correct endpoint alone can mask a missed reversal.','',
        '## Time to the third consecutive strict match','',
        'Signed deltas in milliseconds are measured only for turns that arrived under both builds. '
        'Negative values mean faster response. Each build’s own p50 and p90 exclude its misses.',''])
    table(lines,['Panel','Shared','Earlier','Later','Minimum / median / maximum Δ ms','p50 ms','p90 ms'],
        [[f'{name} {val}',*delays(pick(p,'direction',val))]
         for p,name in COHORTS.items() for val in ('down-up','up-down')])
    lines.extend(['## Continuity and departures','',
        'Early errors are paired readings beyond five cents in the first 100 ms after stopping. '
        'An interruption is a single jump of more than five cents from inside the ±5-cent band '
        'back to the side of the earlier pitch. A later loss requires three consecutive strict '
        'misses following a strict arrival, including missing controls. These tests can disagree. '
        'A late blank or a departure over 50 cents is counted per scheduled endpoint observation.',''])
    table(lines,['Panel','Early errors / valid','Interrupted turns','Later losses','Final strict triplet',
                 'Late blanks','Late departures','Three-step overshoot'],
        [[name,f"{r['early_bad_old']}/{r['early_pairs_old']} → {r['early_bad_new']}/{r['early_pairs_new']}",
          pair(r,'back5',True),pair(r,'lost'),pair(r,'final3'),pair(r,'blank'),pair(r,'wrong'),pair(r,'overshoot3')]
         for p,name in COHORTS.items() for r in [pick(p)]])
    lines.extend(['Frame-level changes are available for the [main replay](changed-frames.csv) and '
                  '[direct transfer](transfer/changed-frames.csv). For trial-level interruptions, filter '
                  'the corresponding trials table on `label=fixed` and `new_back5=1`.','',
                  '## Development and reserved recordings','',
                  'The development and originally reserved halves use disjoint upstream recording hashes. '
        'After the initial candidate sweep, four previously reserved clips were used to diagnose '
        'an arrival loss or interruptions. Their identifiers are listed below. The archived split '
        'labels are retained for reproducibility, and this table is exploratory. '
                  'The primary and transfer panels reuse the same split. An upstream recording can '
                  'contribute both a gain and a loss in different profiles or directions.',''])
    table(lines,['Panel','Split','Cases','Eligible','Strict hold','±5 c hold','Sources gaining / losing ±5 c','Interrupted turns'],
        [[name,split,r['n'],pair(r,'supported'),pair(r,'strict',True),pair(r,'hold5',True),
          r['hold5_src_add']+' / '+r['hold5_src_drop'],pair(r,'back5',True)]
         for p,name in COHORTS.items() if p!='historical'
         for split in ('dev','reserved') for r in [pick(p,'split',split)]])
    lines.extend(['The four recordings brought into diagnostic review were '
                  '`orch_contrabasssusnv_059_v1_75e911`, `orch_flutesusvib_088_v1_6eab0a`, '
                  '`ext_diatonicharmonica_064_7fa252d8` and `ext_renaissanceorgan_054_869dc091`.','',
                  '## Fresh confirmation','',
                  'The [new roster](confirm/plan.csv) covers 24 separate source recordings, three per family. '
                  'The roster was locked before its candidate replay. '
                  'The [main tests](confirm/trials.csv) use the same five signed path pairs in three microphone profiles. '
                  'The [direct transfer tests](confirm/transfer/trials.csv) apply the historical curve in both directions. '
                  'These panels use the same 24 recordings.',''])
    table(lines,['Panel','Guide','Cases','Eligible','Strict arrival','Strict hold','±5 c hold','Verified ±5 c','Interruptions'],
          [[COHORTS[r['panel']],'Fixed' if r['comparison']=='fixed' else 'Spectral',r['n'],pair(r,'supported'),
            *(pair(r,k,True) for k in ('arrival','strict','hold5','verified5','back5'))] for r in results])
    table(lines,['Confirmation','Shared','Earlier','Later','Minimum / median / maximum Δ ms','p50 ms','p90 ms'],
          [[COHORTS[r['panel']]+' '+r['value'],*delays(r)] for r in confirm
           if r['axis']=='direction' and r['comparison']=='fixed'])
    table(lines,['Confirmation','Paired early errors / valid','Late blanks','Late departures','Strict losses',
                 'Final strict triplet','Offsets over destination for three frames'],
        [[COHORTS[r['panel']],
          f"{r['early_bad_old']}/{r['early_pairs_old']} → {r['early_bad_new']}/{r['early_pairs_new']}",
          pair(r,'blank'),pair(r,'wrong'),pair(r,'lost'),pair(r,'final3'),pair(r,'overshoot3')]
         for r in results if r['comparison']=='fixed'])
    lines.extend(['## Cross-checks','', 
        'The per-build comparison uses each engine’s own stationary output. The independent guide '
        'is a partial-consensus estimate from the original recording. Its coverage varies with '
        'instrument, decay and the available analysis window. It is approximate, especially during '
        'vibrato or inharmonic decay. Reference changes alone can alter a relative-motion score.',''])
    table(lines,['Panel','Reference','Supported','Strict arrival','Strict hold','±5 c hold','Interrupted turns'],
        [[name,desc,pair(r,'supported'),*(pair(r,k,True) for k in ('arrival','strict','hold5','back5'))]
         for p,name in COHORTS.items() for code,desc in [('own','Per build'),('spectral2','Partial consensus')]
         for r in [pick(p,ref=code)]])
    lines.extend(['## Instrument families',''])
    families=sorted({r['value'] for r in summary if r['axis']=='family'})
    table(lines,['Family','Primary strict arrival','Primary strict hold','Primary ±5 c','Transfer strict arrival',
                 'Transfer strict hold','Transfer ±5 c'],
        [[family,*(pair(pick(p,'family',family),k) for p in ('primary','transfer') for k in ('arrival','strict','hold5'))]
         for family in families])
    lines.extend(['## Profile and path',''])
    table(lines,['Panel','Cases','Strict arrival','Strict hold','±5 c hold','Interrupted turns'],
        [[name,r['n'],*(pair(r,k,True) for k in ('arrival','strict','hold5','back5'))]
         for name,r in ([(desc,pick('primary','mode',mode)) for mode,desc in PROFILES.items()]+
            [(path,pick('primary','path',path)) for path in ('fast','slow','repeat','dip','late')]+
            [(desc,pick('historical','clip',ident)) for ident,desc in [
                ('ext_handchimes_070_30f2180a','Hand chime B♭4'),
                ('plk_bag_067_004','Bagpipe G4'),
                ('ext_sopranorecorder_096_e65020d1','Soprano recorder C7')]])])
    lines.extend(['Compare motion paths within their own scoring windows. The historical and direct-transfer '
                  'curves keep the original direct signal level. The other two panels simulate microphone '
                  'pre-gain, use different detuning and have different stop times. A low hold count on '
                  'one path should not be interpreted as an instrument-wide detection rate.',''])
    lines.extend(details(folder))
    if (folder/'pilots.csv').exists():
        lines.extend(['## Candidate history','',
            'The first diagnostic correction produced short-lived improvements followed by large '
            'backward steps. Rechecking the current waveform on later updates reduced these jumps. '
            'The [pilot ledger](pilots.csv) identifies native builds and test coverage. P2 covers only '
            'the three known clips. P7 is the first full comparison on the initial roster. '
            'P9 and P10 each replayed the 270 streams changed by P7, retaining previous observations '
            'elsewhere. A complete replay then covered P10, including both confirmation panels. '
            'The final P13 revision reran all 234 affected streams outside confirmation and all '
            '1,008 confirmation streams. See the [post-freeze audit](amendment/README.md) for source '
            'checks, reused observations and pre-stop frame differences. Candidate numbers are '
            'internal experiments.',''])
        pilot = read(folder/'pilots.csv')
        table(lines,['Pass','Panel','Strict arrival','Strict hold','±5 c hold','Interrupted turns','Later loss'],
            [[r['stage'],COHORTS[r['cohort']],r['arrival'],r['strict'],r['hold5'],r['back5'],r['lost']]
              for r in pilot if r['cohort']!='extra']+
            [['Final',name,*(pick(p)[key+'_new'] for key in ('arrival','strict','hold5','back5','lost'))]
             for p,name in COHORTS.items() if p!='extra'])
        lines.extend(['The candidate table deliberately excludes the extra start rotations, whose '
                      'full results are listed above. An interruption refers to a short backward step. '
                      'A strict loss can also occur when a case reaches the narrow band earlier but '
                      'briefly drifts by one to five cents before settling.',''])
    return '\n'.join(lines)


if __name__=='__main__':
    directory=Path(sys.argv[1])
    (directory/'README.md').write_text(generate(directory),encoding='utf-8')
