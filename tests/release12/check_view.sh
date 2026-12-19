#!/usr/bin/env bash
# Isolate the generated HTML with no network or playback dependencies.
set -eu
source_html=$1
slicer_bin="${SLICER_BIN:-/opt/slicer/5.12.4/Slicer}"
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
export HOME="$dir" XDG_RUNTIME_DIR="$dir" QT_QPA_PLATFORM=offscreen
export QT_QPA_PLATFORM_PLUGIN_PATH="${QT_QPA_PLATFORM_PLUGIN_PATH:-/usr/lib/x86_64-linux-gnu/qt5/plugins/platforms}"
export QT_QUICK_BACKEND=software QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu
cp "$source_html" "$dir/inspector.html"
cat > "$dir/probe.js" <<'JS'
setTimeout(function(){
try {
 const q=s=>document.querySelector(s), must=b=>{if(!b)throw new Error('Assertion failed')};
 const choose=(key,val)=>{const e=q('#'+key);e.value=val;e.dispatchEvent(new Event('change'))};
 must(q('#pitch').textContent.includes('260')||q('#pitch').textContent.includes('259'));
 must(q('#pick').length===146&&document.querySelectorAll('#chart rect').length>100);
 q('rect').dispatchEvent(new Event('click',{bubbles:true}));must(q('#detail').textContent.includes('v0.0.11'));
 let checks=0;
 for(const profile of ['standard','strong']) for(const cutoff of ['0','1']){
    choose('mode',profile);choose('rule',cutoff);
    for(const f of ['all','loss','gain','miss','same','fast']){
      choose('filter',f);const e=q('#pick'),n=e.length;
      if(f==='fast')must(n===49);
      if(f==='same')must(n===20);
      if(n>1) {
        choose('pick',e.options[0].value);
        q('#next').click();must(e.selectedIndex===1);
        q('#prev').click();must(e.selectedIndex===0);
      }
      must(document.body.scrollWidth<=innerWidth+1);
      ++checks;
    }
 }
 document.title='PASS '+JSON.stringify({width:innerWidth,height:innerHeight,checks:checks});
}catch(e){document.title='FAIL '+String(e)+' '+e.stack}
},150);
JS
cat > "$dir/check.py" <<'PY'
import os,qt,slicer
from pathlib import Path
root = Path(os.environ['HOME'])
pages = iter([(320,480),(360,760),(640,320),(1220,770)])
html = (root/'inspector.html').read_text()
box = slicer.qSlicerWebWidget()
browser = box.findChild(slicer.QWebEngineView)
def test():
    wh=next(pages,None)
    if wh is None:
        slicer.util.exit(0)
        return
    page=root/('test-%d-%d.html'%wh)
    page.write_text(html.replace('</body>','<script src="probe.js"></script></body>'))
    box.resize(*wh)
    box.show()
    box.setUrl(qt.QUrl.fromLocalFile(str(page)).toString())
def title(value):
    if value.startswith(('PASS ','FAIL ')):
        print(value,flush=True)
        if value.startswith('FAIL '):
            slicer.util.exit(1)
            return
        qt.QTimer.singleShot(10,test)
browser.connect('titleChanged(QString)',title)
qt.QTimer.singleShot(300000,lambda:slicer.util.exit(2))
test()
PY
timeout 500 "$slicer_bin" --no-splash --no-main-window --ignore-slicerrc --disable-modules --python-script "$dir/check.py" > "$dir/result.log" || { tail -10 "$dir/result.log"; exit 1; }
grep -E '^(PASS |FAIL )' "$dir/result.log"
test "$(grep -c '^PASS ' "$dir/result.log")" -eq 4
