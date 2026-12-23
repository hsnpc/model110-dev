"""Group frequency differences by source clip so repeated starts remain visible."""
from collections import defaultdict
from statistics import mean
from reference import ident, read, write
from compare import suite


def by_clip(dest):
    changed = defaultdict(list)
    neighbors = defaultdict(list)
    episodes = defaultdict(list)
    branches = defaultdict(set)
    guides = defaultdict(list)
    labels = ('long','short','center_long','center_short','upper','root','center_upper','center_root','piano','center_piano')
    for r in read(dest/'changed.csv'):
        changed[r['id']].append(r)
    if not changed:
        return
    for r in read(dest/'neighbors.csv'):
        neighbors[r['id']].append(r)
    for r in read(dest/'limits-frames.csv'):
        branches[r['id']].add(r['branch'])
    for r in read(dest/'excursions.csv'):
        episodes[r['id']].append(r)
    def record(row, key, old, new):
        if old != '':
            guides[row['id'],key].append((abs(float(old)),abs(float(new))))
    for r in read(dest/'local.csv'):
        for key in labels[:4]:
            record(r,key,r[key+'_dev9'],r[key+'_dev13'])
    for r in read(dest/'all-partials.csv'):
        if r['windows'] != '100/160':
            continue
        prefix = '' if float(r['delay_hops']) == 0 else 'center_'
        for name in ('upper','root'):
            record(r,prefix+name,r['dev9_'+name+'_c'],r['dev13_'+name+'_c'])
    if (dest/'piano-fit.csv').exists():
        for r in read(dest/'piano-fit.csv'):
            record(r,'piano' if float(r['delay_hops'])==0 else 'center_piano',r['dev9_error'],r['dev13_error'])
    output, references = [], []
    for clip, frames in sorted(changed.items()):
        row = dict(family=frames[0]['family'], instrument=suite.catalog[clip]['instrument'], id=clip, note=frames[0]['note'])
        max_change = max(abs(float(r['delta_cents'])) for r in frames)
        events = episodes[clip]
        item = row | dict(changed_starts=len({ident(r) for r in frames}), frames=len(frames),
                          max_c=max_change, branches=' '.join(sorted(branches[clip])),
                          runs=len(events), supported=sum(r['supported']=='1' for r in events))
        for tag in ('dev9','dev13'):
            item[tag+'_max_run_excursion_c'] = max((float(r[tag+'_c']) for r in events if r['supported']=='1'), default='')
        for kind in ('step','excursion'):
            for threshold, suffix in ((.05,'005'),(.1,'01'),(.25,'025'),(1,'1'),(3,'3'),(5,'5')):
                field = kind+'_'+suffix
                before,after = [sum(float(r[tag+'_'+kind+'_c'])>threshold for r in neighbors[clip]
                                    if r[tag+'_'+kind+'_c']!='') for tag in ('dev9','dev13')]
                item['net_'+field] = after-before
        output.append(item)
        for name in labels:
            values = guides[clip,name]
            if values:
                references.append(row|dict(guide=name,frames=len(frames),supported=len(values),
                              closer=sum(a>b for a,b in values),farther=sum(a<b for a,b in values),
                              dev9_mae_c=mean(a for a,b in values),dev13_mae_c=mean(b for a,b in values)))
    write(dest/'changed-clips.csv',output)
    if references:
        write(dest/'guide-by-clip.csv',references)
