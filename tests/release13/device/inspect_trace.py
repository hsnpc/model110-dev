"""Read one local adb dumpsys capture. Keep the CSV and summary on this computer."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path


def read_rows(text):
    match = re.search(r'MODEL110 total=(\d+) overwritten=(\d+)\s*\n(.*?)\n\s*MODEL110 end', text, re.S)
    if not match:
        raise ValueError('Missing trace markers. Check the Debug build, activity and dump command.')
    total, overwritten = int(match[1]), int(match[2])
    rows = list(csv.DictReader(line.strip() for line in match[3].splitlines()))
    if len(rows) != total - overwritten:
        raise ValueError('Truncated trace')
    if not rows:
        raise ValueError('Empty capture. Start a trace while the microphone is running in MONO.')
    return rows, overwritten


def summarize(rows, overwritten, guide, cents):
    stages = Counter(row['stage'] for row in rows)
    worker = [row for row in rows if row['stage'] in ('P', 'H')]
    drops = [int(row['dropped']) for row in worker]
    polls = []
    notes = []
    last_seq = -1
    published = {}
    pending = {}
    resets = 0
    for row in rows:
        seq = int(row['seq'])
        stage = row['stage']
        if stage in ('P', 'H'):
            if seq <= last_seq:
                resets += 1
                published.clear()
                pending.clear()
            last_seq = seq
        if stage == 'P':
            published[seq] = row
        elif stage == 'J':
            polls.append({'published': published.get(seq), 'polled': row})
            pending[seq] = polls[-1]
        elif stage in 'AMDBR' and seq in pending:
            pending[seq]['rendered' if stage == 'R' else 'decision'] = row
        if guide and stage in ('P','R') and int(row['status']) == 1:
            hz = float(row['hz'])
            if hz > 0 and abs(1200 * math.log2(hz / guide)) <= cents:
                notes.append(stage)
    def latency(source, target):
        ms = sorted((int(item[target]['us']) - int(item[source]['us'])) / 1000
                    for item in polls if item.get(source) and item.get(target))
        return dict(n=len(ms), median=ms[(len(ms)-1)//2], p95=ms[math.ceil(.95*len(ms))-1]) if ms else None
    result = dict(retained=len(rows), overwritten=overwritten, stages=stages,
                  observed_sequence_resets=resets, dropped_sample_delta=drops[-1] - drops[0] if drops else None,
                  polls_without_decision=sum('decision' not in x for x in polls),
                  polls_without_render=sum('rendered' not in x for x in polls),
                  publish_to_poll_ms=latency('published','polled'), poll_to_draw_ms=latency('polled','rendered'))
    if guide:
        result.update(guide_hz=guide, tolerance_cents=cents, near_published=notes.count('P'),
                      near_readout=notes.count('R'))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--csv', type=Path)
    parser.add_argument('--near-hz', type=float)
    parser.add_argument('--cents', type=float, default=10)
    args = parser.parse_args()
    if args.near_hz is not None and args.near_hz <= 0:
        parser.error('Use a positive reference frequency.')
    data = args.capture.read_bytes()
    encoding = 'utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
    rows, overwritten = read_rows(data.decode(encoding, errors='replace'))
    if args.csv:
        with args.csv.open('x', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps(summarize(rows, overwritten, args.near_hz, args.cents), indent=2))
