// Execute the local report logic in a Node VM with a small DOM substitute.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(process.argv[2], 'utf8');
const controls = new Map();
const get=id=>{
  assert(html.includes('id="'+id+'"'));
  if(!controls.has(id))controls.set(id,{
    options:[],selectedIndex:0,innerHTML:'',textContent:'',hidden:true,
    scrollIntoView(){},add(opt){this.options.push(opt)},
    get value(){return this.options.length ? this.options[this.selectedIndex].value : this.text||''},
    set value(v){if(this.options.length)this.selectedIndex=this.options.findIndex(x=>x.value===v);else this.text=v},
    addEventListener(k,cb){this[k]=cb}
  });
  return controls.get(id);
};
const ctx=vm.createContext({Option:class {constructor(t,v=t){this.value=v}},
  document:{getElementById:get,querySelectorAll:q=>(q==='select'?['band','chain','family','view','review']:['band','chain','family','view','review','search']).map(get)}});
const run=s=>vm.runInContext(s,ctx);
run(html.split('<script>')[1].split('</script>')[0]);
assert.equal(run('selected.length'),3247);
assert.equal(run('totals(selected).h'),28309);
assert.equal(run('totals(selected).b'),2099);
assert.equal(run('totals(selected).o'),857);
get('band').value='C7-C8';get('band').input();
assert.equal(run('totals(selected).h'),1240);
get('chain').selectedIndex=1;get('chain').input();
assert.equal(run('totals(selected).n'),177);
get('clips').onclick({target:{dataset:{i:'0'}}});
assert.equal(get('details').hidden,false);
assert.equal(get('details').innerHTML.match(/class="track"/g).length,1);
get('reset').onclick();
get('stats').onclick({target:{tagName:'BUTTON',textContent:'Piano'}});
assert.equal(run('totals(selected).h'),5096);
get('next').onclick();assert.equal(run('page'),1);
get('clips').onclick({target:{dataset:{i:'25'}}});
assert.equal(get('details').innerHTML.match(/class="track"/g).length,10);
get('search').value='nomatch1';get('search').input();
assert.equal(run('selected.length'),0);
get('reset').onclick();get('review').selectedIndex=2;get('review').input();
assert.equal(run('selected.length'),56);
console.log('Viewer logic passed for totals, band, chain, details, family, paging, empty search, reset and flagged sources.');
