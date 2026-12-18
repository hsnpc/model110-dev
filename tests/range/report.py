"""Summarize unshifted, paired reference and off-pitch experiments."""
from run import *
from collections import defaultdict, Counter
from statistics import median,mean
from design import FAMILIES
from controlled import SHIFTS

def med(xs):return round(median(xs),4) if xs else ''

def summary(rows):
    n=len(rows)
    def total(k):return sum(int(x[k]) for x in rows)
    m={k:total(k) for k in ('stable','no_output','wrong_only','any_wrong','octave','clean','late_full')}
    delays=sorted(float(x['first_hit_ms']) for x in rows if x['first_hit_ms'])
    return dict(n=n,acquired_pct=round(100*m['stable']/n,3),**m,
        first_hit_p50_ms=med(delays),first_hit_p95_ms=delays[math.ceil(.95*len(delays))-1] if delays else '',
        late_full_pct=round(100*m['late_full']/n,3))

def paired(test,base):
    assert len(test)==len(base)
    assert all(x['id']==y['id'] and x['mode']==y['mode'] for x,y in zip(test,base))
    delta=[float(x['first_hit_ms'])-float(y['first_hit_ms']) for x,y in zip(test,base)
           if x['stable']==y['stable']=='1']
    return dict(recovered=sum(x['stable']>y['stable'] for x,y in zip(test,base)),
         lost=sum(x['stable']<y['stable'] for x,y in zip(test,base)),
         shared_success=len(delta),median_first_change_ms=med(delta),
         slower_40ms=sum(t>=40 for t in delta),faster_40ms=sum(t<=-40 for t in delta))

def native(lookup,rows,dest):
    grouped=defaultdict(list)
    for r in rows:
        c=lookup[r['id']]
        parts=[('all','all')]
        parts.extend((k,c[k]) for k in ('family','kind','instrument','band','source','dynamic'))
        parts.append(('family_band',c['family']+'/'+c['band']))
        parts.append(('label_dynamic',c['instrument']+'/'+c['dynamic']))
        for category,group in parts:
            grouped['raw',category,group,r['mode']].append(r)
            if not c['review']:grouped['screened',category,group,r['mode']].append(r)
    write(dest/'summary.csv',[dict(subset=k[0],category=k[1],group=k[2],mode=k[3],**summary(v))
        for k,v in sorted(grouped.items())])
    balanced=[]
    for sub in ('screened','raw'):
        for mode in ('standard','strong'):
            for dim in ('family','kind'):
                allgroups=[summary(rs) for k,rs in grouped.items() if k[0]==sub and k[1]==dim and k[3]==mode]
                stats={metric+'_pct':round(mean(100*r[metric]/r['n'] for r in allgroups),3)
                       for metric in ['stable','no_output','wrong_only','any_wrong','octave','clean','late_full']}
                balanced.append(dict(subset=sub,unit=dim,mode=mode,groups=len(allgroups),**stats))
    write(dest/'balanced.csv',balanced)
    for r in rows:
        c=lookup[r['id']]
        r.update(family=c['family'],review=c['review'],band=c['band'],kind=c['kind'])
    write(dest/'failures.csv',[r for r in rows if r['stable']=='0' or r['any_wrong']=='1'])

def contrasts(rows,dest):
    base={(r['id'],r['mode']):r for r in rows if r['suite']=='reference' and float(r['a4'])==440}
    shifted={(r['id'],r['mode'],r['shift']):r for r in rows if r['suite']=='detune'}
    by_ref={(r['id'],r['mode'],r['a4']):r for r in rows if r['suite']=='reference'}
    random={(r['case'].split('_')[-1],r['mode']):r for r in rows if r['suite']=='random'}
    g=defaultdict(list)
    for r in rows:
        kind=r['suite'];mode=r['mode'];ref=r['a4'];delta=r['shift']
        if kind in ['reference','detune']:
            anchor=base[r['id'],mode]
            if kind=='reference' and float(ref)==440:g['detune',mode,440,0].append((r,r))
        elif kind=='locked':anchor=shifted[r['id'],mode,delta]
        elif kind=='rate':anchor=by_ref[r['id'],mode,ref]
        elif kind=='tail':anchor=random[r['case'].split('_')[-1],mode]
        else: anchor=r
        if kind in ('tail','random'):ref=delta=0
        g[kind,mode,float(ref),int(delta)].append((r,anchor))
    out=[]
    for (kind,mode,ref,delta),pairs in sorted(g.items()):
        new,baseline=zip(*pairs)
        changes=paired(new,baseline)
        if kind=='random':changes={k:'' for k in changes}
        out.append(dict(condition=kind,mode=mode,a4=ref or '',cents=delta if ref else '',
                  **summary(new),**changes))
    write(dest/'paired.csv',out)

def compare(base,proposed,dest):
    changes=[]
    for suite in ['native','probes','controlled']:
        old=read(base/suite/'trials.csv')
        new=read(proposed/suite/'trials.csv')
        by_id={(r['case'],r['mode']):r for r in old}
        if len(by_id)!=len(old) or len(old)!=len(new):raise ValueError(suite)
        for r in new:
            b=by_id.pop((r['case'],r['mode']))
            for key in ('id','rate','a4','shift','lock','level_db','delay_ms','aim_hz','tail_id'):
                if r[key]!=b[key]:raise ValueError(key)
            rec={k:r[k] for k in ('case','mode','suite','id','instrument','note','rate','a4','shift','lock')}
            for k in ('stable','no_output','any_wrong','octave','late_full','first_hit_ms'):
                rec['old_'+k]=b[k];rec['new_'+k]=r[k]
            changes.append(dict(**rec,**paired([r],[b])))
    write(dest/'changes.csv',changes)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--compare',type=Path)
    a=p.parse_args()
    root=a.root
    clips={r['id']:r for r in read(root/'catalog.csv')}
    native(clips,read(root/'native/trials.csv'),root)
    contrasts(read(root/'probes/trials.csv'),root)
    controls=read(root/'controlled/trials.csv')
    groups=defaultdict(list)
    for r in controls:
        kind=('tie' if abs(float(r['shift']))==50 else 'boundary' if 48<=abs(float(r['shift']))<=52 else 'other')
        for key in (kind,'all'):
            groups[key,r['mode'],r['lock']].append(r)
    write(root/'control-summary.csv',[dict(condition=k[0],mode=k[1],lock=k[2],**summary(g),
          full_target=sum(int(x['target_exact_late']) for x in g),
          flips=sum(int(x['target_flips']) for x in g),
          median_abs_c=med([float(x['abs_med_c']) for x in g if x['abs_med_c']]))
          for k,g in sorted(groups.items())])
    if a.compare:compare(a.compare,root,root)

if __name__=='__main__':main()
