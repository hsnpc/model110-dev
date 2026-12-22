// Simulate the native trace explorer's controls without a browser or network.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const page = fs.readFileSync(process.argv[2],'utf8');
const script = page.match(/<script>([\s\S]*?)<\/script>/)[1];
class Element {
  constructor(){this.value='';this.options=[]}
  add(o){this.options.push(o)}
  set innerHTML(s){this.body=s;this.options=[]}
  get innerHTML(){return this.body}
  setAttribute(k,v){this[k]=v}
  getBoundingClientRect(){return {width:970,left:0}}
}
const fields = new Map();
const getElementById=k=>{
  if(!fields.has(k))fields.set(k,new Element());
  return fields.get(k);
};
getElementById('ref').value='2';
getElementById('filter').value='diff';
const scope=vm.createContext({document:{getElementById},Option:class{constructor(name,v){this.text=name;this.value=v}}});
vm.runInContext(script,scope);
const get=k=>getElementById(k);
assert.match(get('title').textContent,/HandChimes/);
assert(get('case').options.length>0);
for(const k of ['prev','next'])get(k).onclick();
for(const family of get('family').options){
  get('family').value=family.value;
  get('filter').value='all';
  get('family').onchange();
  assert(get('case').options.length>0);
}
get('family').value='';
for(const filter of ['late','miss','new','all']){
  get('filter').value=filter;
  get('filter').onchange();
  const n=get('case').options.length;
  assert(n>0);
  if(filter==='all')assert.equal(n,738);
  console.log(filter,n);
}
for(const r of ['2','3']){
  get('ref').value=r;get('ref').onchange();
  for(let i=0;i<738;i++){
    get('case').value=String(i);get('case').onchange();
    get('graph').onpointermove({clientX:370});
    for (const val of [get('graph').innerHTML,get('read').textContent,get('scores').innerHTML]){
      assert(!/NaN|undefined|Infinity/.test(val));
    }
  }
}
console.log('Two references and all 738 trials passed. No visual rendering check.');
