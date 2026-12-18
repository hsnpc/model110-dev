"""Join the guarded real-note run to stock trials without conflating pitch and labels."""
from report import *

def evaluate(root):
    baseline={(r['case'],r['mode']):r for folder in ['native','probes'] for r in read(root/folder/'trials.csv')}
    rows=read(root/'guarded/trials.csv')
    clips={r['id']:r for r in read(root/'catalog.csv')}
    groups=defaultdict(list)
    changes=[]
    for r in rows:
        prev=baseline.pop((r['case'],r['mode']))
        assert all(r[k]==prev[k] for k in ('aim_hz','id','gain_scale','shift','a4','rate','mode'))
        c=clips[r['id']]
        for sub in ['raw']+([] if c['review'] else ['screened']):
            for by in ['all',c['family']]:
                groups[sub,r['suite'],r['a4'],r['mode'],by].append((r,prev))
        if r!=prev:
            diff={k:r[k] for k in ['case','mode','id','instrument','note','a4','suite']}
            diff['changed_fields']=' '.join(k for k in r if r[k]!=prev[k])
            for field in ['stable','late_full','first_hit_ms','any_wrong','octave','track','late_resid_c']:
                diff['stock_'+field]=prev[field]
                diff['guarded_'+field]=r[field]
            changes.append(diff)
    sums=[]
    for (sub,suite,ref,mode,group),pairs in sorted(groups.items()):
        new,old=zip(*pairs)
        sums.append(dict(subset=sub,suite=suite,a4=ref,mode=mode,group=group,
            **summary(new),**paired(new,old),changed_record=sum(a!=b for a,b in pairs),
            changed_track=sum(a['track']!=b['track'] for a,b in pairs),
            extra_octave=sum(a['octave']>b['octave'] for a,b in pairs),
            fewer_octave=sum(a['octave']<b['octave'] for a,b in pairs),
            new_wrong=sum(a['any_wrong']>b['any_wrong'] for a,b in pairs),
            lost_full=sum(a['late_full']<b['late_full'] for a,b in pairs)))
    write(root/'guarded/summary.csv',sums)
    write(root/'guarded/differences.csv',changes or [dict(case='No changes')])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    evaluate(p.parse_args().root)
