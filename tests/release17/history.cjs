// Node smoke test of the About handlers. No browser rendering or Android APIs.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const dir = path.join(process.argv[2],'app/src/main/assets');
const read = name => fs.readFileSync(path.join(dir,name),'utf8');
const source = read('app.js'), html = read('index.html'), css = read('styles.css');
function section(start,end) {
  const a=source.indexOf(start), b=source.indexOf(end,a+1);
  assert(a>=0 && b>a);
  return source.slice(a,b);
}
class Element {
  constructor(key) {
    this.key=key;
    this.dataset={};
    this.events={};
  }
  setAttribute(k,v) {this[k]=v;}
  getAttribute(k) {return k==='data-i18n'?this.key:null;}
  addEventListener(k,f){this.events[k]=f;}
  showModal(){this.open=true;}
  close(){this.open=false;}
  click(){this.events.click();}
}
for (const lang of ['en','ko','unknown']) {
  const elements=new Map([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new Element()]));
  const items=[...html.matchAll(/data-i18n="(changelog[^"]+)"/g)].map(m=>new Element(m[1]));
  const get=id=>elements.get(id);
  const aboutDlg=get('aboutDialog');
  const state={lang};
  const scope={document:{getElementById:get,querySelectorAll:()=>items},state,aboutDlg,
    playClick(){},openExternalLanguageDialog(){},openExternalHelpDialog(){}};
  const code=section('  const LOCALES =','  function resolveSupportedLangCode')+
    section('  function t(k, vars)','  function tPresetName')+
    section("    document.querySelectorAll('[data-i18n]')","    document.querySelectorAll('[data-i18n-title]')")+
    section('  function showAboutView','  chkShowLangEng.addEventListener');
  vm.runInNewContext(code,scope,{timeout:3000});
  assert(items.every(e=>e.textContent && e.textContent!==e.key));
  assert(items.slice(0,3).every(e=>/[가-힣]/.test(e.textContent)===(lang==='ko')));
  for (const mode of ['Basic','Pro']) {
    get('btn'+mode+'ExtAbout').click();
    assert(aboutDlg.open);
    get('aboutDialogBody').scrollTop=100;
    get('btnOpenVersionHistory').click();
    assert.equal(get('aboutDialogBody').scrollTop,0);
    assert.equal(get('aboutDialogTitle').textContent,lang==='ko'?'버전별 변경사항':'Version History');
    assert(!get('aboutHistoryView').hidden && get('aboutMainView').hidden);
    get('btnAboutBack').click();
    assert(get('aboutHistoryView').hidden && !get('aboutMainView').hidden);
    get('btnCloseAboutDlg').click();
    assert(!aboutDlg.open);
  }
  console.log('OK',lang,'entries',items.length,'Basic and Pro, open, history, back, close');
}
assert(/\.slim-dlg-body\s*\{[^}]*overflow-y:\s*auto/.test(css));
assert(/data-subview="history"\]\s*\{[^}]*max-height:\s*min\(420px, 70vh/.test(css));
console.log('History height cap and scrolling declarations present');
