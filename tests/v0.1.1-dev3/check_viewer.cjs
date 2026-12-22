// Exercise offline chart generation and callbacks without a DOM renderer.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element{
 constructor(){this.clientWidth=980;this.options=[];this.selectedIndex=0;this.value='';this.innerHTML=''}
 replaceChildren(...rows){this.options=rows;this.selectedIndex=0}
 setAttribute(k,v){this[k]=v}
 remove(i){this.options.splice(i,1)}
 click(){this.onclick()}
}
const nodes=new Map();
const el=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
class Option{constructor(text,value=text){this.text=text;this.value=value}}
el('type').replaceChildren(...['Oscillator','Recording','Stop','After vibrato'].map(s=>new Option(s)));el('type').value='Oscillator';
const page=fs.readFileSync(process.argv[2],'utf8');
const ctx=vm.createContext({document:{getElementById:el},Option,window:{}});
vm.runInContext(page.match(/<script>([\s\S]*?)<\/script>/)[1],ctx);
let count=0;
const type=el('type'),pick=el('pick'),scrub=el('scrub');
for(const option of type.options){
 type.value=option.value;type.onchange();assert(pick.options.length>0);
 for(let i=0;i<pick.options.length;i++){
   pick.selectedIndex=i;pick.onchange();el('next').click();el('prev').click();assert.equal(pick.selectedIndex,i);
   for (const w of [316,980]){
     el('plot').clientWidth=w;ctx.window.onresize();
     for(let j=0;j<=scrub.max;j++){
       scrub.value=j;scrub.oninput();
       for(const name of ['time','old','latest','guide','before','after'])assert(!/NaN|undefined|Infinity/.test(el(name).textContent));
     }
     assert(!/NaN|undefined|Infinity/.test(el('plot').innerHTML));
   }
   count++;
 }
}
assert(count>=72);console.log('Verified controls, SVG and every reading in',count,'views at two widths. No browser rendering.');
