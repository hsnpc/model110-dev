#!/usr/bin/env bash
# Local Qt WebEngine layout test for the About dialog. Run only on a trusted
# copy of the Android project. The app files are read and copied to a temp dir.
# Requires Slicer 5.12, Qt 5 offscreen platform plugin, and Python 3.
# Programmatic scrollTop checks layout. This does not send a touch gesture.
set -eu
slicer_bin="${SLICER_BIN:-/opt/slicer/5.12.4/Slicer}"
here=$(cd -- "$(dirname -- "$0")" && pwd)
assets="${1:-$here/../../../InstrumentTuner110_Android}/app/src/main/assets"
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
export HOME="$dir" XDG_RUNTIME_DIR="$dir" QT_QPA_PLATFORM=offscreen
export QT_QPA_PLATFORM_PLUGIN_PATH="${QT_QPA_PLATFORM_PLUGIN_PATH:-/usr/lib/x86_64-linux-gnu/qt5/plugins/platforms}"
export QT_QUICK_BACKEND=software QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu
cp "$assets"/{index.html,app.js,presets.js,styles.css} "$dir/"
cat > "$dir/probe.js" <<'JS'
setTimeout(function() {
  try {
    const e = id => document.getElementById(id);
    const {lang,appMode} = window.testSettings;
    e(appMode === 'pro' ? 'btnProExtAbout' : 'btnBasicExtAbout').click();
    e('btnOpenVersionHistory').click();
    const body = e('aboutDialogBody');
    const box = e('aboutDialog').getBoundingClientRect();
    const header = e('aboutDialog').querySelector('.slim-dlg-header');
    const headTop = header.getBoundingClientRect().top;
    const start = body.scrollTop;
    body.scrollTop = body.scrollHeight;
    const end = body.scrollTop;
    const last = e('aboutHistoryView').querySelector('[data-i18n="changelog001_3"]').getBoundingClientRect();
    const bodyBox = body.getBoundingClientRect();
    const result = {lang,appMode,width:innerWidth,height:innerHeight,
      dialogTop:box.top,dialogBottom:box.bottom,bodyHeight:body.clientHeight,
      maxScroll:end,title:e('aboutDialogTitle').textContent,
      newest:e('aboutHistoryView').querySelector('span').textContent};
    const ok = box.top >= 0 && box.bottom <= innerHeight && box.height <= Math.min(420, innerHeight*.70)+1
      && box.left >= 0 && box.right <= innerWidth && body.scrollWidth === body.clientWidth
      && start === 0 && end > 0 && last.bottom <= bodyBox.bottom+.5 && last.top > bodyBox.top
      && headTop === header.getBoundingClientRect().top
      && result.title === (lang === 'ko' ? '버전별 변경사항' : 'Version History')
      && result.newest === 'v0.0.7'
      && e('aboutHistoryView').querySelector('[data-i18n="changelog007_1"]').textContent
          .includes(lang === 'ko' ? '조율' : 'tuning');
    e('btnAboutBack').click();
    e('btnOpenVersionHistory').click();
    document.title = (ok && body.scrollTop===0 ? 'PASS ' : 'FAIL ') + JSON.stringify(result);
  } catch (err) { document.title = 'FAIL ' + String(err); }
}, 250);
JS
cat > "$dir/check.py" <<'PY'
import os, json, qt, slicer
from pathlib import Path

cases = iter([(320,480,'ko','pro'), (360,760,'en','basic'),
              (640,320,'en','pro'), (412,915,'ko','basic')])
root = Path(os.environ['HOME'])
html = (root/'index.html').read_text(encoding='utf-8')
parent = slicer.qSlicerWebWidget()
view = parent.findChild(slicer.QWebEngineView)

def run_next():
    case = next(cases, None)
    if case is None:
        slicer.util.exit(0)
        return
    w,h,lang,mode = case
    props = json.dumps({'lang':lang,'appMode':mode,'clickSound':False})
    settings = '<script>window.testSettings=' + props + '; localStorage.setItem("tuner110.state.v3",JSON.stringify(window.testSettings))</script>'
    source = html.replace('<head>','<head>'+settings).replace('</body>','<script src="probe.js"></script></body>')
    page = root / ('test-%s-%s.html' % (lang,mode))
    page.write_text(source,encoding='utf-8')
    parent.resize(w,h)
    parent.show()
    parent.setUrl(qt.QUrl.fromLocalFile(str(page)).toString())

def on_title(title):
    if title.startswith(('PASS ','FAIL ')):
        print(title, flush=True)
        if title.startswith('PASS '):
            qt.QTimer.singleShot(10,run_next)
        else:
            slicer.util.exit(1)

view.connect('titleChanged(QString)',on_title)
qt.QTimer.singleShot(20000, lambda: slicer.util.exit(2))
run_next()
PY
timeout 60 "$slicer_bin" --no-splash --no-main-window --ignore-slicerrc --disable-modules --python-script "$dir/check.py"
