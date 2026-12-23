// Exercise the offline viewer without browser dependencies.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8');
const script=source.split('<script>')[1].split('</script>')[0];
class Element{
 constructor(value='0'){this.value=value;this.clientWidth=994;this.selectedIndex=0}
 replaceChildren(...items){this.options=items;this.selectedIndex=0}
 setAttribute(k,v){this[k]=v}
 getBoundingClientRect(){return {left:10}}
}
const nodes={stage:new Element('8')},get=id=>nodes[id]??=new Element();
const Option=class {constructor(label,id){this.label=this.text=label;this.value=id}};
nodes.stage.replaceChildren(...['Before correction','Kalman','Fused','PLL','Median','Spectrum','Audio'].map((t,i)=>new Option(t,8-i)));
const ctx=vm.createContext({document:{getElementById:get,createElement:()=>new Element()},window:{},Option});
vm.runInContext(script,ctx);
for(const name of ['stage','tabs','range','trial','plot','reading','moment','result'])assert.ok(source.includes('id="'+name+'"'));
let runs=0;
for (const [i,n] of [4,84,5,32].entries()){
 get('tabs').options[i].onclick();
 assert.equal(get('trial').options.length,n);
 for(let r=0;r<n;r++){
  assert.equal(get('trial').selectedIndex,r);
  get('plot').clientWidth=r%2?330:1000;
  get('moment').value=0;get('moment').oninput();
  get('range').value=[0,2,10,50][r%4];get('range').onchange();
  get('stage').selectedIndex=r%7;get('stage').value=8-r%7;get('stage').onchange();
  get('plot').onpointerdown({clientX:200});
  assert.ok(!/NaN|undefined|Infinity/.test(get('plot').innerHTML+get('reading').innerHTML));
  assert.ok(get('plot').innerHTML.includes('clipPath'));
  get('next').onclick();runs++;
 }
 assert.equal(get('trial').selectedIndex,0);get('prev').onclick();assert.equal(get('trial').selectedIndex,n-1);
}
console.log('Viewer checks passed for 120 traces and the 5-trace severity subset, '+runs+' navigation steps')
