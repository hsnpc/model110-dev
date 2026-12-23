// Check offline navigation, reference selection and SVG generation without a browser.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8');
const script=source.split('<script>')[1].split('</script>')[0];
class Element{
 constructor(value=''){this.value=value;this.clientWidth=994;this.selectedIndex=0}
 replaceChildren(...items){this.options=items;this.selectedIndex=0}
 setAttribute(k,v){this[k]=v}
 getBoundingClientRect(){return {left:10}}
}
const nodes={group:new Element('Recorded')};
const get=id=>nodes[id]??=new Element();
const ctx=vm.createContext({document:{getElementById:get},window:{},Option:class {constructor(label,id){this.label=label;this.value=id}}});
vm.runInContext(script,ctx);
for(const name of ['harp','ocarina','group','reed','trial','plot','reading','mode','bucket'])assert.ok(source.includes('id="'+name+'"'));
for(const v of ['Recorded','Response','Recovery','Delay'])assert.ok(source.includes('value="'+v+'"'));
const traces=vm.runInContext('data',ctx);
assert.equal(traces.reduce((n,r)=>n+r.data.length,0),4476);
for (const r of traces){
 assert.ok(r.data.every((v,i)=>v.length===5 && Number.isFinite(v[0]) && (!i || v[0]>r.data[i-1][0])));
 if(r.group==='Delay')assert.ok(r.focus>100 && r.focus<150);
}
let n=0;
for(const group of ['Recorded','Response','Recovery','Delay']){
 nodes.group.value=group;nodes.mode.value='';nodes.bucket.value='';nodes.group.onchange();
 const size=nodes.trial.options.length;
 assert.equal(size,group==='Recorded'?94:group==='Recovery'?25:group==='Delay'?10:54);
 for(let i=0;i<size;i++){
  nodes.trial.selectedIndex=i;nodes.trial.onchange();
  for(const width of [980,325]){
   nodes.plot.clientWidth=width;ctx.window.onresize();
   nodes.view.onclick();
   assert.ok(!/NaN|undefined|Infinity/.test(nodes.plot.innerHTML+nodes.reading.textContent));
   assert.ok(nodes.plot.innerHTML.includes('<path'));
   n++;
  }
 }
 nodes.prev.onclick();nodes.next.onclick();
 nodes.plot.onpointerdown({clientX:185});nodes.cursor.oninput();
 for(const m of ['basic','prostrong','standard']){
  nodes.mode.value=m;nodes.mode.onchange();
  for(const q of nodes.bucket.options){
   nodes.bucket.value=q.value;nodes.bucket.onchange();
   assert.ok(nodes.trial.options.length);
  }
 }
}
for(const [key,label] of [['reed','Harmonica · C6'],['harp','Harp · F4'],['ocarina','Ocarina · A5'],['recovered','ext_bassrecorder'],['unresolved','orch_harp_031'],['accordion','plk_acc_064_009'],['expiry','ext_bassrecorder'],['drift','orch_sviolinvib'],['plateau','Soprano sax']]){
 nodes[key].onclick();
 assert.ok(nodes.title.textContent.startsWith(label));
}
nodes.severe.onclick();assert.equal(nodes.trial.options.length,5);
console.log('Verified the nine focused examples and five large departures.');
console.log('Passed',n,'two-width SVG checks across all 183 trials. Callback navigation and profile filters exercised.');
