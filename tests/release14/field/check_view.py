"""Exercise the standalone field viewer in Chromium or Qt WebEngine."""

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "validation" / "v014" / "field"
CHECK = """
() => {
  const q = id=>document.getElementById(id);
  const must = (ok, msg)=>{ if(!ok) throw Error(msg); };
  const choose = (key, value)=>{
    q(key).value = value;
    q(key).dispatchEvent(new Event('change'));
    must(q(key).value===value, key+' '+value);
  };
  const count = k=>q(k).options.length;
  let checks=0;
  const display=()=>{
    const options=[q('kind').value,q('pick').value,q('mode').value,q('protocol').value];
    must(document.body.scrollWidth<=innerWidth+1,'horizontal overflow '+options);
    must(q('chart').querySelectorAll('circle').length>0,'no marks '+options);
    must(q('detail').textContent.includes('v0.0.14'),'no detail '+options);
    must(q('pads').children.length===9,'offsets '+options);
    must(q('overall').children.length===18,'summary rows '+options);
    must(!q('chart').innerHTML.includes('NaN'),'nonfinite '+options);
    checks++;
  };
  for (const profile of ['standard','basic','prostrong','control']){
    choose('mode',profile);
    for(const [kind,expected] of [['window',10],['strike',78],['turn',25]]){
      choose('kind',kind);
      must(count('pick')===expected,'option count '+kind);
      choose('protocol','full');
      display();
      q('next').click();must(q('pick').selectedIndex===1,'next');
      q('prev').click();must(q('pick').selectedIndex===0,'prev');
      choose('pad','2048');display();
      choose('pad','0');
      choose('pick',q('pick').options[expected-1].value);display();
    }
    choose('kind','window');
    const cuts=['standard','basic'].includes(profile)?['fresh','aligned','full']:['full'];
    for(const name of ['K22','K39','K47','H14','H114','H134']){
      choose('pick',name);
      for(const type of cuts){choose('protocol',type);display();}
    }
    choose('kind','strike');
    for(const id of ['39','47','79','80']){
      choose('pick',id);
      for(const type of cuts){choose('protocol',type);display();}
    }
    for(const button of q('quick').children){button.click();display();}
    q('pads').children[3].click();must(q('pad').value==='768','pad button');
    const prior=q('detail').textContent;
    q('chart').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight'}));
    must(q('detail').textContent!==prior,'cursor');
  }
  return checks;
}
"""


def verify(path, executable):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=executable)
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        for w, h in ((320, 568), (390, 844), (720, 360), (1180, 840)):
            page.set_viewport_size({"width": w, "height": h})
            page.goto(path.resolve().as_uri())
            count = page.evaluate(CHECK)
            if errors:
                raise RuntimeError(errors[:5])
            print(f"{w}x{h} passed {count} selections with no JS errors")
        browser.close()


def check_qt(path, slicer_bin):
    """Exercise the same page in Qt WebEngine when Chromium is unavailable."""
    import os
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        workspace = Path(folder)
        env = dict(os.environ)
        env.update(HOME=folder, XDG_RUNTIME_DIR=folder, QT_QPA_PLATFORM="offscreen",
                   QT_QUICK_BACKEND="software", QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu")
        env.setdefault("QT_QPA_PLATFORM_PLUGIN_PATH",
                       "/usr/lib/x86_64-linux-gnu/qt5/plugins/platforms")
        script = "setTimeout(()=>{try {const n=(" + CHECK + ")();" + """
        document.title='PASS '+innerWidth+'x'+innerHeight+' '+n+' selections';
        } catch(e) {document.title='FAIL '+String(e)+' '+e.stack}},200);
        """
        (workspace / "test.js").write_text(script)
        html = path.read_text().replace("</body>",'<script src="test.js"></script></body>')
        (workspace / "inspector.html").write_text(html)
        runner = workspace / "qt_test.py"
        runner.write_text("""
import os, qt, slicer
from pathlib import Path
root = Path(os.environ['HOME'])
pages = iter([(320,568),(390,844),(720,360),(1180,840)])
box = slicer.qSlicerWebWidget()
browser = box.findChild(slicer.QWebEngineView)
def test():
    wh=next(pages,None)
    if wh is None:
        slicer.util.exit(0)
        return
    page=root/('test-%d-%d.html'%wh)
    page.write_bytes((root/'inspector.html').read_bytes())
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
qt.QTimer.singleShot(420000,lambda:slicer.util.exit(2))
test()
""")
        result = subprocess.run([slicer_bin, "--no-splash", "--no-main-window", "--ignore-slicerrc",
                                 "--disable-modules", "--python-script", runner],
                                env=env, capture_output=True, text=True, timeout=480)
        passed = [s for s in result.stdout.splitlines() if s.startswith("PASS ")]
        if result.returncode or len(passed) != 4:
            raise RuntimeError(result.stdout[-1000:] + result.stderr[-600:])
        print("\n".join(passed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", nargs="?", type=Path, default=ROOT / "index.html")
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    parser.add_argument("--slicer", type=Path)
    args = parser.parse_args()
    if args.slicer:
        check_qt(args.page, args.slicer)
    else:
        verify(args.page, args.chromium)
