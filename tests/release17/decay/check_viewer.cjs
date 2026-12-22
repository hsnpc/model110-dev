// Exercise event selection, filtering and rendering without a graphical browser.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8').split('<script>')[1].split('</script>')[0];
const elements=new Map();
function element(){
  return {
    value:'',children:[],
    add(c){this.children.push(c)},
    append(...c){this.children.push(...c)},
    replaceChildren(...c){this.children=c}
  };
}
function getElementById(id){
  if(!elements.has(id))elements.set(id,element());
  return elements.get(id);
}
const context=vm.createContext({document:{getElementById,createElement:element},Option:class{
  constructor(text,value){this.text=text;this.value=value}
}});
vm.runInContext(source,context);
const run=expr=>vm.runInContext(expr,context);
assert.equal(run('selected().length'),300);
assert.equal(run('el("list").children.length'),20);
assert.equal(run('el("more").onclick();el("list").children.length'),40);
assert.equal(run('el("query").value="meta_049_3";el("query").oninput();selected().every(g=>g.note==="C#3")'),true);
assert(run('selected().length')>0);
assert.equal(run('el("query").value="unknownXYZ";el("query").oninput();el("more").hidden'),true);
run('el("reset").onclick()');
const totals={};
for(const value of ['some','full','part','none']){
  getElementById('result').value=value;
  getElementById('result').oninput();
  totals[value]=run('selected().length');
}
assert.equal(totals.some+totals.none,300);
assert.equal(totals.part+totals.full,totals.some);
run('el("reset").onclick()');
assert.equal(run('selected().length'),300);
for(const key of ['family','mode']){
  const values=run('Array.from(new Set(events.map(x=>x["'+key+'"])))');
  let n=0;
  for(const item of values){
    getElementById(key).value=item;
    getElementById(key).oninput();
    n+=run('selected().length');
  }
  assert.equal(n,300);
  run('el("reset").onclick()');
}
assert.equal(run('el("stats").children.length'),4);
console.log('Viewer data and controls OK',totals);
