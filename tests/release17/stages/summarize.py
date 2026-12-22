"""Summarize events and scoring passes without counting a seed as an independent note."""
from collections import Counter, defaultdict
from pathlib import Path
import sys
from replay import load, save, PILOT


def observed(c):
    return ' '.join(map(str, sorted(set(map(int, c)))))


def group(c):
    return next(iter(c)) if len(c) == 1 else ('mixed' if c else 'none')


def tailrun(bits):
    return len(bits) - len(''.join(bits).rstrip('1'))


def summarize(path):
    history = load(path/'history.csv')
    scoring = load(path/'seeds.csv')
    codes = {r['line']: r['reason'] for r in load(path/'codes.csv')}
    prior = load(PILOT/'stages.csv')
    catalog = load(PILOT.parents[1] / 'v016/range/range/catalog.csv')
    slots = {z['id']: str(int(z['midi']) - 7) for z in catalog}
    groups = defaultdict(list)
    seeds = defaultdict(list)
    passes = defaultdict(list)
    for r in history:
        groups[r['event']].append(r)
    for r in scoring:
        if r['hop'] == '0' and r['refined_near'] == '1':
            seeds[r['event']].append(r)
    for r in load(path/'passes.csv'):
        if r['hop'] == '0':
            passes[r['event']].append(r)
    assert len(groups) == len(prior) == 300
    summary = []
    for event, rows in groups.items():
        assert [r['hop'] for r in rows] == ['-4','-3','-2','-1','0']
        x = rows[-1]
        assert x['tracked'] == '0' and all(z['near'] == '1' for z in rows[-4:-1])
        old = prior[int(event)-1]
        assert all(old[k] == x[k] for k in 'id rate mode route start_ms phase sample'.split())
        bridge = []
        carry = []
        without = []
        slot = slots[x['id']]
        for r in rows:
            bridge.append(str(int(r['win'] == '1' and r['candidate'] == '0' and r['old_state'] == r['state'] == slot)))
            carry.append(str(int(r['tracked'] == '1' and r['win'] == '0')))
            without.append(str(int(r['merged'] == '0')))
        among = seeds[event]
        main = [r for r in among if r['slot'] == '1']
        keycounts = Counter(r['exit_line'] for r in among)
        mains = Counter(r['exit_line'] for r in main)
        coastkeys = 'voiced established clear_attack clear_impact clear_onset phase_ready enough_conf in_range fresh'.split()
        blockers = [k for k in coastkeys if x[k] == '0']
        if x['coast_rival'] == '1':
            blockers.append('competitor')
        # Use actual pass limits from each sample rate. Lower limits alone
        # cannot separate the first pass, the long window and sub-bass.
        last = passes[event]
        assert len(last) == int(x['pass_count'])
        surviving = [r for r in last if r['survived'] == '1']
        assert len(surviving) == int(x['pass_with_candidate'])
        sub_upper = {48000:1320.0,44100:1617.0}[int(x['rate'])]
        sub = [r for r in surviving if float(r['upper_hz']) == sub_upper]
        mid = [r for r in surviving if float(r['lower_hz']) == 85.0]
        if sub:
            assert sub == [last[-1]]
        sub_hz = [float(r['refined_hz']) for r in among if sub and
                  r['slot'] == sub[0]['slot'] and r['exit_line'] == '0']
        if x['phase'] == 'no_candidate':
            assert all(x[k]=='0' for k in 'after_mid after_short after_long merged win state'.split())
            assert len(surviving) == len(sub) + len(mid)
            assert not sub or sub_hz
            assert (x['partials']=='0') == (x['enough_conf']=='0') == (x['in_range']=='0')
            assert (x['surge']=='1') == (x['fresh']=='0')
        episode = {k:x[k] for k in 'event id family note rate mode route start_ms phase status old_state window pass_count'.split()}
        track = ('own' if x['old_state'] == slot else 'unvoiced' if x['old_state'] == '0'
                 else 'other' if x['old_state'] else 'not_reached')
        summary.append(dict(**episode, previous_state=track, prior_bridge=''.join(bridge[:-1]), prior_without_merged=''.join(without[:-1]),
            prior_outside_tracker=''.join(carry[:-1]), bridge_run=tailrun(bridge[:-1]),
            without_run=tailrun(without), outside_run=tailrun(carry[:-1]),
            window_changed=int(x['window'] != '' and rows[-2]['window'] != x['window']),
            onset_any=int(any(z['onset'] == '1' for z in rows)),
            sub_survived=int(bool(sub)), mid_survived=int(bool(mid)),
            min_sub_seed_hz=min(sub_hz,default=''), max_sub_seed_hz=max(sub_hz,default=''),
            partials=x['partials'], voiced_hops=x['voiced_hops'],
            main_sites=observed(mains), all_sites=observed(keycounts), main_group=group(mains),
            site_group=group(keycounts), n_matching=len(among), n_main=len(main),
            coast_blockers=' '.join(blockers), coast_entered=int(x['coast_rival'] != ''),
            post_release_tail_hops=old['gap_blocked']))
    save(path/'episodes.csv',summary)
    selection = [z for z in summary if z['phase'] == 'no_candidate']
    assert len(selection) == 208
    event_ids = {x['event'] for x in selection}
    sites = []
    for line,reason in codes.items():
        ss = [z for z in scoring if z['event'] in event_ids and z['hop'] == '0' and
            z['refined_near'] == '1' and z['exit_line'] == line]
        sites.append(dict(line=line, reason=reason, events=len({z['event'] for z in ss}),
                   clips=len({z['id'] for z in ss}), matching_exits=len(ss),
                   primary_events=len({z['event'] for z in ss if z['slot'] == '1'}),
                   only_reason=sum(z['site_group'] == line for z in selection)))
    save(path/'exits.csv', sorted(sites,key=lambda z:-z['events']))
    stats = []
    for col in ('status','previous_state','site_group','main_group','without_run','bridge_run','outside_run',
                'window_changed','sub_survived','mid_survived','partials','coast_entered'):
        for label,n in Counter(x[col] for x in selection).most_common():
            stats.append(dict(group=col, level=label, events=n, clips=len({z['id'] for z in selection if z[col] == label})))
    for label,n in Counter(k for x in selection for k in x['coast_blockers'].split()).most_common():
        stats.append(dict(group='coast_blocker',level=label,events=n,
                          clips=len({z['id'] for z in selection if label in z['coast_blockers'].split()})))
    save(path/'summary.csv',stats)
    for z in stats:
        print(*z.values())


if __name__ == '__main__':
    summarize(Path(sys.argv[1]))
