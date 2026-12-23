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
let n=0;
for(const group of ['Recorded','Response']){
 nodes.group.value=group;nodes.mode.value='';nodes.bucket.value='';nodes.group.onchange();
 const size=nodes.trial.options.length;
 assert.equal(size,group==='Recorded'?102:54);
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
for(const [key,label] of [['recovered','orch_fhornmute'],['unresolved','orch_harp_031'],['accordion','plk_acc_064_009'],['expiry','ext_bassrecorder'],['drift','orch_sviolinvib'],['plateau','Soprano sax']]){
 nodes[key].onclick();
 assert.ok(nodes.title.textContent.startsWith(label));
}
nodes.severe.onclick();assert.equal(nodes.trial.options.length,5);
console.log('Verified the six focused examples and five large departures.');
console.log('Passed',n,'two-width SVG checks across all 156 trials. Callback navigation and profile filters exercised.');
