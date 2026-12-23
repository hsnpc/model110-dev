// A minimal in-memory DOM for the offline reader. This does not render pixels.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const script=fs.readFileSync(process.argv[2],'utf8').split('<script>')[1].split('</script>')[0];
const Option=class{constructor(label,value){this.label=label;this.value=value}};
const elements={};
class Element{
 constructor(id){this.id=id;this.options=[];this.selectedIndex=0;this.checked=true;this.style={};this.clientWidth=980;this.markup=''}
 set innerHTML(s){this.markup=s}
 get innerHTML(){return this.markup}
 get value(){return this.options.length?this.options[this.selectedIndex].value:this.raw}
 set value(s){this.raw=s}
 setAttribute(k,v){this[k]=v}
 add(q){this.options.push(q)}
 append(child){elements[child.id]=child}
 replaceChildren(...q){this.options=q;this.selectedIndex=0}
 getBoundingClientRect(){return {left:0}}
}
const get=id=>elements[id]??=new Element(id);
const ctx=vm.createContext({document:{getElementById:get,createElement:()=>new Element('temp')},window:{addEventListener(){}},Option});
vm.runInContext(script,ctx);
for(let w of [977,303]){
 get('plot').clientWidth=w;
 let n=0;
 for(let i=0;i<get('group').options.length;i++){
  get('group').selectedIndex=i;get('group').onchange();
  for(let j=0;j<get('trial').options.length;j++){
   const svg=get('plot').innerHTML;
   assert(!/NaN|undefined|Infinity/.test(svg));assert(svg.includes('stroke-linejoin'));
   assert(get('clock').textContent.endsWith('ms'));assert.equal(get('trial').selectedIndex,j);
   get('plot').onpointermove({clientX:77});get('timeline').value=0;get('timeline').oninput();
   get('next').onclick();n++;
  }
  assert.equal(get('trial').selectedIndex,0);
  get('prev').onclick();assert.equal(get('trial').selectedIndex,get('trial').options.length-1);
 }
 assert(n===866); assert.equal(n,vm.runInContext('data.length',ctx));
 get('on2').checked=false;get('on2').onchange();get('on2').checked=true;get('on2').onchange();
 console.log(w,'px plot width. All',n,'chart paths, navigation, toggles and cursor passed in the simulated DOM.');
}
