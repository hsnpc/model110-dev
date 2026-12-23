"""Build a self-contained HTML explorer for the 2,880 historical MONO trials.

In the replay environment run python3 "$T/viewer.py" after the legacy and
spectral history scorers. Supply an optional output filename to preview locally.
"""
from pathlib import Path
import csv
import gzip
import json
import sys

import numpy as np
from paired16 import V, catalog, roster, trials

VERSIONS = ['14', '15', '16']


def key(row):
    return row['id'], row['path'], row['mode'], float(row['amount']), int(row['pad'])


def scores(guide):
    with gzip.open(V / f'history-{guide}.csv.gz', 'rt', encoding='utf8') as file:
        result = {key(row): row for row in csv.DictReader(file)}
    assert len(result) == 2880
    return result


def packed(array, scale=10000):
    return [int(x) if np.isfinite(x) else None for x in np.rint(scale * array)]


def encode_score(row, version, t, window, control, movement, output, drift):
    """Use full precision for validity and in-band status before rounding plot values."""
    def field(name):
        return row[name + version]

    def number(name):
        return round(float(field(name)), 5) if field(name) else None

    def event(name):
        stamp = number(name + '_ms')
        if stamp is None:
            return -1
        i = int(np.argmin(np.abs(t - stamp)))
        assert abs(t[i] - stamp) < .0001
        return i

    tol = min(1, abs(float(row['amount'])) / 4)
    valid = (abs(output - movement - drift) <= 50) & (abs(control - drift) <= 50)
    inside = valid & (abs(output - (control + movement)) <= tol)
    assert (window & valid).sum() == int(field('valid'))
    assert (window & inside).sum() == int(field('inside'))
    a, d = event('arrival'), event('departure')
    assert (a >= 0) == bool(int(field('arrived')))
    assert (d >= 0) == bool(int(field('departed')))
    assert a < 0 or (window & inside)[a-2:a+1].all()
    assert d < 0 or (window & valid & ~inside)[d-2:d+1].all()
    return dict(a=a, d=d, e=int(field('eligible_after')), u=int(field('unresolved')),
                one=int(field('over1_run')), five=int(field('over5_run')),
                end=int(field('terminal3')), support=int(field('end_support')), hold=int(field('hold')),
                peak=number('peak_after'), out=number('outside_after_ms'),
                n=int(field('valid')), x=number('endpoint'),
                mask=''.join(np.where(inside, '2', np.where(valid, '1', '0'))))


def payload():
    panels = [scores(name) for name in ('legacy', 'spec')]
    assert panels[0].keys() == panels[1].keys()
    sources, cases, seen = [], [], set()
    for i, item in enumerate(roster):
        details = catalog[item['id']]
        src = {k: item[k] for k in ('id', 'family', 'instrument', 'rate', 'ref', 'off', 'split', 'pad_index')}
        src.update(note=details['note'], bank=details['source'])
        sources.append(src)
        for meta, k, t, stop, move, baseline, drift, datasets, _ in trials(i, VERSIONS, 'history', 'legacy'):
            ident = key(meta)
            assert ident not in seen
            seen.add(ident)
            rows = [panel[ident] for panel in panels]
            arrays = [d[k] for d in datasets]
            clocks = datasets[0][k.rsplit('_', 1)[0]]
            for v, dataset in zip(VERSIONS, datasets):
                assert all(r['stream'+v] == str(dataset[k+'_hash']) for r in rows)
                assert np.array_equal(dataset[k.rsplit('_',1)[0]], clocks, equal_nan=True)
            controls = [baseline, clocks[3]]
            ms = (t - stop) * 1000
            window = (t >= stop + .1) & (t <= stop + .6)
            status = [[encode_score(r, v, ms, window, base, move, y, drift)
                       for v, y in zip(VERSIONS, arrays)] for base, r in zip(controls, rows)]
            # Unchanged curves share a vector. Only the plotting copy is rounded.
            series = [None if j != 1 and np.array_equal(arrays[1], y, equal_nan=True) else packed(y)
                      for j, y in enumerate(arrays)]
            cases.append(dict(s=i, a=meta['amount'], p=meta['path'], m=meta['mode'],
                              edits=int(rows[0]['edits16']), t=packed(ms, 1000), y=series,
                              ref=[packed(c) for c in controls], move=packed(move), sc=status))
    assert len(cases) == 2880 and seen == panels[0].keys()
    return dict(sources=sources, cases=cases)


