// Exercise the actual offline script, using a small subset of DOM controls.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
assert(!/<script\s+src|https?:\/\//i.test(html));
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
class Element {
  constructor(){this.options=[];this.checked=false;this.value='';this.innerHTML='';this.textContent='';this.clientWidth=1040}
  get length(){return this.options.length}
  set length(n){this.options.length=n;if(!n)this.value=''}
  add(o){this.options.push(o);if(this.length===1)this.value=o.value}
  setAttribute(k,v){if(k==='viewBox'){let [x,y,width,height]=v.split(' ').map(Number);this.viewBox={baseVal:{x,y,width,height}}}else this[k]=v}
}
const el=Object.fromEntries(Array.from(html.matchAll(/ id="(\w+)"/g),x=>[x[1],new Element()]));
el.mark=new Element();
const api=vm.createContext({
  document:{getElementById(id){assert(el[id],id);return el[id]}},
  window:{addEventListener(){}},Option:class {constructor(text,v){this.text=text;this.value=String(v)}}
});
vm.runInContext(script,api);
function set(k,v){el[k].value=String(v);el[k].onchange()}
function render(i){
  set('picker',i);
  assert(!/NaN|undefined|Infinity/.test(el.plot.innerHTML+el.mark.innerHTML+el.point.textContent+el.picker.options[i].text));
  assert.equal((el.plot.innerHTML.match(/stroke-linejoin/g)||[]).length,el.old.checked?3:2);
  assert.equal((el.outcomes.innerHTML.match(/<td>/g)||[]).length,14);
  assert(el.cursor.value>=0&&el.cursor.value<=el.cursor.max);
}
for(let width of [1040,318,280]){
  el.plot.clientWidth=width;
  set('tag','jump');assert.equal(el.picker.length,53);
  const a=el.meta.textContent;el.next.onclick();assert.notEqual(el.meta.textContent,a);
  el.prev.onclick();assert.equal(el.meta.textContent,a);
  set('sign','1');assert.equal(el.picker.length,0);assert(el.detail.hidden);
  set('sign','0');assert(!el.detail.hidden);
  el.plot.onpointermove({offsetX:52});assert.equal(+el.cursor.value,0);
  el.old.checked=true;el.old.onchange();assert(el.point.textContent.includes('dev15'));
  el.old.checked=false;
  for(const [k,n]of [['shared',46],['new_arrival',53],['added',16],['removed',78],['all',1446]]){
    set('tag',k);assert.equal(el.picker.length,n);
  }
  set('source','plk_cg_058_014');assert(el.picker.length>0&&el.picker.length<1446);
  set('source','');
  let count=0;
  for(let m of ['basic','standard','prostrong']){set('mode',m);count+=el.picker.length}
  assert.equal(count,1446);set('mode','');
  for(let i=0;i<el.picker.length;i++){
    el.old.checked=i%2===1;render(i);
    if(!i&&process.env.SCREENSHOTS){
      const h=el.plot.viewBox.baseVal.height;
      fs.writeFileSync(process.env.SCREENSHOTS+'/'+width+'.svg','<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+h+'" font-family="Noto Sans CJK KR" font-size="12" fill="#375558">'+el.plot.innerHTML+el.mark.innerHTML+'</svg>');
    }
  }
  console.log('OK',width,'px, 1446 trajectories, filters, cursor, navigation, SVG paths, outcomes');
}
const n=(el.rows.innerHTML.match(/<tr>/g)||[]).length;
assert(n===10);console.log('Summary rows',n);
