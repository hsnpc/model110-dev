// Node.js only. Run with the Android project directory as the first argument.
// Exercises the About handlers with DOM stubs and checks CSS declarations.
// This does not render a WebView or simulate a swipe.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const root = path.resolve(process.argv[2] || path.join(__dirname, '../../../InstrumentTuner110_Android'));
function read(file) {
  return fs.readFileSync(path.join(root, file), 'utf8');
}
const assets = 'app/src/main/assets/';
const html = read(assets + 'index.html');
const js = read(assets + 'app.js');
const css = read(assets + 'styles.css');
const build = read('app/build.gradle');
new vm.Script(js);
assert.match(build, /\bversionCode\s+7\b/);
assert.match(build, /\bversionName\s+"0\.0\.7"/);
assert.match(html, /m90-version-pill[^>]*>v0\.0\.7</);
const versions = [...html.matchAll(/m90-changelog-ver[^>]*>(v[\d.]+)</g)].map(m => m[1]);
assert.deepEqual(versions, [7,6,5,4,3,2,1].map(v => 'v0.0.' + v));

function between(start, end) {
  const a = js.indexOf(start);
  const b = js.indexOf(end, a);
  assert.ok(a >= 0 && b > a, 'Missing JS fragment ' + start);
  return js.slice(a, b);
}
const nodes = new Map();
for (const [, id] of html.matchAll(/\bid="([^"]+)"/g)) {
  nodes.set(id, {
    dataset: {}, events: {},
    addEventListener(type, fn) { this.events[type] = fn; },
    setAttribute(key, value) { this[key] = value; },
    showModal() { this.open = true; },
    close() { this.open = false; }
  });
}
const find = id => {
  assert.ok(nodes.has(id), 'Unknown id ' + id);
  return nodes.get(id);
};
const context = { document: { getElementById: find }, state: {}, playClick() {}, openExternalLanguageDialog() {} };
const dictionary = vm.runInNewContext([
  between('const LOCALES =', 'function resolveSupportedLangCode'),
  between('function t(k, vars)', 'function tPresetName'),
  between('const aboutDlg =', "chkShowLangEng.addEventListener('change'"),
  'LOCALES'
].join('\n'), context);
const entries = [...html.matchAll(/<li data-i18n="(changelog\d+_\d+)">([^<]+)<\/li>/g)];
assert.deepEqual(entries.filter(m => m[1].startsWith('changelog007_')).map(m => m[1]),
  [1,2,3].map(i => 'changelog007_' + i));
assert.equal(entries.filter(m => m[1].startsWith('changelog006_')).length, 6);
for (const [, key, fallback] of entries) {
  assert.equal(dictionary.en[key], fallback.replaceAll('&amp;', '&'), key);
  assert.match(dictionary.ko[key], /[가-힣]/, key);
}
console.log('PASS Android version, About badge, seven releases and EN/KO strings');
const dlg = find('aboutDialog');
const body = find('aboutDialogBody');
const click = id => find(id).events.click();
for (const lang of ['en', 'ko']) {
  context.state.lang = lang;
  for (const mode of ['Basic','Pro']) {
    click('btn' + mode + 'ExtAbout');
    assert.ok(dlg.open && !find('aboutMainView').hidden);
    click('btnOpenVersionHistory');
    assert.equal(dlg.dataset.subview, 'history');
    assert.ok(!find('aboutHistoryView').hidden && find('aboutPrivacyView').hidden);
    assert.equal(find('aboutDialogTitle').textContent, lang === 'ko' ? '버전별 변경사항' : 'Version History');
    body.scrollTop = 123;
    click('btnAboutBack');
    assert.ok(find('aboutHistoryView').hidden && !find('aboutMainView').hidden);
    click('btnOpenPrivacyPolicy');
    assert.ok(!find('aboutPrivacyView').hidden && find('aboutHistoryView').hidden);
    let prevented = false;
    dlg.events.cancel({preventDefault() { prevented = true; }});
    assert.ok(prevented && !find('aboutMainView').hidden);
    click('btnOpenVersionHistory');
    assert.equal(body.scrollTop, 0);
    click('btnCloseAboutDlg');
    assert.equal(dlg.open, false);
    console.log('PASS ' + mode + ' ' + lang + ' About navigation and scroll reset');
  }
}
assert.match(css, /\.m90-about-dlg\[data-subview="history"\]\s*\{[^}]*max-height:\s*min\(420px,\s*70vh,/);
assert.match(css, /\.slim-dlg-body\s*\{[^}]*min-height:\s*0;[^}]*overflow-y:\s*auto;/);
assert.match(css, /\.slim-dlg-header\s*\{[^}]*flex:\s*none;/);
assert.match(css, /\.m90-about-dlg\[data-subview="history"\] \.slim-dlg-body\s*\{[^}]*touch-action:\s*pan-y;/);
console.log('PASS height, fixed header and vertical scroll declarations (static check only)');
