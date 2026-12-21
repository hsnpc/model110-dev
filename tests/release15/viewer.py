"""Compile the local, single-file digital piano review."""
from pathlib import Path
import json
import sys
from piano import load

root=Path(sys.argv[1])
rows=load(root/'paired.csv.gz')
source={}
for r in rows:
    m=r['mode']
    rows_by_time=source.setdefault(m,{})
    item=rows_by_time.setdefault(r['onset_s'],dict(n=r['note'],t=r['onset_s'],g=r['group'],s=r['seq'],f=round(float(r['guide_hz']),2),starts=[]))
    a,b=[int(r['strict_'+k]) for k in ['14','15']]
    v=[int(r['pad']),a,b,r['strict_ms_14'],r['strict_ms_15'],r['classes_14'],r['classes_15'],r['trace_14'],r['trace_15']]
    item['starts'].append(v)
for sub in source.values():
    assert len(sub)==219
    for row in sub.values():
        row['starts'].sort()
        assert [r[0] for r in row['starts']]==list(range(0,2049,256))
page='''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MODEL 110 · Piano replay</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#182b33;background:#f5f6f3;font:15px/1.5 system-ui,sans-serif}main{width:min(1180px,96vw);margin:auto;padding:28px 12px 60px}
small,summary{color:#4c636a}header{display:flex;align-items:baseline;justify-content:space-between;border-bottom:1px solid #b9c9c9}
label,header strong{font:bold 12px/2 system-ui;letter-spacing:.055em;text-transform:uppercase}h1{font:500 clamp(28px,4.6vw,48px)/1.08 Georgia,serif;letter-spacing:-1px;margin:24px 0 8px}
p{max-width:85ch;margin:10px 0 16px}nav,aside{display:flex;gap:16px;flex-wrap:wrap;margin:16px 0}select{display:block;font:15px system-ui;padding:10px;background:white;color:#16343c;border:1px solid #88a1a7;border-radius:6px;min-width:165px}
section{background:white;border:1px solid #cbd7d7;border-radius:10px;overflow:auto}section.main{max-height:48vh}table{width:100%;border-collapse:separate;border-spacing:0;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{padding:7px 6px;text-align:center;border-bottom:1px solid #e3eaea}th{position:sticky;top:0;background:#193641;color:white;z-index:1;font-weight:500;font-size:12px}
td:first-child,th:first-child{text-align:left;padding-left:15px}tr:hover{background:#f4f8fa}
button,i{font:600 14px system-ui;display:inline-block;border:0;border-radius:4px;min-width:30px;padding:5px}button{width:100%;cursor:pointer}button:hover,button:focus,button[aria-pressed=true]{outline:2px solid #182b33;outline-offset:1px}
i{width:auto;text-align:center;margin-right:4px} .gain{background:#99ebcd;color:#064032}.loss{background:#ffc4ac;color:#752b11}.keep{background:#dbeaf7;color:#24557a}.miss{background:#edece8;color:#67645a}
#numbers{font-size:18px;font-weight:550;margin:16px 0;color:#184650}h2{margin:21px 0 4px;font-size:18px}#trace td{font:13px/1.5 monospace}#trace b{display:block}a{color:#18627a}details{margin-top:14px}summary{cursor:pointer}
</style>
<main>
<header><strong>MODEL 110 &nbsp; / &nbsp; MONO</strong><small>0.0.14 → 0.0.15 · 2594</small></header>
<h1>When did the pitch settle?</h1>
<p>Each row is one digital piano attack. Columns shift the same performance by 0–2,048 samples. A hit requires three consecutive readings within 50 cents before the next attack or 500 ms, whichever comes first.</p>
<nav>
<label>Microphone<select id="mode"><option value="standard">Pro Standard · −66</option><option value="prostrong">Pro Strong · −66</option><option value="basic">Basic Strong · −68</option><option value="control">Standard · −68 control</option></select></label>
<label>Attacks<select id="group"><option>C7-C8</option><option>C6-B6</option><option value="c8_weaker">Quiet C8</option><option value="c8_louder">Louder C8</option><option value="other">Other scale notes</option><option value="">All 219</option></select></label>
<label>Show rows with<select id="filter"><option value="">Any outcome</option><option value="gain">A new hit</option><option value="loss">A lost hit</option><option value="miss">A shared miss</option><option value="new">Changed readings</option></select></label>
</nav>
<div id="numbers"></div><aside><span><i class="gain">+</i>New hit</span><span><i class="loss">−</i>Lost hit</span><span><i class="keep">✓</i>Both hit</span><span><i class="miss">·</i>Both missed</span></aside>
<section class="main"><table id="grid"></table></section>
<h2 id="headline">Choose a start to inspect the readings</h2>
<p id="detail"></p>
<section><table id="trace"></table></section>
<p><small>T target · P preceding note · R earlier note · O octave · D divisor · H harmonic · ? other pitch · – blank. Ratios indicate possible errors. Overlapping tones can also explain them. Values are in Hz. Each column in this lower table spans one 23.83 ms hop.</small></p>
<details><summary>How to interpret these numbers</summary><p>The score for each row counts nine correlated starts. The summary covers all nine starts for the visible rows. The third correct reading sets the reported latency. A repeated pitch can carry across strikes. Use the separate gap counts in <a href="summary.csv">summary.csv</a> when judging repeats. See <a href="review.csv">changed readings</a> for the individual comparisons. These native timestamps exclude display and audio capture delays.</p></details>
</main>
<script>
const data=__DATA__;
const by=id=>document.getElementById(id);
const mark=v=>v[1]?(v[2]?'keep':'loss'):(v[2]?'gain':'miss');
const sign={keep:'✓',loss:'−',gain:'+',miss:'·'};
let shown=[];
function choose(i,j){
 const e=shown[i],v=e.starts[j];
 for(const z of document.querySelectorAll('button'))z.setAttribute('aria-pressed',String(z.id===('b'+i+'_'+j)));
 by('headline').textContent=e.n+' · '+e.t+' s · '+v[0]+' samples · '+e.f+' Hz guide';
 const say=x=>x?Number(x).toFixed(1)+' ms':'miss';
 by('detail').textContent='Third match in v0.0.14 and v0.0.15    '+say(v[3])+' → '+say(v[4]);
 const cell=(s,t='td')=>'<'+t+'>'+s+'</'+t+'>';
 let body='<thead><tr>'+cell('Hop','th')+Array.from(v[5],(_,k)=>cell(k+1,'th')).join('')+'</tr></thead><tbody>';
 for(let k=0;k<2;k++){
  const hz=v[k+7].split(' ');
  body+='<tr>'+cell('v0.0.'+(14+k))+Array.from(v[k+5],(c,l)=>'<td class="'+(c==='T'?'gain':c==='-'?'miss':c==='P'?'keep':'loss')+'"><b>'+c+'</b>'+(Number(hz[l])?Number(hz[l]).toFixed(1):'—')+'</td>').join('')+'</tr>';
 }
 by('trace').innerHTML=body+'</tbody>';
}
function draw(){
 const g=by('group').value,f=by('filter').value;
 shown=Object.values(data[by('mode').value]).filter(e=>(!g||g===e.g)&&(!f||e.starts.some(v=>f==='new'?v[7]!==v[8]:mark(v)===f))).sort((a,b)=>Number(a.t)-Number(b.t));
 const totals=[0,0];let added=0,lost=0,first=null;
 let body='<thead><tr><th>Attack</th><th>Time (s)</th><th>Hits / 9</th>'+Array.from({length:9},(_,i)=>'<th>'+256*i+'</th>').join('')+'</tr></thead><tbody>';
 shown.forEach((e,i)=>{
  let a=0,b=0,html='';
  e.starts.forEach((v,j)=>{
   a+=v[1];b+=v[2];const c=mark(v);added+=Number(c==='gain');lost+=Number(c==='loss');
   if(!first&&((!f&&v[1]!==v[2])||f===c||(f==='new'&&v[7]!==v[8])))first=[i,j];
   html+='<td><button id="b'+i+'_'+j+'" aria-label="'+e.n+' '+e.t+' seconds '+v[0]+' samples '+c+'" class="'+c+'" onclick="choose('+i+','+j+')">'+sign[c]+'</button></td>';
  });
  totals[0]+=a;totals[1]+=b;
  body+='<tr><td><b>'+e.n+'</b> '+({up:'↑',down:'↓',black:'♯'}[e.s]||'repeat')+'</td><td>'+e.t+'</td><td>'+a+' → '+b+'</td>'+html+'</tr>';
 });
 by('numbers').textContent=shown.length?totals.join(' → ')+' of '+9*shown.length+' timely hits   ·   '+added+' gained, '+lost+' lost':'No attacks match this selection.';
 by('grid').innerHTML=body+'</tbody>';by('grid').parentElement.scrollTop=0;
 by('headline').textContent=by('detail').textContent=by('trace').textContent='';
 if(shown.length)choose(...(first||[0,0]));
}
for(const id of ['group','mode','filter'])by(id).onchange=draw;
draw();
</script></html>'''
(root/'index.html').write_text(page.replace('__DATA__',json.dumps(source,separators=(',',':'))),encoding='utf-8')
