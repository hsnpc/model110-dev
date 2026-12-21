"""Create an offline audit table from verified gate and screen results."""
import csv,json,sys
from pathlib import Path

out=Path(sys.argv[1])
def table(p):
    with p.open(newline='') as f:
        return list(csv.DictReader(f))

rationale=table(Path(__file__).with_name('decisions.csv'))
sites=table(out/'sites.csv')
assert [r['site'] for r in rationale]==[r['site'] for r in sites] and len(sites)==34
for a,b in zip(sites,rationale):
    a.update(b)
with (out/'review.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,list(sites[0]))
    w.writeheader()
    w.writerows(sites)
data=[sites,table(out/'by-family.csv')]
page=r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MODEL 110 · MONO gate review</title>
<style>
:root{color-scheme:light;--ink:#152c39;--teal:#066853;--accent:#9f361c;--rule:#d1deda}
*{box-sizing:border-box}
body{margin:auto;padding:clamp(14px,4vw,60px);max-width:1450px;background:#f6f7f5;color:var(--ink);font:16px/1.5 system-ui,sans-serif}
header{font-weight:700;letter-spacing:.1em;font-size:13px;color:var(--teal)}
h1{letter-spacing:-.04em;font-size:clamp(28px,4vw,45px);line-height:1.1;margin:12px 0}
p{max-width:930px;margin:10px 0}
nav{display:flex;gap:15px;flex-wrap:wrap;align-items:end;margin:24px 0 14px}
label{font-size:12px;text-transform:uppercase;font-weight:650;letter-spacing:.05em}
select,input{display:block;color:var(--ink);font:15px system-ui;border:1px solid #a9bcb6;border-radius:5px;padding:8px;background:white;max-width:210px;margin-top:4px}
main{max-height:61vh;overflow:auto;background:white;border:1px solid var(--rule);border-radius:8px}
table{border-spacing:0;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
td,th{text-align:right;padding:10px;border-bottom:1px solid var(--rule);white-space:nowrap}
th{color:#eefaf7;background:#173a40;position:sticky;top:0;text-align:right}
td:first-child,th:first-child{text-align:left;white-space:normal;min-width:260px;max-width:390px}
td:first-child b{font-family:monospace;padding-right:7px}
td:last-child,th:last-child{text-align:left}
td:last-child{min-width:230px;max-width:390px;white-space:normal}
tr:hover{background:#f1f7f5}
em{display:block;font-size:12px;color:var(--teal);font-style:normal;font-weight:600}
summary{font-weight:600;cursor:pointer}
small{display:block;padding-top:6px;line-height:1.45;font-size:13px}
.good{color:var(--teal);font-weight:650}.bad{color:var(--accent);font-weight:650}
a{color:var(--teal)}
footer{margin-top:20px;font-size:14px}
</style>
<header>MODEL 110 &nbsp; / &nbsp; MONO &nbsp; / &nbsp; 0.0.16</header>
<h1>Which gates cost real notes?</h1>
<p>Each row shows what happened when one v0.0.15 check was bypassed on every input that reached it. Gains and losses compare the bypass with the unchanged engine. The final column gives the release decision. Expand it to read the reasoning.</p>
<nav><label>Panel<select id="panel"><option value="">All, including review</option><option>screened</option><option>transformed</option><option>review</option></select></label>
<label>Family<select id="family"><option value="">All families</option></select></label>
<label>Direct MIC<select id="mode"><option value="">Both modes</option><option>standard</option><option>strong</option></select></label>
<label>Gate or line<input type="search" id="query" placeholder="Search all 34 checks"></label>
</nav>
<p id="status" aria-live="polite"></p>
<main><table><thead><tr><th>v0.0.15 scoring.cpp</th><th>Exposed</th><th>Near</th><th>Changed</th><th>Gains</th><th>Losses</th><th>New errors</th><th>Cleared</th><th>v0.0.16 decision</th></tr></thead><tbody id="rows"></tbody></table></main>
<footer>
<p><b>Exposed</b> counts trials reaching this exit. <b>Near</b> requires at least one rejected candidate within 50 cents of the guide after onset. <b>Changed</b> counts altered status strings. A gain or loss uses three consecutive matches within 500 ms. Errors here require three consecutive off-guide voiced readings, possibly at different pitches.</p>
<p>Checks 217 and 221 were tested as contracts. Dashes indicate no bypass. Filtered rows show the corresponding exposures, while decisions reflect all evidence. Inputs and interventions overlap. Do not sum benefits across gates.</p>
<a href="review.csv">Site data</a> · <a href="changed-tracks.csv">Changed trials</a> · <a href="interactions.csv">Paired gates</a> · <a href="mask-contrasts.csv">Conditional effects</a> · <a href="../range/families.csv">Shipped core by family</a>
</footer>
<script>
const [sites,slices]=REPLACE_PAYLOAD;
const el=id=>document.getElementById(id), fmt=n=>n.toLocaleString('en-US');
for (const f of [...new Set(slices.map(x=>x.family))].sort()) el('family').add(new Option(f,f));
function render(){
const root=el('rows');root.replaceChildren();
let shown=0,exposed=0;
for (const r of sites){
 if(!(r.site+' '+r.reason+' '+r.decision).toLowerCase().includes(el('query').value.toLowerCase()))continue;
 const data=slices.filter(x=>x.site===r.site&&['panel','family','mode'].every(k=>!el(k).value||x[k]===el(k).value));
 const sum=k=>data.reduce((n,x)=>n+Number(x[k]),0);
 const tr=root.insertRow(),first=tr.insertCell(),b=document.createElement('b');
 b.textContent=r.site;first.append(b,r.reason);
 const hint=document.createElement('em');hint.textContent=sum('exposed')?fmt(sum('exits'))+' rejected candidates':'No exposure here';first.append(hint);
 const contract=r.decision==='Contract';
 for(const [i,k] of ['exposed','near_cases','track_changed','hit_added','hit_removed','run_added','run_removed'].entries()){
  const td=tr.insertCell(),v=sum(k);
  td.textContent=(i>=2&&(contract||!sum('exposed')))?'–':fmt(v);
  if(v&&i>=3)td.className=(i===3||i===6)?'good':'bad';
 }
 const td=tr.insertCell(),details=document.createElement('details'),summary=document.createElement('summary'),note=document.createElement('small');
 summary.textContent=r.decision;note.textContent=r.note;details.append(summary,note);td.append(details);
 shown++;exposed+=sum('replays');
}
el('status').textContent=shown+(shown===1?' check · ':' checks · ')+fmt(exposed)+' single-gate replays';
}
for(const k of ['panel','family','mode','query'])el(k).addEventListener('input',render);
render();
</script></html>"""
(out/'index.html').write_text(page.replace('REPLACE_PAYLOAD',json.dumps(data,ensure_ascii=False).replace('</','<\\/')))