def main():
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else V / 'index.html'
    serialized = json.dumps(payload(), allow_nan=False, separators=(',', ':')).replace('<', r'\u003c')
    html = PAGE.replace('%%PAYLOAD%%', serialized)
    assert len(html.encode('utf8')) < 15_000_000
    output.write_text(html, encoding='utf8')
    print(f'{output.name}: {output.stat().st_size:,} bytes, 2,880 trials, both scoring references.')


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>Instrument Tuner 110 · Settling after a turn</title>
<style>
:root{--ink:#182e37;--text:#435d65;--dim:#556970;--line:#d6e0df;--paper:#f3f6f5;--accent:#006d62;--tint:#e2f3ee;--risk:#a34726;--k14:#526ca0;--k15:#b75115;--k16:#006d62;--k17:#303746;--k18:#8756a5}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.42 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1270px;margin:auto;padding:21px 34px 38px}
header,.row,.switch,.head,.key,.nav,.meta,.tools,.bar,.legend,.top,.idx{display:flex;align-items:center;gap:12px}
header,.row,.head,.nav,.meta,.top,.idx{justify-content:space-between}
header{padding-bottom:15px;border-bottom:1px solid #cad6d4}
.brand{display:flex;align-items:center;gap:10px;font-weight:740;letter-spacing:-.02em;font-size:16px}
.brand svg{height:31px;width:31px;display:block}
small,.cap{font-size:11px;color:var(--dim);font-weight:700;letter-spacing:.09em;text-transform:uppercase}
.top{margin:22px 0 18px;flex-wrap:wrap;gap:12px 22px}
h1,h2,h3,p{margin:0}
h1{font-size:clamp(28px,3.2vw,40px);letter-spacing:-.044em;line-height:1.18;font-weight:730}
h2{font-size:20px;letter-spacing:-.023em;line-height:1.23}
h3{font-size:16px;letter-spacing:-.012em}
p{color:var(--text)}.top p{margin-top:6px}
button,select,input{font:inherit;color:inherit;border:1px solid #cdd8d8;background:#fff;border-radius:7px;padding:8px 11px;min-width:0}
button,select{cursor:pointer}button:hover:not(:disabled),select:hover{border-color:var(--accent);background:#eff8f6}
button:disabled{cursor:default;opacity:.42}button{font-weight:620}button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #3a84ba;outline-offset:2px}
button.link{border:0;background:none;padding:3px 2px;color:var(--accent);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}
.switch{display:inline-flex;background:#e2e9e8;border-radius:8px;padding:3px;gap:1px}
.switch button{border:0;background:none;padding:7px 13px;line-height:1.3;font-size:13px;font-weight:650;color:#425961;border-radius:6px}
.switch button[aria-pressed=true]{background:white;color:var(--accent);box-shadow:0 1px 3px #193c3928}
#guide{background:#dde6e4}
#guide button{padding:9px 15px}
#guide button[aria-pressed=true]{background:#203d43;color:white}
.guideBox{display:flex;flex-direction:column;gap:5px;align-items:flex-start}
.scorebar{display:grid;grid-template-columns:repeat(4,1fr);border-radius:12px;overflow:hidden;border:1px solid var(--line);background:white}
.scorebar>div{padding:13px 20px;border-right:1px solid var(--line)}
.scorebar>div:last-child{border:0}
.scorebar p{font-weight:650;font-size:13px;color:var(--text)}
.value{display:flex;align-items:center;gap:10px;line-height:1.25;margin:3px 0 1px}
.value b{font-size:26px;letter-spacing:-.03em}.value span{font-size:12px;font-weight:700;color:var(--accent);background:var(--tint);padding:3px 7px;border-radius:5px}
.value span.risk{background:#fbece3;color:var(--risk)}
.scorebar em{color:var(--dim);font-style:normal;font-size:12px}
.notice{padding:12px 3px 15px;display:flex;gap:8px 13px;justify-content:space-between;align-items:center;line-height:1.45;font-size:13px}
.notice button{flex-shrink:0}.notice b{color:var(--ink)}
.grid{display:grid;grid-template-columns:minmax(275px,29%) minmax(0,1fr);gap:16px;align-items:start}
.panel{background:white;border:1px solid var(--line);border-radius:12px;min-width:0}
aside{padding:16px;min-width:0}
aside h2{font-size:17px}
aside select,aside input{display:block;font-size:13px;padding:9px 8px;width:100%;height:38px;text-overflow:ellipsis}
#cohort{font-weight:650;border-color:#a6bfb9}
aside label{display:block;color:var(--dim);font-weight:630;font-size:12px;margin:9px 0 4px}
.filters{display:grid;grid-template-columns:1fr 1fr;gap:0 7px}
.filters>div{min-width:0}
aside summary{font-size:12px;cursor:pointer;color:var(--accent);font-weight:630;margin-top:9px}
.idx{padding:14px 0 7px;gap:8px;font-size:12px;color:var(--dim)}
.idx div,.nav div{display:flex;align-items:center;gap:4px}
.arrow{width:32px;height:30px;padding:0;line-height:1;display:inline-grid;place-items:center;font-size:17px;font-weight:500}
#choices{display:grid;gap:2px;min-width:0}
#choices button{text-align:left;border:1px solid transparent;border-radius:7px;padding:8px 9px;display:block;width:100%;overflow:hidden;background:#fff}
#choices button:hover{background:#f0f6f4}
#choices button[aria-current=true]{background:var(--tint);border-color:#a7d2c5;color:#035d55}
#choices b,#choices span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#choices b{font-size:13px;font-weight:680}#choices span{font-size:12px;font-weight:460;color:var(--text);margin-top:2px}
#chart{padding:19px 22px 17px;min-width:0}
.head{gap:10px;align-items:flex-start}
.head h2{font-size:clamp(18px,2.1vw,23px)}
.head p{margin:4px 0 0;color:var(--text);font-size:13px}
.meta{flex-wrap:wrap;gap:4px 14px;margin-top:6px;font-size:12px;color:var(--dim)}
code{font:12px/1.42 ui-monospace,Consolas,monospace;overflow-wrap:anywhere}
.nav{flex-shrink:0;font-size:12px;color:var(--dim);gap:8px}
.tools{margin-top:13px;padding-top:12px;border-top:1px solid var(--line);flex-wrap:wrap;gap:7px;justify-content:space-between}
.tools select{padding:7px;font-size:13px}
.tools label{font-size:12px;color:var(--text);display:flex;align-items:center;gap:6px}
input[type=checkbox],input[type=range]{padding:0;cursor:pointer;accent-color:var(--accent);margin:0}
.legend{gap:6px 13px;flex-wrap:wrap;font-size:12px;margin:14px 0 4px;min-height:21px}
.key{gap:5px;cursor:pointer;font-weight:690}.key i{width:17px;display:inline-block;border-top:2px solid currentColor}
.key input{width:13px;height:13px;accent-color:currentColor}
.key span{color:var(--ink);font-weight:550}
#plot{display:block;width:100%;touch-action:pan-y;cursor:crosshair;overflow:hidden}
#plot text{fill:var(--dim);font:11px/1 system-ui}
.bar{justify-content:space-between;color:var(--dim);gap:8px;align-items:center;font-size:12px}
.bar output{color:var(--ink);font-weight:680;min-width:68px;text-align:right}
#slider{width:100%;min-width:50px;flex:1}
#caption,#explain{font-size:12px;line-height:1.45;color:var(--dim);margin:9px 0 0}
#caption b{color:var(--ink)}#explain{margin:7px 0 0;color:var(--text)}
#explain strong{color:var(--ink)}
.table{min-width:0;margin-top:15px}
table{width:100%;text-align:right;border-collapse:collapse;table-layout:fixed;font-size:13px}
th,td{border-top:1px solid #e2e9e7;padding:6px 7px;overflow-wrap:break-word}
th{font-weight:600;color:var(--text)}th:first-child{text-align:left;width:35%;padding-left:0}
thead th{border-top:0;font-size:13px}td:last-child,thead th:last-child{background:#f0f8f5}
thead th:nth-child(2){color:var(--k14)}thead th:nth-child(3){color:var(--k15)}thead th:nth-child(4){color:var(--k16)}
.bad{color:var(--risk);font-weight:690}.faint{color:var(--dim)}
#empty{padding:44px 24px}#empty p{margin:10px 0}
[hidden]{display:none!important}
footer{padding:20px 22px;margin-top:16px}
footer summary{cursor:pointer;color:var(--accent);font-weight:680}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:30px;margin-top:13px}
.cols p{font-size:13px;margin-top:7px;line-height:1.55}
.foot{font-size:12px;color:var(--dim);text-align:center;margin-top:17px}
#mobile{display:none}
@media(max-width:975px){main{padding:17px 18px 26px}.grid{gap:11px;grid-template-columns:251px minmax(0,1fr)}#chart{padding:15px}aside{padding:13px}.scorebar>div{padding:12px}.head{flex-wrap:wrap}.scorebar p{font-size:12px}.nav{gap:5px}th,td{font-size:12px;padding:6px 4px}.legend{gap:7px 12px}}
@media(max-width:775px){.grid,.cols{grid-template-columns:1fr}.grid{gap:12px}.cols{gap:15px}.idx,#choices{display:none}#mobile{display:block;margin-top:8px}aside{padding:11px 13px}.browsers{display:grid;grid-template-columns:1fr 1fr;gap:10px}.head{flex-wrap:nowrap}.scorebar{grid-template-columns:1fr 1fr}.scorebar>div{border:0;padding:9px 13px}.scorebar>div:nth-child(odd){border-right:1px solid var(--line)}.scorebar>div:nth-child(-n+2){border-bottom:1px solid var(--line)}.scorebar p{font-size:12px}.value b{font-size:22px}.value{gap:6px}.top{margin:16px 0 13px}.top p{font-size:13px}.notice{align-items:flex-start;flex-wrap:wrap;gap:1px;padding:10px 2px}.guideBox small{display:none}.guideBox,#guide{display:flex;width:100%}#guide button{flex:1}.brand{font-size:15px}.arrow{width:35px;height:32px}#position{display:none}header small{font-size:10px}.legend{display:grid;grid-template-columns:1fr 1fr}.tools label{font-size:0}.tools select{font-size:13px}.bar span{display:none}}
@media(max-width:490px){main{padding:13px 10px 24px}.brand svg{width:27px;height:27px}.brand{gap:6px}header{gap:5px;padding-bottom:12px}.scorebar>div{padding:9px 10px}.scorebar p,.scorebar em{font-size:11px}.value b{font-size:22px}.value span{font-size:11px;padding:2px 4px}#chart{padding:13px 10px}th,td,thead th{font-size:11px;padding:6px 2px}th:first-child{width:33%}.switch button{padding:8px 10px}.tools{gap:4px}.tools select{padding:7px 6px;max-width:123px}.key{gap:4px}.key i{width:10px}.legend{gap:6px 4px}.key span{font-size:11px}.browsers{gap:6px}.head h2{font-size:18px}header small{letter-spacing:0}.head{gap:6px}footer{padding:16px}}
header small{white-space:nowrap}
@media(max-width:390px){
 header small span{display:none}.brand{font-size:14px}.top p{font-size:12px}.top h1{font-size:26px}
 .scorebar>div{padding:9px 7px}.scorebar em{font-size:10px}.value b{font-size:19px}.value span{font-size:10px}
 .browsers{grid-template-columns:1fr}.browsers>div+div{margin-top:-6px}.head h2{font-size:16px}
}
</style>
</head>
<body>
<main>
<header><div class="brand"><svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" fill="#006d62"/><path d="M6 15v3m5-9v14m5-18v22m5-16v10m5-7v4" stroke="white" stroke-width="2.2" stroke-linecap="round"/></svg>Instrument Tuner 110</div><small><span>MONO &nbsp; / &nbsp;</span> 0.1.1-dev16</small></header>
<div class="top">
 <div><h1>Settling after a turn</h1><p>2,880 paired replays &nbsp;·&nbsp; 96 recordings &nbsp;·&nbsp; 8 instrument families</p></div>
 <div class="guideBox"><small>Scoring reference</small><div class="switch" id="guide" role="group" aria-label="Scoring reference"><button id="legacy">Historical</button><button id="spec">Spectral</button></div></div>
</div>
<section class="scorebar" id="totals" aria-label="All 2,880 replays, dev16 compared with dev15 and dev14"></section>
<div class="notice"><p id="notice"></p><button class="link" id="inspect">Inspect spectral cases →</button></div>
<div class="grid">
<aside class="panel">
 <div class="row"><h2>Find a replay</h2><button class="link" id="reset">Show all</button></div>
 <div class="browsers"><div><label for="cohort">Comparison</label><select id="cohort"></select></div>
 <div><label for="query">Instrument or ID</label><input id="query" type="search" placeholder="Search recordings" autocomplete="off"></div></div>
 <details id="filters"><summary>Filter by family, motion or mode</summary>
 <div class="filters">
 <div><label for="family">Family</label><select id="family"></select></div>
 <div><label for="mode">Mode</label><select id="mode"></select></div>
 <div><label for="motion">Motion</label><select id="motion"></select></div>
 <div><label for="direction">Direction</label><select id="direction"></select></div>
 <div><label for="size">Size</label><select id="size"></select></div>
 <div><label for="split">Source set</label><select id="split"></select></div>
 </div></details>
 <div class="idx"><span id="range"></span><div><button id="backPage" class="arrow" aria-label="Previous page">‹</button><button id="nextPage" class="arrow" aria-label="Next page">›</button></div></div>
 <div id="choices" role="group" aria-label="Matching replays"></div>
 <select id="mobile" aria-label="Matching replays"></select>
</aside>
<section class="panel" id="chart">
 <div class="head"><div><h2 id="title"></h2><p id="info"></p></div><div class="nav"><span id="position"></span><div><button id="prev" aria-label="Previous replay" class="arrow">←</button><button id="next" aria-label="Next replay" class="arrow">→</button></div></div></div>
 <div class="meta"><code id="id"></code><span id="detail"></span></div>
 <div class="tools">
 <div class="switch" role="group" aria-label="Vertical axis"><button id="error">Error</button><button id="pitch">Pitch</button></div>
 <label>View<select id="view" aria-label="Time and scale"><option value="score">Score window</option><option value="full">Full turn</option><option value="fine">Zoom ±2 cents</option></select></label>
 </div>
 <div class="legend" id="legend"></div>
 <svg id="plot" role="img" aria-label="Pitch error in cents by time after the turn"></svg>
 <div class="bar"><span>Time after turn</span><input type="range" id="slider" min="0" step="1" aria-label="Inspect callback"><output id="stamp" for="slider"></output></div>
 <p id="caption"></p>
 <div class="table"><table aria-label="Selected replay scores"><thead><tr><th id="tableHead">Historical</th><th>dev14</th><th>dev15</th><th>dev16</th></tr></thead><tbody id="scores"></tbody></table></div>
 <p id="explain"></p>
 <div class="meta"><button class="link" id="same">All turns on this recording</button><button class="link" id="flip">Opposite turn</button></div>
</section>
<section class="panel" id="empty" hidden><h2>No matching replays</h2><p>Choose another comparison or clear the filters to restore all 2,880 trials.</p><button id="clear">Clear filters</button></section>
</div>
<footer class="panel">
<details open><summary>How to read the scores</summary>
<div class="cols">
 <div><h3>Which reference?</h3>
 <p>The historical guide follows an archived tuner output on the same source without the pitch turn. A matched amplitude dip is used for the through-dip path. The spectral guide estimates the original pitch independently from agreement between harmonic peaks. Ambiguous spectra leave gaps. Each reference follows the source clock and adds the imposed turn.</p>
 <p>One classical guitar recording accounts for all six new spectral departures. The two references can differ in timing, pitch and usable support. Neither establishes absolute accuracy. Changing the reference rescales the error plot and recomputes which trials qualify. The engine outputs are identical in both views.</p>
 <p>Pitch shows cents relative to the replay’s nominal frequency. Error subtracts the selected target. The optional control trace is the reference before the turn is added. Lines join adjacent sample times and stop at gaps. Hover, tap or use the slider’s arrow keys to inspect a callback. Values are rounded for display. Scores use the original precision.</p></div>
 <div><h3>What counts as settled?</h3>
 <p>The turn ends at 0 ms. Scoring runs from 100 to 600 ms. The tolerance is one quarter of the imposed change, capped at 1 cent. Arrival requires three successive valid callbacks in the band. Eligibility requires three further consecutive valid callbacks. A departure requires three in a row outside the band after arrival. Each time marks the third callback.</p>
 <p>A run beyond 1 cent also requires three consecutive valid callbacks after arrival. It remains unresolved if the last three callbacks in the window do not confirm a return to the tolerance band. Missing support can prevent confirmation. An ineligible replay cannot be counted as a successful stay.</p>
 <p>Totals always include the complete original-start panel. Filters affect the replay list. Both directions, five paths and three modes reuse each recording. A single instrument can contribute many trials. The nine-start and six-size panels have separate denominators.</p></div>
</div></details>
</footer>
<p class="foot">Instrument Tuner 110 &nbsp; / &nbsp; Offline host replay &nbsp; / &nbsp; MONO &nbsp; / &nbsp; dev14–dev16</p>
</main>
<script>
'use strict';
const dataset=%%PAYLOAD%%;
const $=id=>document.getElementById(id), src=dataset.sources, cases=dataset.cases;
const str=x=>Number(x).toLocaleString('en-US'), capitalize=w=>w.charAt(0).toUpperCase()+w.slice(1);
const name=s=>s.instrument.replace(/([a-z])([A-Z])/g,'$1 $2')+' · '+s.note.replace('#','♯');
const label={standard:'Pro Standard',prostrong:'Pro Strong',basic:'Basic',slow:'Slow',quick:'Quick',pause:'Pause',through:'Through dip',reverse:'Reversal'};
const signed=(v,precision)=>v==null?'—':(v>0?'+':v<0?'−':'')+(precision==null?Math.abs(v):Math.abs(v).toFixed(precision));
const amount=r=>signed(r.a)+' c';
const number=x=>String(x+1).padStart(4,'0');
const text=(id,v)=>$(id).textContent=v;
const active=(id,state)=>$(id).setAttribute('aria-pressed',String(state));
const fmtTime=(r,j)=>j<0?'—':(r.t[j]/1000).toFixed(1);
const modeNames=['Historical','Spectral'];
const groups=[
 ['changed','Changed readings',r=>r.edits>0],
 ['avoided','Historical departures avoided',r=>r.sc[0][1].d>=0&&r.sc[0][2].e&&r.sc[0][2].d<0],
 ['returned','Historical unresolved cases removed',r=>r.sc[0][1].u&&!r.sc[0][2].u],
 ['contrary','New spectral departures',r=>r.sc[1][1].d<0&&r.sc[1][2].d>=0],
 ['more','Historical arrivals gained',r=>r.sc[0][1].a<0&&r.sc[0][2].a>=0],
 ['persistent','Still departing · historical',r=>r.sc[0][1].d>=0&&r.sc[0][2].d>=0],
 ['unresolved','Still unresolved · historical',r=>r.sc[0][1].u&&r.sc[0][2].u],
 ['severe','Runs over 5 c · historical',r=>r.sc[0][2].five],
 ['insufficient','No follow-up · historical',r=>r.sc[0][2].a>=0&&!r.sc[0][2].e],
 ['missed','No arrival · historical',r=>r.sc[0][2].a<0],
 ['stable','Unchanged stays · historical',r=>!r.edits&&r.sc[0][2].e&&r.sc[0][2].d<0],
 ['all','All replays',()=>true]
];
const stats=[0,1].map(g=>['a','e','d','u'].map((field,j)=>[0,1,2].map(k=>cases.reduce((n,r)=>n+Number(j===0||j===2?r.sc[g][k][field]>=0:r.sc[g][k][field]),0))));
const filters=['family','mode','motion','direction','size','split'],perPage=8;
const opts={family:[...new Set(src.map(s=>s.family))].sort(),motion:['slow','quick','pause','reverse','through'],mode:['standard','prostrong','basic'],direction:['up','down'],size:['0.5','1','3','5','10','20'],split:['development','reserved']};
for(const id of filters){
 $(id).add(new Option('All',''));
 for(const value of opts[id])$(id).add(new Option(id==='size'?value+' c':label[value]||capitalize(value),value));
 $(id).onchange=()=>filter();
}
for(const [v,title,fn] of groups) $('cohort').add(new Option(title+' ('+str(cases.filter(fn).length)+')',v));
cases.forEach((r,i)=>{
 const s=src[r.s];
 r.id=i;r.search=[s.id,name(s),s.family,s.bank,s.instrument,s.note,number(i),label[r.p],label[r.m]].join(' ').toLowerCase();
 r.keys=[s.family,r.m,r.p,r.a>0?'up':'down',String(Math.abs(r.a)),s.split];
});
const keys=['dev14','dev15','dev16','Target','Control','Other guide'];
const colors=['#526ca0','#b75115','#006d62','#303746','#8756a5','#984f80'];
const dash=['2 4','7 4','','4 4','8 5','2 4'];
let guide=0, pitch=false, found=[], pos=0, current=null, idx=0, data=null, span=[0,0], xp,yp;
let visible=[true,true,true,true,false,false];
function renderTotals(){
 active('legacy',guide===0);active('spec',guide===1);
 $('totals').innerHTML=stats[guide].map(([a,b,c],j)=>{
  const delta=c-b;
  return '<div><p>'+['Arrivals','Eligible after arrival','Departures','Unresolved after >1 c'][j]+'</p>'+
   '<div class="value"><b>'+str(c)+'</b><span class="'+(delta*(j<2?-1:1)>0?'risk':'')+'">'+signed(delta)+' vs dev15</span></div>'+
   '<em>dev15 '+str(b)+' &nbsp;·&nbsp; dev14 '+str(a)+'</em></div>'
 }).join('');
 $('notice').innerHTML=guide
 ?'<b>Spectral reference.</b> All six new departures occur on one classical guitar recording. This guide has fewer usable readings than the historical control.'
 :'<b>Historical reference.</b> The full panel has nine fewer departures. The spectral check finds six new departures on one classical guitar recording.';
 text('inspect',guide?'Inspect historical changes →':'Inspect spectral cases →');
}
function pickGuide(g){
 guide=g;renderTotals();show(false);
}
$('legacy').onclick=()=>pickGuide(0);
$('spec').onclick=()=>pickGuide(1);
function clearFilters(group='all'){
 for(const id of filters)$(id).value='';
 $('query').value='';$('cohort').value=group;$('filters').open=false;
}
$('inspect').onclick=()=>{
 guide=1-guide;renderTotals();clearFilters(guide?'contrary':'avoided');filter();
};
$('clear').onclick=$('reset').onclick=()=>{clearFilters();filter()};
$('query').oninput=()=>filter();
$('cohort').onchange=()=>{if($('cohort').value==='contrary'){guide=1;renderTotals()}else if(!['changed','all'].includes($('cohort').value)){guide=0;renderTotals()}filter()};
function filter(prefer=-1){
 const group=groups.find(g=>g[0]===$('cohort').value)[2];
 const words=$('query').value.trim().toLowerCase().split(/\s+/), wanted=filters.map(f=>$(f).value);
 found=cases.filter(r=>group(r)&&wanted.every((w,j)=>!w||w===r.keys[j])&&words.every(w=>r.search.includes(w)));
 found.sort((a,b)=>b.edits-a.edits||a.id-b.id);
 $('chart').hidden=!found.length;$('empty').hidden=!!found.length;
 let pos0=found.findIndex(r=>r.id===prefer);
 pos=pos0<0?0:pos0;
 current=found[pos]||null;
 if(!found.length)$('mobile').replaceChildren(new Option('No matches',''));
 refreshList(true);show(true);
}
function refreshList(refreshPicker){
 const start=Math.floor(pos/perPage)*perPage, end=Math.min(found.length,start+perPage);
 text('range',found.length?(start+1)+'–'+end+' of '+str(found.length)+' replays':'No matches');
 text('position',(pos+1)+' / '+str(found.length));
 $('prev').disabled=pos===0;$('next').disabled=pos>=found.length-1;
 $('backPage').disabled=start===0;$('nextPage').disabled=end>=found.length;
 const buttons=[];
 for(let j=start;j<end;j++){
  const r=found[j], s=src[r.s], b=document.createElement('button'), title=document.createElement('b'), info=document.createElement('span');
  title.textContent=name(s)+'  ·  '+amount(r);info.textContent=label[r.p]+'  ·  '+label[r.m]+'  ·  #'+number(r.id);
  b.append(title,info);b.setAttribute('aria-current',String(pos===j));b.onclick=()=>select(j);buttons.push(b);
 }
 $('choices').replaceChildren(...buttons);
 if(refreshPicker&&found.length){
  const list=document.createDocumentFragment();
  found.forEach((r,i)=>list.append(new Option((i+1)+'/'+found.length+'   '+name(src[r.s])+' · '+amount(r)+' · '+label[r.p]+' · '+label[r.m],i)));
  $('mobile').replaceChildren(list);
 }
 $('mobile').value=String(pos);
}
function select(j){
 if(j<0||j>=found.length)return;
 current=found[j];pos=j;refreshList(false);show(true);
}
$('prev').onclick=()=>select(pos-1);$('next').onclick=()=>select(pos+1);
$('backPage').onclick=()=>select(Math.floor(pos/perPage)*perPage-perPage);
$('nextPage').onclick=()=>select(Math.floor(pos/perPage)*perPage+perPage);
$('mobile').onchange=()=>select(Number($('mobile').value));
$('same').onclick=()=>{const r=current;clearFilters();$('query').value=src[r.s].id;filter(r.id)};
$('flip').onclick=()=>{
 const r=current, other=cases.find(x=>x.s===r.s&&x.a===-r.a&&x.p===r.p&&x.m===r.m);
 let j=found.indexOf(other);
 if(j>=0)select(j);
 else {clearFilters();$('query').value=src[r.s].id;$('motion').value=r.p;$('mode').value=r.m;$('filters').open=true;filter(other.id)}
};
function selectPlot(isPitch){
 pitch=isPitch;
 $('view').querySelector('[value=fine]').disabled=pitch;
 $('view').value=pitch?'full':'score';
 show(false);
}
$('error').onclick=()=>selectPlot(false);$('pitch').onclick=()=>selectPlot(true);
$('view').onchange=()=>show(false);
function show(reset){
 if(!current)return;
 const r=current,s=src[r.s], sc=r.sc[guide];
 text('title',name(s)+'  ·  '+amount(r));
 text('info',[s.family,label[r.p],label[r.m],capitalize(s.split)].join('  /  '));
 text('id','#'+number(r.id)+'  '+s.id);
 text('detail',s.rate/1000+' kHz · A4 '+s.ref+' Hz · Shift '+signed(s.off)+' c · Start '+(s.pad_index+1)+'/9');
 text('tableHead',modeNames[guide]);
 active('error',!pitch);active('pitch',pitch);
 const rows=[
  ['Arrival (ms)',q=>fmtTime(r,q.a)],
  ['Eligible',q=>q.e?'Yes':'No'],
  ['Departure (ms)',q=>q.d>=0?'<span class="bad">'+fmtTime(r,q.d)+'</span>':q.e?'None':'—'],
  ['Run >1 c',q=>q.one?'<span class="bad">Yes</span>':q.e?'No':'—'],
  ['Unresolved',q=>q.u?'<span class="bad">Yes</span>':q.one?'No':'—'],
  ['Final three',q=>q.end?'In band':q.support?'Off band':'Unclear'],
  ['Valid readings',q=>q.n],
  ['Last error (c)',q=>signed(q.x,3)]
 ];
 $('scores').innerHTML=rows.map(([title,fn])=>'<tr><th scope="row">'+title+'</th>'+sc.map(q=>'<td>'+fn(q)+'</td>').join('')+'</tr>').join('');
 const why=r.sc[1][1].d<0&&r.sc[1][2].d>=0?'The spectral check adds a departure here. The historical control records no departure for either build.':
  guide&&sc[1].a>=0&&sc[2].a<0?'Using the spectral guide, dev15 arrived but dev16 did not. This makes a spectral departure impossible to score for dev16 here.':
  r.sc[0][1].u&&!r.sc[0][2].u?'The sustained excursion beyond 1 cent no longer occurs with the historical control.':
  r.sc[0][1].d>=0&&r.sc[0][2].d<0?'The historical departure disappears in dev16.':
  sc[2].u?'The last three readings do not confirm a return after a run beyond 1 cent.':
  sc[2].a<0?'This trial has no confirmed dev16 arrival with the selected guide.':
  !sc[2].e?'Too few consecutive valid callbacks follow the dev16 arrival.':
  sc[2].d>=0?'A departure remains in dev16.':'No departure was observed after the dev16 arrival.';
 $('explain').innerHTML='<strong>'+(r.edits?r.edits+' changed callback'+(r.edits===1?'':'s'):'Identical dev15 and dev16 readings')+'</strong> across the full replay. '+why;
 data=r.t.map((t,i)=>{
  const ref=r.ref[guide][i], other=r.ref[1-guide][i], target=ref==null?null:ref+r.move[i];
  const vals=r.y.map(a=>(a||r.y[1])[i]);
  vals.push(target,ref,other==null?null:other+r.move[i]);
  return [t/1000,...vals.map((y,j)=>y==null||(!pitch&&(target==null||(j<3&&sc[j].mask[i]==='0')))?null:(pitch?y:y-target)/10000)]
 });
 const full=$('view').value==='full';
 span=full?[-500,625]:[100,600];
 const lo=data.findIndex(row=>row[0]>=span[0]);
 let hi=data.length-1;while(data[hi][0]>span[1])hi--;
 if(reset){
  const changed=data.map((row,i)=>[i,row[2]==null||row[3]==null?-1:Math.abs(row[2]-row[3])]).filter(([j])=>j>=lo&&j<=hi);
  const largest=changed.reduce((a,b)=>b[1]>a[1]?b:a,[lo,0]);
  idx=largest[1]>0?largest[0]:sc[2].d>=0?sc[2].d:sc[2].a>=0?sc[2].a:Math.floor((lo+hi)/2);
 }
 idx=Math.min(hi,Math.max(lo,idx));
 $('slider').min=lo;$('slider').max=hi;
 $('legend').replaceChildren();
 keys.forEach((title,j)=>{
  if(!pitch&&(j===3||j===4))return;
  const wrap=document.createElement('label'),box=document.createElement('input'),line=document.createElement('i'),value=document.createElement('span');
  wrap.className='key';wrap.style.color=colors[j];box.type='checkbox';box.checked=visible[j];box.id='line'+j;
  line.style.borderTopStyle=j===0?'dotted':dash[j]?'dashed':'solid';value.id='value'+j;
  box.onchange=()=>{visible[j]=box.checked;draw()};
  wrap.append(box,line,document.createTextNode(j===5?modeNames[1-guide]:title),value);$('legend').append(wrap);
 });
 draw();
}
function axisStep(range, aim){
 const raw=range/aim, base=Math.pow(10,Math.floor(Math.log10(raw)));
 return [1,2,2.5,5,10].find(n=>n*base>=raw)*base;
}
const cleanNum=n=>String(+n.toFixed(4)).replace('-','−');
const plot=$('plot');
let layout;
function draw(){
 if(!current)return;
 const w=Math.max(200,plot.clientWidth), narrow=w<460;
 const h=narrow?251:282, pad={l:narrow?39:46, r:narrow?15:21, t:27,b:29};
 const width=w-pad.l-pad.r, height=h-pad.b-pad.t;
 const start=Number($('slider').min),end=Number($('slider').max);
 const tol=Math.min(1,Math.abs(current.a)/4);
 const fine=$('view').value==='fine', full=$('view').value==='full';
 const shown=visible.map((v,j)=>v&&(pitch||j<3||j===5));
 const values=data.slice(start,end+1).flatMap(row=>row.slice(1).filter((y,j)=>y!=null&&shown[j]));
 let lo,hi,step;
 if(fine){lo=-2;hi=2;step=1}
 else if(!pitch){
   const bound=Math.max(tol*1.16,...values.map(v=>Math.abs(v)*1.06));
   step=axisStep(bound,3);
   hi=step*Math.ceil(bound/step);lo=-hi;
 }else{
   const lower=values.length?Math.min(...values):-1, upper=values.length?Math.max(...values):1;
   const margin=Math.max(.25,(upper-lower)*.08);
   step=axisStep(upper-lower+margin*2,5);
   lo=Math.floor((lower-margin)/step)*step;hi=Math.ceil((upper+margin)/step)*step;
 }
 xp=x=>pad.l+width*(x-span[0])/(span[1]-span[0]);
 yp=y=>pad.t+height*(hi-y)/(hi-lo);
 layout={start,end,w,h,width,height,pad,shown,lo,hi};
 plot.setAttribute('viewBox','0 0 '+w+' '+h);
 plot.setAttribute('height',h);
 plot.setAttribute('aria-label',(pitch?'Pitch':'Error')+' in cents by time after the turn, '+modeNames[guide].toLowerCase()+' reference');
 const target=guide?'spectral':'historical';
 const svg=['<defs><clipPath id="lim"><rect x="'+pad.l+'" y="'+pad.t+'" width="'+width+'" height="'+height+'"/></clipPath></defs>'];
 function line(x,y,x2,y2,c,d=0){
   svg.push('<line x1="'+x+'" y1="'+y+'" x2="'+x2+'" y2="'+y2+'" stroke="'+c+'"'+(d?' stroke-dasharray="'+d+'"':'')+'/>');
 }
 function txt(x,y,s,anchor='middle',style=''){
   svg.push('<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" style="'+style+'">'+s+'</text>');
 }
 const xBand=xp(100),xEnd=xp(600);
 if(!pitch){
   svg.push('<rect x="'+xBand+'" y="'+yp(tol)+'" width="'+(xEnd-xBand)+'" height="'+(yp(-tol)-yp(tol))+'" fill="#e1f3ed"/>');
 }else if(full){
   svg.push('<rect x="'+xBand+'" y="'+pad.t+'" width="'+(xEnd-xBand)+'" height="'+height+'" fill="#f0f8f6"/>');
 }
 txt(1,14,pitch?'Pitch (c)':'Error (c)','start','font-weight:600');
 txt(w-1,14,full?'Turn ends at 0 ms':'Scoring window · ms','end');
 for(let y=lo;eql(y,hi);y+=step){
   line(pad.l,yp(y),w-pad.r,yp(y),Math.abs(y)<1e-7?'#9badb1':'#dce7e7',Math.abs(y)<1e-7?'4 3':0);
   txt(pad.l-7,yp(y)+3.5,cleanNum(y),'end');
 }
 function eql(a,b){return a<=b+1e-7}
 const points=full?(narrow?[-400,-200,0,200,400,600]:[-500,-400,-300,-200,-100,0,100,200,300,400,500,600]):[100,200,300,400,500,600];
 for(const t of points){
   line(xp(t),pad.t,xp(t),h-pad.b,t===0?'#8b9fa4':'#e1e9e9',t===0?'4 4':0);
   txt(xp(t),h-9,cleanNum(t));
 }
 if(!pitch){
   for(const y of [tol,-tol])line(xBand,yp(y),xEnd,yp(y),'#8ec2b3','4 4');
 }
 svg.push('<g clip-path="url(#lim)">');
 // Render discontinuous segments separately. Isolated samples retain a marker.
 for(const j of [4,5,3,0,2,1]){
   if(!shown[j])continue;
   let path='',live=false,dots='';
   for(let i=start;i<=end;i++){
     const value=data[i][j+1];
     if(value==null){live=false;continue}
     const x=xp(data[i][0]).toFixed(2), y=yp(value).toFixed(2);
     path+=(live?'L':'M')+x+' '+y;
     if(!live&&(i===end||data[i+1][j+1]==null))dots+='<circle cx="'+x+'" cy="'+y+'" r="2.3" fill="'+colors[j]+'"/>';
     live=true;
   }
   svg.push('<path d="'+path+'" stroke="'+colors[j]+'" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="'+[1.7,1.9,2.6,1.6,1.5,1.5][j]+'" stroke-dasharray="'+(dash[j]||'none')+'"/>'+dots);
 }
 svg.push('</g><g id="cursor"></g>');
 if(!values.length){
   txt(pad.l+width/2,pad.t+height/2-3,shown.some(Boolean)?'No supported readings':'All lines are hidden','middle','fill:#435d65;font-weight:620');
 }else if(fine&&values.every(v=>Math.abs(v)>2)){
   txt(pad.l+width/2,pad.t+height/2-3,'All readings outside zoom','middle','fill:#435d65;font-weight:620');
 }
 plot.innerHTML=svg.join('');
 const clipped=fine&&values.some(v=>Math.abs(v)>2);
 const info=pitch?(full?'Shading marks the scoring window. ':'')+'Target = '+target+' control plus imposed turn.':'Shading marks the <b>±'+tol+' c</b> tolerance during scoring.';
 $('caption').innerHTML=info+' '+(clipped?'<b>Zoom hides values beyond ±2 c.</b> ':'')+'Coincident lines can overlap. Toggle a series to isolate it.';
 cursor();
}
function cursor(){
 if(!current)return;
 const {h,pad,shown,lo,hi}=layout, row=data[idx],x=xp(row[0]);
 const parts=['<line x1="'+x+'" x2="'+x+'" y1="'+pad.t+'" y2="'+(h-pad.b)+'" stroke="#658589" stroke-width="1.2" stroke-dasharray="3 3"/>'];
 for(let j=0;j<keys.length;j++){
   const y=row[j+1];
   if($('value'+j))text('value'+j,shown[j]?signed(y,2):'');
   if(!shown[j]||y==null||y<lo||y>hi)continue;
   parts.push('<circle cx="'+x+'" cy="'+yp(y)+'" r="'+[5,4,3,3,2,2][j]+'" fill="'+colors[j]+'" stroke="white" stroke-width="1.2"/>');
 }
 $('cursor').innerHTML=parts.join('');
 $('slider').value=idx;
 text('stamp',fmtTime(current,idx)+' ms');
}
function inspect(e){
 if(!current)return;
 const {start,end}=layout, x=e.clientX-plot.getBoundingClientRect().left;
 let best=start;
 for(let i=start+1;i<=end;i++)if(Math.abs(x-xp(data[i][0]))<Math.abs(x-xp(data[best][0])))best=i;
 idx=best;cursor();
}
plot.addEventListener('pointerdown',inspect);
plot.addEventListener('pointermove',e=>{if(e.pointerType==='mouse'||e.buttons)inspect(e)});
$('slider').oninput=()=>{idx=Number($('slider').value);cursor()};
let pending;
window.addEventListener('resize',()=>{cancelAnimationFrame(pending);pending=requestAnimationFrame(draw)});
clearFilters('changed');
renderTotals();filter();
</script>
</body>
</html>
"""
if __name__ == '__main__':
    main()
